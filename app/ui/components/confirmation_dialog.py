"""
Triple confirmation dialog — three-step confirmation for destructive operations.

Step 1: Modal warning — "You are about to permanently erase [Device Name]"
Step 2: User must type exact device serial number
Step 3: Checkbox — "I understand this action is permanent and irreversible"
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from app.models.device import Device
from app.ui.styles.theme import Colors


class ConfirmationDialog(QDialog):
    """Three-step confirmation dialog for wipe operations.

    Returns ``QDialog.DialogCode.Accepted`` only when all three steps
    are satisfied.
    """

    def __init__(self, device: Device, parent=None) -> None:
        super().__init__(parent)
        self._device = device
        self.setWindowTitle("Confirm Data Destruction")
        self.setMinimumWidth(480)
        self.setModal(True)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(28, 28, 28, 28)

        # ── Step 1: Warning ──────────────────────────────────────────────
        warning_icon = QLabel("⚠️")
        warning_icon.setStyleSheet("font-size: 36px;")
        warning_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(warning_icon)

        title = QLabel("Permanent Data Destruction")
        title.setObjectName("headingLarge")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"color: {Colors.ACCENT_RED}; font-weight: 700;")
        layout.addWidget(title)

        warning_text = QLabel(
            f"You are about to <b>permanently erase all data</b> on:<br>"
            f"<br>"
            f"<b>{self._device.name}</b><br>"
            f"Mount: {self._device.mount_path}<br>"
            f"Capacity: {self._device.capacity_gb} GB"
        )
        warning_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        warning_text.setWordWrap(True)
        warning_text.setStyleSheet("font-size: 14px; line-height: 1.6;")
        layout.addWidget(warning_text)

        # ── Separator ────────────────────────────────────────────────────
        sep = QLabel()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background-color: {Colors.BORDER};")
        layout.addWidget(sep)

        # ── Step 2: Type serial number ───────────────────────────────────
        serial_label = QLabel(
            f"Type the device serial number to confirm:"
        )
        serial_label.setStyleSheet("font-weight: 600;")
        layout.addWidget(serial_label)

        serial_display = QLabel(self._device.serial_number)
        serial_display.setObjectName("monoText")
        serial_display.setStyleSheet(
            f"background-color: {Colors.SURFACE}; "
            f"padding: 8px 12px; border-radius: 6px; "
            f"font-family: 'JetBrains Mono', monospace; font-size: 13px; "
            f"color: {Colors.ACCENT_YELLOW};"
        )
        serial_display.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        layout.addWidget(serial_display)

        self._serial_input = QLineEdit()
        self._serial_input.setPlaceholderText("Enter serial number…")
        self._serial_input.textChanged.connect(self._validate)
        layout.addWidget(self._serial_input)

        self._serial_error = QLabel("")
        self._serial_error.setStyleSheet(f"color: {Colors.ACCENT_RED}; font-size: 12px;")
        layout.addWidget(self._serial_error)

        # ── Step 3: Acknowledgement checkbox ─────────────────────────────
        self._ack_checkbox = QCheckBox(
            "I understand this action is permanent and irreversible"
        )
        self._ack_checkbox.setStyleSheet("font-weight: 500; padding: 4px;")
        self._ack_checkbox.stateChanged.connect(self._validate)
        layout.addWidget(self._ack_checkbox)

        # ── Buttons ──────────────────────────────────────────────────────
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("cancelButton")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        btn_layout.addStretch()

        self._confirm_btn = QPushButton("🗑  Erase Device")
        self._confirm_btn.setObjectName("wipeButton")
        self._confirm_btn.setEnabled(False)
        self._confirm_btn.clicked.connect(self.accept)
        btn_layout.addWidget(self._confirm_btn)

        layout.addLayout(btn_layout)

    def _validate(self) -> None:
        """Enable the confirm button only when all three conditions are met."""
        serial_match = (
            self._serial_input.text().strip() == self._device.serial_number
        )
        ack_checked = self._ack_checkbox.isChecked()

        if self._serial_input.text() and not serial_match:
            self._serial_error.setText("Serial number does not match.")
        else:
            self._serial_error.setText("")

        self._confirm_btn.setEnabled(serial_match and ack_checked)
