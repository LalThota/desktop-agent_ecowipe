"""
Device card v2 — premium styled card for detected storage devices.

Shows device icon, name, serial, capacity, type, mount path, and status.
Emits ``clicked`` when selected. System disks are visually dimmed.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QGraphicsDropShadowEffect,
)
from PySide6.QtGui import QColor

from app.config.constants import DeviceStatus, DeviceType
from app.models.device import Device
from app.ui.components.status_badge import StatusBadge


_TYPE_ICONS: dict[DeviceType, str] = {
    DeviceType.USB: "🔌",
    DeviceType.HDD: "💿",
    DeviceType.SSD: "⚡",
    DeviceType.NVME: "⚡",
    DeviceType.SD_CARD: "📇",
    DeviceType.UNKNOWN: "❓",
}

_TYPE_LABELS: dict[DeviceType, str] = {
    DeviceType.USB: "USB Drive",
    DeviceType.HDD: "Hard Disk Drive",
    DeviceType.SSD: "Solid State Drive",
    DeviceType.NVME: "NVMe SSD",
    DeviceType.SD_CARD: "SD Card",
    DeviceType.UNKNOWN: "Unknown Device",
}


class DeviceCard(QFrame):
    """Clickable card widget representing a storage device."""

    clicked = Signal(object)  # Device

    def __init__(self, device: Device, parent=None) -> None:
        super().__init__(parent)
        self._device = device
        self._selected = False
        self.setObjectName("deviceCard")
        self.setFixedSize(280, 160)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        if device.is_system_disk:
            self.setProperty("systemDisk", True)
            self.setCursor(Qt.CursorShape.ForbiddenCursor)
        else:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._build_ui()

        # Subtle shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 60))
        shadow.setOffset(0, 4)
        self.setGraphicsEffect(shadow)

    @property
    def device(self) -> Device:
        return self._device

    def set_selected(self, selected: bool) -> None:
        self._selected = selected
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)

    def update_device(self, device: Device) -> None:
        self._device = device
        icon = _TYPE_ICONS.get(device.device_type, "❓")
        self._icon_label.setText(icon)
        self._name_label.setText(device.name)
        self._serial_label.setText(device.serial_number)
        self._capacity_label.setText(
            f"{device.capacity_gb} GB  ·  {_TYPE_LABELS.get(device.device_type, 'Unknown')}"
        )
        self._mount_label.setText(device.mount_path)
        self._badge.set_status(device.status)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        layout.setContentsMargins(18, 16, 18, 16)

        # Top row: icon + name + badge
        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        self._icon_label = QLabel(_TYPE_ICONS.get(self._device.device_type, "❓"))
        self._icon_label.setObjectName("deviceCardIcon")
        self._icon_label.setFixedSize(36, 36)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_row.addWidget(self._icon_label)

        name_col = QVBoxLayout()
        name_col.setSpacing(2)
        self._name_label = QLabel(self._device.name)
        self._name_label.setObjectName("deviceCardName")
        name_col.addWidget(self._name_label)

        self._serial_label = QLabel(self._device.serial_number)
        self._serial_label.setObjectName("deviceCardSerial")
        name_col.addWidget(self._serial_label)
        top_row.addLayout(name_col, 1)

        self._badge = StatusBadge(self._device.status)
        top_row.addWidget(self._badge, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(top_row)

        layout.addSpacing(4)

        # Capacity + type
        self._capacity_label = QLabel(
            f"{self._device.capacity_gb} GB  ·  {_TYPE_LABELS.get(self._device.device_type, 'Unknown')}"
        )
        self._capacity_label.setObjectName("deviceCardCapacity")
        layout.addWidget(self._capacity_label)

        # Mount path
        self._mount_label = QLabel(self._device.mount_path)
        self._mount_label.setObjectName("deviceCardMount")
        layout.addWidget(self._mount_label)

        layout.addStretch()

    def mousePressEvent(self, event) -> None:
        self.clicked.emit(self._device)
        super().mousePressEvent(event)
