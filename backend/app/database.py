"""
Database connection setup (SQLAlchemy).

- engine:       the connection to the database
- SessionLocal: creates a new session (a "conversation" with the DB) per request
- Base:         parent class for all our table models
- get_db():     FastAPI dependency that opens a session and always closes it
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

# SQLite needs this flag because FastAPI may use the connection from different threads
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
