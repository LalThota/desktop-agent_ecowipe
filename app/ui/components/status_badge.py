"""
Status badge widget — coloured label showing the current device state.

Applies a styled background colour based on the device status enum and
uses Qt dynamic properties so the QSS stylesheet can further customise
appearance via ``#statusBadge[status="..."]`` selectors.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

from app.config.constants import DeviceStatus
from app.ui.styles.theme import BadgeColors


_BADGE_COLORS: dict[DeviceStatus, str] = {
    DeviceStatus.IDLE: BadgeColors.IDLE,
    DeviceStatus.BACKED_UP: BadgeColors.BACKED_UP,
    DeviceStatus.IN_PROGRESS: BadgeColors.IN_PROGRESS,
    DeviceStatus.WIPED: BadgeColors.WIPED,
    DeviceStatus.LOCKED: BadgeColors.LOCKED,
    DeviceStatus.SYSTEM_DISK: BadgeColors.SYSTEM_DISK,
}

_TEXT_COLORS: dict[DeviceStatus, str] = {
    DeviceStatus.IDLE: "#8A8A99",
    DeviceStatus.BACKED_UP: "#6BA3FF",
    DeviceStatus.IN_PROGRESS: "#F5A623",
    DeviceStatus.WIPED: "#27C77A",
    DeviceStatus.LOCKED: "#E5334A",
    DeviceStatus.SYSTEM_DISK: "#666666",
}


class StatusBadge(QLabel):
    """Small coloured label that displays a device status string."""

    def __init__(self, status: DeviceStatus, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("statusBadge")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_status(status)

    def set_status(self, status: DeviceStatus) -> None:
        """Update the badge text and colours."""
        self._status = status
        self.setText(status.value)
        self.setProperty("status", status.name)

        bg = _BADGE_COLORS.get(status, BadgeColors.IDLE)
        fg = _TEXT_COLORS.get(status, "#8A8A99")
        self.setStyleSheet(
            f"background-color: {bg}; color: {fg}; "
            f"border-radius: 4px; padding: 3px 10px; "
            f"font-size: 11px; font-weight: 600; "
            f"letter-spacing: 0.5px;"
        )
        self.style().unpolish(self)
        self.style().polish(self)
