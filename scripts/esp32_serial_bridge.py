"""
ESP32 Real-Time Serial Bridge for Agrisense AI
Reads physical sensor telemetry from ESP32 over USB Serial, validates
readings, and posts to FastAPI telemetry ingestion endpoint.

Supported sensor outputs:
- DHT11: indoor_temperature (°C), relative_humidity (%)
- Soil Moisture Sensor (AO): substrate_moisture_index (index)
- MQ-135 Gas Sensor (AO): air_quality_index (index)
- DS18B20: Checked for presence. If "Not detected", strictly omitted from hardware telemetry.

Features:
- Configurable COM port with automatic Windows port discovery (Silicon Labs CP210x, CH340, FTDI)
- Safe parsing of structured text, key-value, and JSON telemetry
- Scientific validation and unit enforcement (rejects invalid/out-of-range values)
- Automatic reconnection on USB disconnect
- Ingestion with honest provenance (source_type="hardware", is_simulated=False)
- Atomic hardware status writing for backend and dashboard consumption
"""
import sys
import os
import time
import json
import re
import argparse
import logging
import atexit
import urllib.request
import urllib.error
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime, timezone

try:
    import msvcrt
except ImportError:
    msvcrt = None

try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [ESP32-Bridge] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("esp32_serial_bridge")

STATUS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hardware_status.json")
LOCK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esp32_serial_bridge.lock")
_LOCK_HANDLE = None


def acquire_single_instance_lock() -> bool:
    """
    Ensures only one ESP32 serial bridge instance runs at a time so COM3 cannot be contended.
    Uses an OS-level non-blocking file lock that automatically releases on process exit.
    """
    global _LOCK_HANDLE
    try:
        fp = open(LOCK_FILE, "a+", encoding="utf-8")
        if msvcrt is not None:
            fp.seek(0)
            msvcrt.locking(fp.fileno(), msvcrt.LK_NBLCK, 1)
        fp.seek(0)
        fp.truncate()
        fp.write(str(os.getpid()))
        fp.flush()
        _LOCK_HANDLE = fp

        def _release():
            global _LOCK_HANDLE
            if _LOCK_HANDLE is not None:
                try:
                    if msvcrt is not None:
                        _LOCK_HANDLE.seek(0)
                        msvcrt.locking(_LOCK_HANDLE.fileno(), msvcrt.LK_UNLCK, 1)
                except Exception:
                    pass
                try:
                    _LOCK_HANDLE.close()
                except Exception:
                    pass
                _LOCK_HANDLE = None
                try:
                    if os.path.exists(LOCK_FILE):
                        os.remove(LOCK_FILE)
                except Exception:
                    pass

        atexit.register(_release)
        return True
    except OSError:
        return False


def find_esp32_port(preferred_port: Optional[str] = None) -> Optional[str]:
    """
    Detects the active ESP32 COM port on Windows / Linux / macOS.
    Prefers user-specified port, then searches for known USB-to-UART bridge signatures.
    """
    if preferred_port:
        return preferred_port

    if not HAS_SERIAL:
        logger.error("pyserial is not installed. Run: pip install pyserial")
        return None

    ports = list(serial.tools.list_ports.comports())
    if not ports:
        return None

    # Common ESP32 USB-UART Bridge chip descriptions and VID:PIDs
    keywords = ["cp210", "ch340", "ftdi", "uart", "usb serial", "silicon labs", "wch"]
    for p in ports:
        desc = (p.description or "").lower()
        hwid = (p.hwid or "").lower()
        for kw in keywords:
            if kw in desc or kw in hwid:
                logger.info(f"Auto-detected ESP32 device on {p.device}: {p.description}")
                return p.device

    # Fallback to the first available COM port
    first_port = ports[0].device
    logger.info(f"Using first available serial port: {first_port} ({ports[0].description})")
    return first_port


def _has_sensor_readings(state: Dict[str, Any]) -> bool:
    return any(
        k in state for k in ("temperature", "humidity", "soil_raw", "mq135_raw", "ds18b20_temperature")
    )


