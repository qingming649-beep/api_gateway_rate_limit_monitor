from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean
from database import Base
from datetime import datetime

class RequestLog(Base):
    __tablename__ = "request_logs"

    id = Column(Integer, primary_key=True, index=True)
    path = Column(String, index=True, nullable=False)
    app_id = Column(String, index=True, nullable=False)
    request_time = Column(DateTime, index=True, nullable=False)
    status_code = Column(Integer, nullable=False)
    duration = Column(Float, nullable=False)
    request_ip = Column(String, index=True, nullable=False)
    rate_limited = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "path": self.path,
            "app_id": self.app_id,
            "request_time": self.request_time.isoformat() if self.request_time else None,
            "status_code": self.status_code,
            "duration": self.duration,
            "request_ip": self.request_ip,
            "rate_limited": self.rate_limited,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
