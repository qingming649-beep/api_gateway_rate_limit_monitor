from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any

class RequestLogBase(BaseModel):
    path: str
    app_id: str
    request_time: datetime
    status_code: int
    duration: float
    request_ip: str
    rate_limited: bool = False

class RequestLogCreate(RequestLogBase):
    pass

class RequestLogResponse(RequestLogBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class InterfaceStats(BaseModel):
    path: str
    total_requests: int
    success_count: int
    error_count: int
    error_rate: float
    avg_duration: float
    max_duration: float
    min_duration: float
    p95_duration: float
    rate_limited_count: int

class AppStats(BaseModel):
    app_id: str
    total_requests: int
    success_count: int
    error_count: int
    error_rate: float
    avg_duration: float
    rate_limited_count: int
    unique_ips: int

class ErrorRateStats(BaseModel):
    path: str
    total_requests: int
    error_count: int
    error_rate: float
    error_distribution: Dict[str, int]

class SlowInterface(BaseModel):
    path: str
    total_requests: int
    avg_duration: float
    p95_duration: float
    slow_count: int
    slow_rate: float

class RiskAlert(BaseModel):
    risk_type: str
    risk_level: str
    message: str
    details: Dict[str, Any]
    timestamp: datetime

class RiskAlertsResponse(BaseModel):
    high: List[RiskAlert]
    medium: List[RiskAlert]
    low: List[RiskAlert]
