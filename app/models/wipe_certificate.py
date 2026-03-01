"""
Wipe certificate model (SQLAlchemy + dataclass).

Stores metadata about completed wipe operations and generated
PDF certificates for compliance and audit purposes.
"""

from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import dataclass, field
from uuid import uuid4

from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class WipeCertificateDB(Base):
    """SQLAlchemy ORM model for the ``wipe_certificates`` table."""

    __tablename__ = "wipe_certificates"

    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False)
    device_serial = Column(String, nullable=False)
    device_name = Column(String, default="")
    capacity_bytes = Column(String, default="0")
    algorithm = Column(String, nullable=False)
    passes = Column(Integer, default=1)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    verification_result = Column(Boolean, default=False)
    certificate_hash = Column(String, default="")
    pdf_path = Column(Text, default="")


@dataclass
class WipeCertificate:
    """In-memory representation of a wipe certificate."""

    device_serial: str
    device_name: str
    capacity_bytes: int
    algorithm: str
    passes: int
    user_id: str = ""
    verification_result: bool = False
    certificate_hash: str = ""
    pdf_path: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None

    def to_db(self) -> WipeCertificateDB:
        """Convert to SQLAlchemy ORM instance."""
        return WipeCertificateDB(
            id=self.id,
            user_id=self.user_id,
            device_serial=self.device_serial,
            device_name=self.device_name,
            capacity_bytes=str(self.capacity_bytes),
            algorithm=self.algorithm,
            passes=self.passes,
            started_at=self.started_at,
            completed_at=self.completed_at,
            verification_result=self.verification_result,
            certificate_hash=self.certificate_hash,
            pdf_path=self.pdf_path,
        )
