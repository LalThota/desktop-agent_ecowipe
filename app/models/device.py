"""
Device data model.

Represents a physical storage device detected on the system.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4

from app.config.constants import DeviceStatus, DeviceType


@dataclass
class Device:
    """Represents a detected physical storage device."""

    name: str
    serial_number: str
    capacity_bytes: int
    device_type: DeviceType
    mount_path: str
    is_system_disk: bool = False
    status: DeviceStatus = DeviceStatus.IDLE
    id: str = field(default_factory=lambda: str(uuid4()))

    @property
    def capacity_gb(self) -> float:
        """Return capacity in GiB rounded to one decimal place."""
        return round(self.capacity_bytes / (1024 ** 3), 1)

    @property
    def display_name(self) -> str:
        """Human-friendly label: ``name (mount_path)``."""
        return f"{self.name} ({self.mount_path})"

    def __post_init__(self) -> None:
        if self.is_system_disk:
            self.status = DeviceStatus.SYSTEM_DISK
