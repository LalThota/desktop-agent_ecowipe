"""
Action view v2 — Device info panel with two large gradient action buttons.

Displays a centered card with device details and two prominent choices:
  🟢 Backup Data (blue gradient)
  🔴 Secure Wipe (red gradient)

Enforces enterprise backup-before-wipe policy.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtGui import QColor

from app.config.constants import DeviceStatus, DeviceType
from app.config.settings import settings
from app.models.device import Device
from app.ui.components.status_badge import StatusBadge


_TYPE_LABELS = {
    DeviceType.USB: "USB Drive",
    DeviceType.HDD: "Hard Disk Drive",
    DeviceType.SSD: "Solid State Drive",
    DeviceType.NVME: "NVMe SSD",
    DeviceType.SD_CARD: "SD Card",
    DeviceType.UNKNOWN: "Unknown",
}


class ActionView(QWidget):
    """Guided action selection panel for selected device."""

    backup_requested = Signal(object)
    wipe_requested = Signal(object)
    go_back = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._device: Device | None = None
        self._has_valid_backup = False
        self.setObjectName("actionView")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # ── Back button ──────────────────────────────────────────────────
        back_row = QHBoxLayout()
        back_btn = QPushButton("←  Back to Devices")
        back_btn.setObjectName("backButton")
        back_btn.setMaximumWidth(180)
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.clicked.connect(self.go_back.emit)
        back_row.addWidget(back_btn)
        back_row.addStretch()
        layout.addLayout(back_row)
        layout.addSpacing(24)

        # ── Centered container ───────────────────────────────────────────
        container = QFrame()
        container.setObjectName("cardPanel")
        container.setMaximumWidth(560)
        container.setMinimumWidth(480)

        shadow = QGraphicsDropShadowEffect(container)
        shadow.setBlurRadius(40)
        shadow.setColor(QColor(0, 0, 0, 80))
        shadow.setOffset(0, 8)
        container.setGraphicsEffect(shadow)

        c_layout = QVBoxLayout(container)
        c_layout.setSpacing(20)
        c_layout.setContentsMargins(32, 28, 32, 28)

        # ── Question ─────────────────────────────────────────────────────
        question = QLabel("What would you like to do with this device?")
        question.setObjectName("pageTitle")
        question.setStyleSheet("font-size: 20px; color: #FFFFFF;")
        question.setWordWrap(True)
        question.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_layout.addWidget(question)

        c_layout.addSpacing(4)

        # ── Device Info Card ─────────────────────────────────────────────
        info_card = QFrame()
        info_card.setObjectName("infoPanel")
        info_layout = QVBoxLayout(info_card)
        info_layout.setSpacing(8)
        info_layout.setContentsMargins(20, 16, 20, 16)

        # Device name row
        name_row = QHBoxLayout()
        self._dev_icon = QLabel("🔌")
        self._dev_icon.setStyleSheet("font-size: 24px;")
        name_row.addWidget(self._dev_icon)

        name_col = QVBoxLayout()
        name_col.setSpacing(2)
        self._dev_name = QLabel("")
        self._dev_name.setStyleSheet(
            "font-size: 16px; font-weight: 700; color: #FFFFFF;"
        )
        name_col.addWidget(self._dev_name)

        self._dev_serial = QLabel("")
        self._dev_serial.setStyleSheet(
            "font-family: 'JetBrains Mono', 'Consolas', monospace; "
            "font-size: 11px; color: #555570; letter-spacing: 0.5px;"
        )
        name_col.addWidget(self._dev_serial)
        name_row.addLayout(name_col, 1)

        self._dev_badge = StatusBadge(DeviceStatus.IDLE)
        name_row.addWidget(self._dev_badge, 0, Qt.AlignmentFlag.AlignTop)
        info_layout.addLayout(name_row)

        # Details row
        details_row = QHBoxLayout()
        self._dev_capacity = QLabel("")
        self._dev_capacity.setStyleSheet("font-size: 12px; color: #7B7B95;")
        details_row.addWidget(self._dev_capacity)
        details_row.addStretch()
        self._dev_mount = QLabel("")
        self._dev_mount.setStyleSheet("font-size: 12px; color: #44445A;")
        details_row.addWidget(self._dev_mount)
        info_layout.addLayout(details_row)

        c_layout.addWidget(info_card)

        # ── SSD Warning ──────────────────────────────────────────────────
        self._ssd_warn = QLabel(
            "⚡  This is an SSD — single-pass random wipe is recommended for flash storage"
        )
        self._ssd_warn.setObjectName("infoBanner")
        self._ssd_warn.setWordWrap(True)
        self._ssd_warn.setVisible(False)
        c_layout.addWidget(self._ssd_warn)

        # ── Policy Warning ───────────────────────────────────────────────
        self._policy_label = QLabel()
        self._policy_label.setObjectName("warningBanner")
        self._policy_label.setWordWrap(True)
        self._policy_label.setVisible(False)
        c_layout.addWidget(self._policy_label)

        c_layout.addSpacing(4)

        # ── Action Buttons ───────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(16)

        # Backup button
        backup_col = QVBoxLayout()
        backup_col.setSpacing(8)

        self._backup_btn = QPushButton("☁   Backup Data")
        self._backup_btn.setObjectName("backupActionBtn")
        self._backup_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._backup_btn.clicked.connect(self._on_backup)
        backup_col.addWidget(self._backup_btn)

        backup_sub = QLabel("Secure encrypted backup to cloud or local")
        backup_sub.setStyleSheet(
            "font-size: 11px; color: #555570; letter-spacing: 0.2px;"
        )
        backup_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        backup_col.addWidget(backup_sub)

        btn_row.addLayout(backup_col, 1)

        # Wipe button
        wipe_col = QVBoxLayout()
        wipe_col.setSpacing(8)

        self._wipe_btn = QPushButton("🗑   Secure Wipe")
        self._wipe_btn.setObjectName("wipeActionBtn")
        self._wipe_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._wipe_btn.clicked.connect(self._on_wipe)
        wipe_col.addWidget(self._wipe_btn)

        wipe_sub = QLabel("Permanent certified data destruction")
        wipe_sub.setStyleSheet(
            "font-size: 11px; color: #555570; letter-spacing: 0.2px;"
        )
        wipe_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        wipe_col.addWidget(wipe_sub)

        btn_row.addLayout(wipe_col, 1)

        c_layout.addLayout(btn_row)

        layout.addWidget(container, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()

    # ── Public API ───────────────────────────────────────────────────────

    def set_device(self, device: Device) -> None:
        self._device = device

        _icons = {
            DeviceType.USB: "🔌", DeviceType.HDD: "💿", DeviceType.SSD: "⚡",
            DeviceType.NVME: "⚡", DeviceType.SD_CARD: "📇", DeviceType.UNKNOWN: "❓",
        }
        self._dev_icon.setText(_icons.get(device.device_type, "❓"))
        self._dev_name.setText(device.name)
        self._dev_serial.setText(device.serial_number)
        self._dev_capacity.setText(
            f"{device.capacity_gb} GB  ·  {_TYPE_LABELS.get(device.device_type, 'Unknown')}"
        )
        self._dev_mount.setText(f"Mount: {device.mount_path}")
        self._dev_badge.set_status(device.status)

        # SSD warning
        is_ssd = device.device_type in (DeviceType.SSD, DeviceType.NVME)
        self._ssd_warn.setVisible(is_ssd)

        # Button state
        available = device.status not in (
            DeviceStatus.SYSTEM_DISK, DeviceStatus.LOCKED, DeviceStatus.IN_PROGRESS,
        )
        self._backup_btn.setEnabled(available)
        self._update_wipe_button(device)

    def set_backup_status(self, has_valid_backup: bool) -> None:
        self._has_valid_backup = has_valid_backup
        if self._device:
            self._update_wipe_button(self._device)

    def _update_wipe_button(self, device: Device) -> None:
        if device.status in (DeviceStatus.SYSTEM_DISK, DeviceStatus.LOCKED, DeviceStatus.IN_PROGRESS):
            self._wipe_btn.setEnabled(False)
            if device.status == DeviceStatus.SYSTEM_DISK:
                self._policy_label.setText(
                    "⚠️  System Disk Protection: You cannot wipe the drive "
                    "containing your operating system."
                )
                self._policy_label.setVisible(True)
                self._backup_btn.setEnabled(False)
            else:
                self._policy_label.setVisible(False)
            return

        if settings.require_backup_before_wipe and not self._has_valid_backup:
            self._wipe_btn.setEnabled(False)
            self._policy_label.setText(
                "⚠  Enterprise policy requires a valid backup (< 24h old) "
                "before wiping. Backup this device first."
            )
            self._policy_label.setVisible(True)
        else:
            self._wipe_btn.setEnabled(True)
            self._policy_label.setVisible(False)

    def _on_backup(self) -> None:
        if self._device:
            self.backup_requested.emit(self._device)

    def _on_wipe(self) -> None:
        if self._device:
            self.wipe_requested.emit(self._device)
