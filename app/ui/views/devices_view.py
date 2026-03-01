"""
Devices view v2 — Auto-detected device grid with guided selection.

Displays devices in a responsive card grid. Empty state shows a 
pulsing scanner icon. Emits ``device_selected`` on card click.
"""

from __future__ import annotations

from typing import List

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.models.device import Device
from app.ui.components.device_card import DeviceCard


class DevicesView(QWidget):
    """Grid display of detected storage devices."""

    device_selected = Signal(object)  # Device

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("devicesView")
        self._cards: list[DeviceCard] = []
        self._selected_device: Device | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── Header ───────────────────────────────────────────────────────
        header_area = QWidget()
        h_layout = QVBoxLayout(header_area)
        h_layout.setContentsMargins(0, 0, 0, 16)
        h_layout.setSpacing(6)

        title = QLabel("Connected Devices")
        title.setObjectName("pageTitle")
        h_layout.addWidget(title)

        subtitle = QLabel("Select a device to backup or securely wipe")
        subtitle.setObjectName("pageSubtitle")
        h_layout.addWidget(subtitle)

        main_layout.addWidget(header_area)

        # ── Empty State ──────────────────────────────────────────────────
        self._empty_widget = QWidget()
        empty_layout = QVBoxLayout(self._empty_widget)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(16)

        empty_icon = QLabel("🔍")
        empty_icon.setStyleSheet("font-size: 48px;")
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_icon)

        empty_title = QLabel("No Devices Detected")
        empty_title.setStyleSheet(
            "font-size: 18px; font-weight: 700; color: #555570;"
        )
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_title)

        empty_desc = QLabel(
            "Connect a USB drive, external HDD, or SSD to get started.\n"
            "Devices are automatically detected."
        )
        empty_desc.setStyleSheet("font-size: 13px; color: #3A3A55;")
        empty_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_desc.setWordWrap(True)
        empty_layout.addWidget(empty_desc)

        main_layout.addWidget(self._empty_widget)

        # ── Scroll area for cards ────────────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        self._grid_container = QWidget()
        self._grid_layout = QGridLayout(self._grid_container)
        self._grid_layout.setSpacing(16)
        self._grid_layout.setContentsMargins(0, 0, 0, 0)
        self._grid_layout.setAlignment(
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
        )

        scroll.setWidget(self._grid_container)
        main_layout.addWidget(scroll, 1)

    def update_devices(self, devices: List[Device]) -> None:
        """Replace all cards with the new device list."""
        for card in self._cards:
            card.deleteLater()
        self._cards.clear()

        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        has_devices = len(devices) > 0
        self._empty_widget.setVisible(not has_devices)

        cols = 3
        for idx, device in enumerate(devices):
            card = DeviceCard(device)
            card.clicked.connect(self._on_card_clicked)
            self._cards.append(card)
            self._grid_layout.addWidget(card, idx // cols, idx % cols)

        # Restore selection
        if self._selected_device:
            for card in self._cards:
                if card.device.serial_number == self._selected_device.serial_number:
                    card.set_selected(True)
                    break

    def _on_card_clicked(self, device: Device) -> None:
        self._selected_device = device
        for card in self._cards:
            card.set_selected(card.device.serial_number == device.serial_number)
        self.device_selected.emit(device)

    def get_selected_device(self) -> Device | None:
        return self._selected_device
