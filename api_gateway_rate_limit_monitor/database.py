import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

DEFAULT_DATABASE_URL = "sqlite:///./api_gateway_monitor.db"

_database_url = os.environ.get("API_GATEWAY_DB_URL", DEFAULT_DATABASE_URL)
_engine = None
_SessionLocal = None

Base = declarative_base()

def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(
            _database_url, connect_args={"check_same_thread": False}
        )
    return _engine

def get_session_local():
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
    return _SessionLocal

def set_database_url(url: str):
    global _database_url, _engine, _SessionLocal
    _database_url = url
    _engine = None
    _SessionLocal = None

def get_db():
    SessionLocal = get_session_local()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    Base.metadata.create_all(bind=get_engine())
