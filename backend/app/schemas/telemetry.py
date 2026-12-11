from typing import Optional, List, Union
from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, field_validator


class SourceTypeEnum(str, Enum):
    HARDWARE = "hardware"
    SIMULATION = "simulation"
    DATASET_IMPORT = "dataset_import"
    MANUAL = "manual"


class DataQualityEnum(str, Enum):
    GOOD = "good"
    SUSPECT = "suspect"
    CALIBRATING = "calibrating"
    ERROR = "error"


class SingleParameterReading(BaseModel):
    parameter_id: str = Field(..., description="Parameter identifier (e.g. dissolved_oxygen, water_temperature)")
    numeric_value: float = Field(..., description="Numeric sensor reading")
    unit: str = Field(..., description="Explicit physical unit (e.g. mg/L, °C, NTU, cm, %, ppm, index)")
    data_quality: DataQualityEnum = Field(default=DataQualityEnum.GOOD, description="Quality indicator")

    @field_validator("parameter_id")
    @classmethod
    def validate_parameter_id(cls, v: str) -> str:
        clean = v.strip().lower()
        if not clean:
            raise ValueError("parameter_id cannot be blank.")
        return clean

    @field_validator("numeric_value")
    @classmethod
    def validate_numeric_value(cls, v: float, info) -> float:
        import math
        if math.isnan(v) or math.isinf(v):
            raise ValueError("numeric_value must be a finite number.")
        if v < -1000.0 or v > 100000.0:
            raise ValueError(f"numeric_value {v} is outside plausible physical sensor range.")
        pid = (info.data.get("parameter_id") or "").lower()
        if (pid == "ph" or pid == "ph_level" or pid.startswith("ph_") or pid.endswith("_ph")) and (v < 0.0 or v > 14.0):
            raise ValueError(f"pH level must be between 0.0 and 14.0. Received: {v}")
        if ("dissolved_oxygen" in pid or pid == "do") and v < 0.0:
            raise ValueError(f"Dissolved oxygen cannot be negative. Received: {v}")
        if ("humidity" in pid or "rh" in pid) and (v < 0.0 or v > 100.0):
            raise ValueError(f"Relative humidity must be between 0% and 100%. Received: {v}")
        if any(term in pid for term in ["ammonia", "co2", "turbidity", "solids", "conductivity", "nitrogen", "phosphorus", "potassium"]) and v < 0.0:
            raise ValueError(f"{pid} cannot be negative. Received: {v}")
        if any(term in pid for term in ["nitrogen", "phosphorus", "potassium"]) and v > 50000.0:
            raise ValueError(f"{pid} value {v} exceeds valid mg/kg measurement range.")
        return round(v, 4)

    @field_validator("unit")
    @classmethod
    def validate_unit(cls, v: str, info) -> str:
        clean_unit = v.strip()
        if not clean_unit:
            raise ValueError("Unit cannot be empty. Store units explicitly.")
        return clean_unit


