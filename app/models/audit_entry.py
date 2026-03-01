"""
Audit log entry model (SQLAlchemy + dataclass).

Every auditable operation is recorded as an immutable entry —
no updates or deletes are permitted at the application level.
"""

from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import dataclass, field
from uuid import uuid4

from sqlalchemy import Column, String, Numeric, DateTime, Text, Boolean
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class AuditEntryDB(Base):
    """SQLAlchemy ORM model for the ``audit_logs`` table."""

    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False, default="")
    operation_type = Column(String, nullable=False)
    device_serial = Column(String, default="")
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Numeric, default=0)
    result = Column(String, nullable=False)
    error_details = Column(Text, default="")
    synced_to_cloud = Column(Boolean, default=False)


@dataclass
class AuditEntry:
    """In-memory representation of an audit log entry."""

    operation_type: str
    result: str
    device_serial: str = ""
    user_id: str = ""
    error_details: str = ""
    duration_seconds: float = 0.0
    id: str = field(default_factory=lambda: str(uuid4()))
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None
    synced_to_cloud: bool = False

    def to_db(self) -> AuditEntryDB:
        """Convert to SQLAlchemy ORM instance."""
        return AuditEntryDB(
            id=self.id,
            user_id=self.user_id,
            operation_type=self.operation_type,
            device_serial=self.device_serial,
            started_at=self.started_at,
            completed_at=self.completed_at,
            duration_seconds=self.duration_seconds,
            result=self.result,
            error_details=self.error_details,
            synced_to_cloud=self.synced_to_cloud,
        )
