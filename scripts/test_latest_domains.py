import urllib.request
import json
import sys

def check_latest(species: str, unit: int, demo_mode: bool):
    dm_str = "true" if demo_mode else "false"
    url = f"http://127.0.0.1:8000/api/v1/telemetry/latest?farm_unit_id={unit}&species_id={species}&demo_mode={dm_str}"
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))["data"]
        mode_label = "ON" if demo_mode else "OFF"
        print(f"\n=== {species.upper()} (Unit #{unit}) | Prototype Mode: {mode_label} ===")
        for r in data["readings"]:
            is_unavail = r.get("is_unavailable", False)
            source = r.get("source_type", "—")
            sim = r.get("is_simulated", False)
            status_tag = f"Source: {source} | Sim: {sim}"
            if is_unavail:
                conn = r.get("connection_status", "Unavailable")
                val_str = f"UNAVAILABLE ({conn})"
            else:
                val = r.get("numeric_value")
                unit_str = r.get("unit", "")
                val_str = f"{val} {unit_str}"
            print(f"  {r['parameter_id']:26s}: {val_str:28s} | {status_tag}")

if __name__ == "__main__":
    print("Testing Latest Telemetry Across Domains:")
    check_latest("oyster_mushroom", 3, demo_mode=True)
    check_latest("oyster_mushroom", 3, demo_mode=False)

    check_latest("broiler_chicken", 2, demo_mode=True)
    check_latest("broiler_chicken", 2, demo_mode=False)

    check_latest("rohu", 1, demo_mode=True)
    check_latest("rohu", 1, demo_mode=False)