class TelemetryIngestPayload(BaseModel):
    farm_unit_id: int = Field(..., ge=1, le=100000, description="Farm unit identifier")
    species_id: str = Field(..., description="Registered species slug (e.g. rohu, broiler_chicken)")
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="ISO-8601 measurement timestamp")
    source_type: SourceTypeEnum = Field(default=SourceTypeEnum.HARDWARE, description="Data origin")
    is_simulated: bool = Field(default=False, description="Explicit simulation flag")
    device_id: Optional[int] = Field(default=None, description="Optional database device ID")
    device_uuid: Optional[str] = Field(default=None, description="Optional device UUID (e.g. esp32-node-aqua-01)")
    source_dataset_ref: Optional[str] = Field(default=None, description="Optional provenance reference for dataset imports")

    # Either a single parameter or a list of parameters
    parameter_id: Optional[str] = Field(default=None, description="Parameter identifier if submitting single metric")
    numeric_value: Optional[float] = Field(default=None, description="Numeric reading if submitting single metric")
    unit: Optional[str] = Field(default=None, description="Unit if submitting single metric")
    data_quality: DataQualityEnum = Field(default=DataQualityEnum.GOOD, description="Data quality status")

    # Or batch parameter readings in one payload
    readings: Optional[List[SingleParameterReading]] = Field(
        default=None,
        description="Optional batch list of parameter readings from the same timestamp"
    )

    @field_validator("species_id")
    @classmethod
    def validate_species_id(cls, v: str) -> str:
        clean = v.strip().lower()
        if not clean:
            raise ValueError("species_id cannot be blank.")
        return clean

    @field_validator("numeric_value")
    @classmethod
    def validate_single_numeric_value(cls, v: Optional[float], info) -> Optional[float]:
        if v is None:
            return None
        import math
        if math.isnan(v) or math.isinf(v):
            raise ValueError("numeric_value must be a finite number.")
        if v < -1000.0 or v > 100000.0:
            raise ValueError(f"numeric_value {v} is outside plausible physical sensor range.")
        pid = (info.data.get("parameter_id") or "").lower()
        if (pid == "ph" or pid == "ph_level" or pid.startswith("ph_") or pid.endswith("_ph")) and (v < 0.0 or v > 14.0):
            raise ValueError(f"pH level must be between 0.0 and 14.0. Received: {v}")
        if ("dissolved_oxygen" in pid or pid == "do") and v < 0.0:
            raise ValueError(f"Dissolved oxygen cannot be negative. Received: {v}")
        if ("humidity" in pid or "rh" in pid) and (v < 0.0 or v > 100.0):
            raise ValueError(f"Relative humidity must be between 0% and 100%. Received: {v}")
        if any(term in pid for term in ["ammonia", "co2", "turbidity", "solids", "conductivity", "nitrogen", "phosphorus", "potassium"]) and v < 0.0:
            raise ValueError(f"{pid} cannot be negative. Received: {v}")
        if any(term in pid for term in ["nitrogen", "phosphorus", "potassium"]) and v > 50000.0:
            raise ValueError(f"{pid} value {v} exceeds valid mg/kg measurement range.")
        return round(v, 4)

    @field_validator("readings")
    @classmethod
    def validate_readings_batch(cls, v: Optional[List[SingleParameterReading]]) -> Optional[List[SingleParameterReading]]:
        if v is not None:
            if len(v) == 0:
                raise ValueError("Batch readings list cannot be empty.")
            if len(v) > 200:
                raise ValueError(f"Batch readings list exceeds maximum limit of 200 items (received {len(v)}).")
        return v

    @field_validator("recorded_at")
    @classmethod
    def validate_recorded_at(cls, v: datetime) -> datetime:
        now = datetime.now(timezone.utc)
        v_utc = v if v.tzinfo is not None else v.replace(tzinfo=timezone.utc)
        if v_utc.year < 2020:
            raise ValueError(f"recorded_at timestamp {v} is too far in the past (minimum year 2020).")
        if (v_utc - now).total_seconds() > 86400 * 3:
            raise ValueError(f"recorded_at timestamp {v} is too far in the future.")
        return v

    @field_validator("is_simulated")
    @classmethod
    def check_simulation_consistency(cls, v: bool, info) -> bool:
        values = info.data
        source = values.get("source_type")
        if source == SourceTypeEnum.SIMULATION and not v:
            # Enforce simulation flag
            return True
        return v

    def model_post_init(self, __context) -> None:
        # Validate that either (parameter_id and numeric_value) OR readings list is provided
        has_single = (self.parameter_id is not None and self.numeric_value is not None and self.unit is not None)
        has_batch = (self.readings is not None and len(self.readings) > 0)

        if not has_single and not has_batch:
            raise ValueError(
                "Telemetry payload must include either (parameter_id, numeric_value, unit) "
                "or a non-empty list of 'readings'."
            )

        # Enforce MQ-135 constraint: do not accept uncalibrated raw gas reading disguised as ppm
        if has_single:
            pid = self.parameter_id.lower()
            u = self.unit.lower()
            if ("mq135" in pid or "mq-135" in pid) and "ppm" in u:
                raise ValueError(
                    "Uncalibrated MQ-135 raw readings cannot be submitted as ppm. "
                    "Report as parameter_id='air_quality_index' or 'mq135_raw' with unit='index' or 'raw'."
                )

        if has_batch:
            for r in self.readings:
                pid = r.parameter_id.lower()
                u = r.unit.lower()
                if ("mq135" in pid or "mq-135" in pid) and "ppm" in u:
                    raise ValueError(
                        "Uncalibrated MQ-135 raw readings cannot be submitted as ppm. "
                        "Report as parameter_id='air_quality_index' or 'mq135_raw' with unit='index' or 'raw'."
                    )


class TelemetryRecordResponse(BaseModel):
    id: Optional[int] = None
    farm_unit_id: int
    species_id: str
    recorded_at: datetime
    parameter_id: str
    numeric_value: float
    unit: str
    source_type: str
    is_simulated: bool
    device_id: Optional[int] = None
    data_quality: str
    source_dataset_ref: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class LatestTelemetryItem(BaseModel):
    parameter_id: str
    numeric_value: Optional[float] = None
    unit: str
    recorded_at: datetime
    source_type: str
    is_simulated: bool
    data_quality: str
    farm_unit_id: int
    species_id: str
    is_stale: bool = False
    is_unavailable: bool = False
    is_proxy: bool = False
    proxy_label: Optional[str] = None
    sensor_note: Optional[str] = None
    connection_status: Optional[str] = None
    raw_adc: Optional[float] = None
    derived_index: Optional[float] = None
    aqi_category: Optional[str] = None
    aqi_label: Optional[str] = None
    calibration_note: Optional[str] = None


class LatestTelemetryResponse(BaseModel):
    farm_unit_id: Optional[int] = None
    species_id: Optional[str] = None
    total_parameters: int
    readings: List[LatestTelemetryItem] = Field(default_factory=list)


class TelemetryHistoryResponse(BaseModel):
    farm_unit_id: Optional[int] = None
    species_id: Optional[str] = None
    parameter_id: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    total_count: int
    limit: int
    offset: int
    storage_mode: str = Field(default="ephemeral_memory", description="'persistent_mysql' or 'ephemeral_memory'")
    readings: List[TelemetryRecordResponse] = Field(default_factory=list)

