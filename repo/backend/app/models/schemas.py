from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class SensorData(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.now)
    rainfall_stations: List[Dict[str, Any]] = Field(default_factory=list)
    water_level_stations: List[Dict[str, Any]] = Field(default_factory=list)
    pumping_stations: List[Dict[str, Any]] = Field(default_factory=list)
    avg_rainfall: Optional[float] = None
    max_water_level: Optional[float] = None
    warning_level: float = 2.0


class MeetingData(BaseModel):
    meeting_id: Optional[str] = None
    audio_filename: Optional[str] = None
    transcript: Optional[str] = None
    segments: List[Dict[str, Any]] = Field(default_factory=list)
    merged_transcript: List[Dict[str, Any]] = Field(default_factory=list)
    sensor_data: Optional[SensorData] = None


class SummaryResult(BaseModel):
    meeting_summary: str
    key_decisions: List[str]
    pump_activation_sequence: List[Dict[str, Any]]
    evacuation_recommendations: List[Dict[str, Any]]
    resource_allocation: List[Dict[str, Any]]
    follow_up_actions: List[Dict[str, Any]]
    risk_assessment: Dict[str, Any]
    time_estimates: Dict[str, Any]


class ProcessResponse(BaseModel):
    success: bool
    message: str
    meeting_id: Optional[str] = None
    transcript_preview: Optional[str] = None
    summary: Optional[SummaryResult] = None
    report_preview: Optional[str] = None
    email_sent: bool = False


class SensorUpdate(BaseModel):
    station_name: str
    station_type: str
    value: float
    status: Optional[str] = None
