"""
Database utilities and models for MyBillTracker.

This module defines a simple SQLite database using SQLAlchemy to store
user stances on bills.  In a production deployment you would likely use
a more robust database and separate services for user authentication.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Iterator

from sqlalchemy import Column, Integer, String, DateTime, Enum, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session


# Create an engine.  The database path is configurable via the
# BILLTRACKER_DB_URL environment variable; by default, use a local
# SQLite database in the project directory.
DB_URL = os.getenv("BILLTRACKER_DB_URL", "sqlite:///mybilltracker.db")

engine = create_engine(DB_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

Base = declarative_base()


class Stance(Base):
    """Simple model to record a user's stance on a bill.

    Attributes:
        id: Primary key.
        user_id: An opaque user identifier.  In a real app this might be a
            foreign key into a users table; here we treat it as a string so
            anonymous users can be identified by a device hash or similar.
        bill_id: The identifier of the bill (for example `118-hr-8432`).
        stance: Either "support" or "oppose".
        reason: Optional free‑text reason (max 140 characters in the API).
        created_at: Timestamp when the stance was recorded.
    """

    __tablename__ = "stances"

    id = Column(Integer, primary_key=True)
    user_id = Column(String, nullable=False)
    bill_id = Column(String, nullable=False)
    stance = Column(Enum("support", "oppose", name="stance_enum"), nullable=False)
    reason = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db() -> None:
    """Create all tables if they do not exist."""
    Base.metadata.create_all(bind=engine)


def get_db_session() -> Iterator[Session]:
    """Yield a SQLAlchemy session and ensure it is closed after use."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()