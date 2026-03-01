"""
Backup record model (SQLAlchemy + dataclass).

Stores metadata about encrypted backup operations for both
local SQLite persistence and optional Supabase sync.
"""

from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import dataclass, field
from uuid import uuid4

from sqlalchemy import Column, String, BigInteger, DateTime, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class BackupRecordDB(Base):
    """SQLAlchemy ORM model for the ``backup_records`` table."""

    __tablename__ = "backup_records"

    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False)
    device_serial = Column(String, nullable=False)
    storage_path = Column(String, nullable=False)
    file_size_bytes = Column(BigInteger, default=0)
    checksum_sha256 = Column(String, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    status = Column(String, default="completed")
    error_details = Column(Text, default="")


@dataclass
class BackupRecord:
    """In-memory representation of a backup record."""

    device_serial: str
    storage_path: str
    user_id: str = ""
    file_size_bytes: int = 0
    checksum_sha256: str = ""
    status: str = "completed"
    error_details: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_db(self) -> BackupRecordDB:
        """Convert to SQLAlchemy ORM instance."""
        return BackupRecordDB(
            id=self.id,
            user_id=self.user_id,
            device_serial=self.device_serial,
            storage_path=self.storage_path,
            file_size_bytes=self.file_size_bytes,
            checksum_sha256=self.checksum_sha256,
            created_at=self.created_at,
            status=self.status,
            error_details=self.error_details,
        )
