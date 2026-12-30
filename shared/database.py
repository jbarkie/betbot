from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import declarative_base
from api.src.config import DB_URL

Base = declarative_base()

@lru_cache(maxsize=1)
def _session_factory():
    # One engine per process, so sessions reuse pooled connections instead of
    # reconnecting and re-authenticating each time. pre_ping replaces connections
    # that died while idle (e.g. a PostgreSQL restart). The overflow keeps the
    # limit above asyncio's 32 worker threads, so requests do not queue for one.
    engine = create_engine(DB_URL, pool_pre_ping=True, max_overflow=30)
    return sessionmaker(bind=engine)

def connect_to_db():
    return _session_factory()()