def parse_esp32_output_line(line: str, state: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    """
    Parses a single serial output line from the ESP32.
    Supports:
    - JSON lines
    - Standalone diagnostic sketch (edi.ino) sectioned text blocks
    - Main firmware (esp32_firmware.ino) prefixed serial logs
    Returns (cycle_complete, sensor_dict).
    """
    line_clean = line.strip()
    if not line_clean:
        return False, state

    # 1. Check if line contains a complete JSON payload
    if line_clean.startswith("{") and line_clean.endswith("}"):
        try:
            data = json.loads(line_clean)
            state.clear()
            return True, data
        except json.JSONDecodeError:
            pass

    lower = line_clean.lower()

    # 2. Check for cycle boundaries (closing '======' / '------', new cycle header, or HTTP stage)
    is_pure_border = bool(re.fullmatch(r"[=\-]{6,}", line_clean))
    is_new_cycle_header = (
        "live sensor data" in lower
        or "acquiring physical sensor" in lower
        or line_clean.startswith("[HTTP]")
    )
    if (is_pure_border or is_new_cycle_header) and _has_sensor_readings(state):
        state.pop("_section", None)
        complete = dict(state)
        state.clear()
        return True, complete
    if is_new_cycle_header:
        state.clear()
        return False, state

    # 3. Track active section header (supports both edi.ino and esp32_firmware.ino)
    if lower.startswith("[dht11]"):
        state["_section"] = "dht11"
    elif lower.startswith("[soil moisture]") or lower.startswith("[soil]"):
        state["_section"] = "soil"
    elif lower.startswith("[mq135]") or lower.startswith("[mq-135]"):
        state["_section"] = "mq135"
    elif lower.startswith("[npk]"):
        state["_section"] = "npk"
    elif lower.startswith("[ds18b20]") or lower.startswith("[ds18b]"):
        state["_section"] = "ds18b20"

    section = state.get("_section")

    # 4. Parse DS18B20 Water Temperature / Status
    if section == "ds18b20" or "ds18b20" in lower or "water temperature" in lower:
        if "not connected" in lower or "not detected" in lower or "unavailable" in lower:
            state["ds18b20_detected"] = False
            return False, state
        m_ds = re.search(r"(?:Water\s+Temperature|DS18B20)\s*:\s*([\d\.\-]+)", line_clean, re.IGNORECASE)
        if m_ds:
            try:
                val = float(m_ds.group(1))
                if -10.0 <= val <= 60.0:
                    state["ds18b20_temperature"] = val
                    state["ds18b20_detected"] = True
            except ValueError:
                state["ds18b20_detected"] = False
            return False, state

    # 5. Parse DHT11 Temperature
    m_temp = re.search(r"(?:Air\s+)?Temperature\s*:\s*([\d\.\-]+)\s*(?:°?C|C)?", line_clean, re.IGNORECASE)
    if m_temp and section != "ds18b20":
        try:
            val = float(m_temp.group(1))
            if -20.0 <= val <= 70.0:
                state["temperature"] = val
        except ValueError:
            pass
        return False, state

    # 6. Parse DHT11 Humidity
    m_hum = re.search(r"(?:Relative\s+)?Humidity\s*:\s*([\d\.\-]+)\s*%", line_clean, re.IGNORECASE)
    if m_hum:
        try:
            val = float(m_hum.group(1))
            if 0.0 <= val <= 100.0:
                state["humidity"] = val
        except ValueError:
            pass
        return False, state

    # 7. Parse Soil Moisture Raw ADC (matches edi.ino '[SOIL MOISTURE]\nRaw ADC: N' and explicit prefixes)
    m_soil = re.search(r"Soil\s+Sensor\s+Raw(?:\s*ADC)?\s*:\s*(\d+)", line_clean, re.IGNORECASE)
    if not m_soil and section == "soil":
        m_soil = re.search(r"Raw\s+ADC(?:\s+Count)?\s*:\s*(\d+)", line_clean, re.IGNORECASE)
    if m_soil:
        try:
            val = int(m_soil.group(1))
            if 0 <= val <= 4095:
                state["soil_raw"] = val
        except ValueError:
            pass
        return False, state

    # 8. Parse MQ-135 Raw ADC (matches edi.ino '[MQ135]\nRaw ADC: N' and explicit prefixes)
    m_mq = re.search(r"MQ-?135\s+Raw\s+ADC(?:\s*Count)?\s*:\s*(\d+)", line_clean, re.IGNORECASE)
    if not m_mq and section == "mq135":
        m_mq = re.search(r"Raw\s+ADC(?:\s+Count)?\s*:\s*(\d+)", line_clean, re.IGNORECASE)
    if m_mq:
        try:
            val = int(m_mq.group(1))
            if 0 <= val <= 4095:
                state["mq135_raw"] = val
        except ValueError:
            pass
        return False, state

    # 9. Parse NPK Substrate Nutrients (mg/kg) only when hardware sensor is configured and emits values
    m_n = re.search(r"\bNitrogen(?:\s*\(N\))?\s*:\s*([\d\.]+)\s*(?:mg/kg)?", line_clean, re.IGNORECASE)
    if m_n:
        try:
            val = float(m_n.group(1))
            if 0.0 <= val <= 1999.0:
                state["nitrogen_mg_kg"] = val
        except ValueError:
            pass
        return False, state

    m_p = re.search(r"\bPhosphorus(?:\s*\(P\))?\s*:\s*([\d\.]+)\s*(?:mg/kg)?", line_clean, re.IGNORECASE)
    if m_p:
        try:
            val = float(m_p.group(1))
            if 0.0 <= val <= 1999.0:
                state["phosphorus_mg_kg"] = val
        except ValueError:
            pass
        return False, state

    m_k = re.search(r"\bPotassium(?:\s*\(K\))?\s*:\s*([\d\.]+)\s*(?:mg/kg)?", line_clean, re.IGNORECASE)
    if m_k:
        try:
            val = float(m_k.group(1))
            if 0.0 <= val <= 1999.0:
                state["potassium_mg_kg"] = val
        except ValueError:
            pass
        return False, state

    return False, state


def build_telemetry_payloads(cycle_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Converts raw parsed sensor readings into domain-specific hardware telemetry batches:
    1. Mushroom Farming (Farm Unit #3, species: oyster_mushroom):
       - indoor_temperature (°C)
       - relative_humidity (%)
       - substrate_moisture_index (index)
       - air_quality_index (index)
       - nitrogen_mg_kg / phosphorus_mg_kg / potassium_mg_kg (mg/kg, forwarded ONLY when physical NPK sensor reports)
    2. Poultry Farming (Farm Unit #2, species: broiler_chicken):
       - indoor_temperature (°C)
       - relative_humidity (%)
       - air_quality_index (index - raw MQ-135 ADC reading)
    3. Aquaculture (Farm Unit #1, species: rohu) — ONLY if DS18B20 is detected:
       - water_temperature (°C)
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    payloads = []

    has_temp = "temperature" in cycle_data
    has_hum = "humidity" in cycle_data
    has_soil = "soil_raw" in cycle_data
    has_mq135 = "mq135_raw" in cycle_data
    has_ds18b20 = bool(cycle_data.get("ds18b20_detected")) and "ds18b20_temperature" in cycle_data

    # --- Mushroom Unit (#3) Payload ---
    mushroom_readings = []
    if has_temp:
        mushroom_readings.append({
            "parameter_id": "indoor_temperature",
            "numeric_value": round(cycle_data["temperature"], 2),
            "unit": "°C",
            "data_quality": "good",
        })
    if has_hum:
        mushroom_readings.append({
            "parameter_id": "relative_humidity",
            "numeric_value": round(cycle_data["humidity"], 2),
            "unit": "%",
            "data_quality": "good",
        })
    if has_soil:
        # Honest representation: Raw ADC index (0 to 4095), reported as index (uncalibrated)
        soil_raw = cycle_data["soil_raw"]
        mushroom_readings.append({
            "parameter_id": "substrate_moisture_index",
            "numeric_value": float(soil_raw),
            "unit": "index",
            "data_quality": "good",
        })
    if has_mq135:
        # Honest representation: Raw ADC index, reported as index (never ppm without calibration)
        mq_raw = cycle_data["mq135_raw"]
        mushroom_readings.append({
            "parameter_id": "air_quality_index",
            "numeric_value": float(mq_raw),
            "unit": "index",
            "data_quality": "good",
        })
    for npk_key in ("nitrogen_mg_kg", "phosphorus_mg_kg", "potassium_mg_kg"):
        if npk_key in cycle_data and cycle_data[npk_key] is not None:
            mushroom_readings.append({
                "parameter_id": npk_key,
                "numeric_value": round(float(cycle_data[npk_key]), 2),
                "unit": "mg/kg",
                "data_quality": "good",
            })

    if mushroom_readings:
        payloads.append({
            "farm_unit_id": 3,
            "species_id": "oyster_mushroom",
            "device_uuid": "esp32-node-mushroom-01",
            "source_type": "hardware",
            "is_simulated": False,
            "recorded_at": now_iso,
            "readings": mushroom_readings,
        })

    # --- Poultry Unit (#2) Payload ---
    poultry_readings = []
    if has_temp:
        poultry_readings.append({
            "parameter_id": "indoor_temperature",
            "numeric_value": round(cycle_data["temperature"], 2),
            "unit": "°C",
            "data_quality": "good",
        })
    if has_hum:
        poultry_readings.append({
            "parameter_id": "relative_humidity",
            "numeric_value": round(cycle_data["humidity"], 2),
            "unit": "%",
            "data_quality": "good",
        })
    if has_mq135:
        # Honest representation: Raw 12-bit ADC count on GPIO 35 (never claimed as ppm)
        mq_raw = cycle_data["mq135_raw"]
        poultry_readings.append({
            "parameter_id": "air_quality_index",
            "numeric_value": float(mq_raw),
            "unit": "index",
            "data_quality": "good",
        })

    if poultry_readings:
        payloads.append({
            "farm_unit_id": 2,
            "species_id": "broiler_chicken",
            "device_uuid": "esp32-node-poultry-01",
            "source_type": "hardware",
            "is_simulated": False,
            "recorded_at": now_iso,
            "readings": poultry_readings,
        })

    # --- Aquaculture Unit (#1) Payload (ONLY when DS18B20 physically reports) ---
    if has_ds18b20:
        payloads.append({
            "farm_unit_id": 1,
            "species_id": "rohu",
            "device_uuid": "esp32-node-aqua-01",
            "source_type": "hardware",
            "is_simulated": False,
            "recorded_at": now_iso,
            "readings": [
                {
                    "parameter_id": "water_temperature",
                    "numeric_value": round(float(cycle_data["ds18b20_temperature"]), 2),
                    "unit": "°C",
                    "data_quality": "good",
                }
            ],
        })

    return payloads


def post_telemetry_batch(
    payload: Dict[str, Any], api_url: str, api_key: Optional[str] = None
) -> Tuple[bool, str]:
    """Posts a telemetry payload to the FastAPI backend."""
    data_bytes = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if api_key:
        headers["X-API-Key"] = api_key

    req = urllib.request.Request(api_url, data=data_bytes, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = resp.read().decode("utf-8")
            return (resp.status in (200, 201), body)
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        return False, f"HTTP {e.code}: {err_body}"
    except urllib.error.URLError as e:
        return False, f"Network Error: {e.reason}"
    except Exception as e:
        return False, f"Error: {e}"


def update_status_file(
    port: Optional[str],
    connected: bool,
    last_cycle: Optional[Dict[str, Any]] = None,
    stats: Optional[Dict[str, Any]] = None,
):
    """Writes status JSON for the backend and dashboard to query."""
    ds_detected = bool(last_cycle and last_cycle.get("ds18b20_detected"))
    status_data = {
        "bridge_status": "STREAMING" if connected else "DISCONNECTED",
        "port": port,
        "is_connected": connected,
        "last_updated_at": datetime.now(timezone.utc).isoformat(),
        "connected_sensors": {
            "dht11": {"status": "ACTIVE" if connected else "DISCONNECTED", "measured": ["indoor_temperature", "relative_humidity"], "pin": "GPIO 4"},
            "soil_moisture": {"status": "ACTIVE" if connected else "DISCONNECTED", "measured": ["substrate_moisture_index"], "pin": "GPIO 34"},
            "mq135": {"status": "ACTIVE" if connected else "DISCONNECTED", "measured": ["air_quality_index"], "pin": "GPIO 35"},
            "ds18b20": {
                "status": "ACTIVE" if ds_detected else "NOT_CONNECTED",
                "measured": ["water_temperature"] if ds_detected else [],
                "pin": "GPIO 18",
                "note": "Detected and reporting" if ds_detected else "Requires 4.7k-ohm pull-up resistor",
            },
        },
        "last_raw_cycle": last_cycle,
        "statistics": stats or {},
    }
    try:
        temp_file = STATUS_FILE + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(status_data, f, indent=2)
        os.replace(temp_file, STATUS_FILE)
    except Exception as e:
        logger.warning(f"Could not update status file: {e}")


def run_bridge(
    port: str,
    baud: int = 115200,
    api_url: str = "http://127.0.0.1:8000/api/v1/telemetry",
    api_key: Optional[str] = None,
    min_interval: float = 3.0,
    dry_run: bool = False,
    max_cycles: Optional[int] = None,
):
    """Main serial reader and telemetry forwarder loop."""
    if not HAS_SERIAL:
        logger.error("pyserial is required to run the bridge.")
        sys.exit(1)

    logger.info("=" * 60)
    logger.info(" Agrisense AI - ESP32 Hardware Serial Telemetry Bridge")
    logger.info(f" Port: {port} | Baud: {baud} | Backend: {api_url}")
    logger.info(f" Mode: {'DRY RUN (print only)' if dry_run else 'LIVE FORWARDING to MySQL'}")
    logger.info("=" * 60)

    stats = {
        "cycles_received": 0,
        "payloads_sent": 0,
        "payloads_failed": 0,
        "start_time": datetime.now(timezone.utc).isoformat(),
    }

    state: Dict[str, Any] = {}
    last_post_time = 0.0

    while True:
        ser = None
        try:
            logger.info(f"Connecting to ESP32 on {port} at {baud} baud...")
            ser = serial.Serial()
            ser.port = port
            ser.baudrate = baud
            ser.timeout = 1.5
            ser.dtr = False
            ser.rts = False
            ser.open()
            logger.info(f"Successfully opened {port}. Listening for physical telemetry...")
            update_status_file(port, True, stats=stats)

            while True:
                line = ser.readline().decode("utf-8", errors="replace").strip()
                if not line:
                    continue

                # Parse line
                cycle_complete, cycle_data = parse_esp32_output_line(line, state)
                if not cycle_complete or not cycle_data:
                    continue

                stats["cycles_received"] += 1
                logger.info(f"Sensor Reading #{stats['cycles_received']}: {cycle_data}")

                now_ts = time.time()
                if now_ts - last_post_time < min_interval:
                    logger.debug("Throttling consecutive post to enforce interval.")
                    continue
                last_post_time = now_ts

                # Build payloads
                payloads = build_telemetry_payloads(cycle_data)
                update_status_file(port, True, last_cycle=cycle_data, stats=stats)

                if dry_run:
                    logger.info(f"[DRY-RUN] Generated {len(payloads)} payloads: {payloads}")
                else:
                    for p in payloads:
                        success, resp_msg = post_telemetry_batch(p, api_url, api_key)
                        if success:
                            stats["payloads_sent"] += 1
                            logger.info(f"Successfully ingested hardware telemetry for Unit #{p['farm_unit_id']} ({p['species_id']})")
                        else:
                            stats["payloads_failed"] += 1
                            logger.warning(f"Failed to ingest for Unit #{p['farm_unit_id']}: {resp_msg}")

                if max_cycles and stats["cycles_received"] >= max_cycles:
                    logger.info(f"Reached target {max_cycles} cycles. Exiting.")
                    return

        except serial.SerialException as se:
            logger.warning(f"Serial port connection lost: {se}. Retrying in 3 seconds...")
            update_status_file(port, False, stats=stats)
            time.sleep(3)
        except KeyboardInterrupt:
            logger.info("Bridge stopped by user.")
            update_status_file(port, False, stats=stats)
            break
        except Exception as e:
            logger.error(f"Unexpected bridge error: {e}. Retrying in 3 seconds...")
            update_status_file(port, False, stats=stats)
            time.sleep(3)
        finally:
            if ser and ser.is_open:
                ser.close()


def main():
    parser = argparse.ArgumentParser(description="Agrisense AI ESP32 Serial Telemetry Bridge")
    parser.add_argument("--port", type=str, default=None, help="COM port (e.g. COM3). Auto-detected if omitted.")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate (default: 115200).")
    parser.add_argument("--api-url", type=str, default="http://127.0.0.1:8000/api/v1/telemetry", help="Target FastAPI ingestion endpoint.")
    parser.add_argument("--api-key", type=str, default="agro-iot-secret-ingest-key-replace-in-production", help="Ingestion API key.")
    parser.add_argument("--interval", type=float, default=3.0, help="Minimum seconds between API posts.")
    parser.add_argument("--dry-run", action="store_true", help="Parse readings without posting to backend.")
    parser.add_argument("--cycles", type=int, default=None, help="Stop after N cycles.")

    args = parser.parse_args()
    if not acquire_single_instance_lock():
        logger.error("Another ESP32 serial bridge instance is already running (lock held). Exiting to avoid COM port conflict.")
        sys.exit(1)

    detected_port = None
    while not detected_port:
        detected_port = find_esp32_port(args.port)
        if not detected_port:
            logger.info("Awaiting ESP32 hardware connection on USB/COM port... (polling every 3s)")
            update_status_file(None, False)
            try:
                time.sleep(3)
            except KeyboardInterrupt:
                logger.info("Bridge stopped by user while awaiting hardware.")
                return

    run_bridge(
        port=detected_port,
        baud=args.baud,
        api_url=args.api_url,
        api_key=args.api_key,
        min_interval=args.interval,
        dry_run=args.dry_run,
        max_cycles=args.cycles,
    )


if __name__ == "__main__":
    main()
