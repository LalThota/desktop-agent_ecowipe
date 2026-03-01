"""
Wipe view v2 — Fully automated wipe flow.

Algorithm selection → Triple confirmation → Auto wipe → Auto verify →
Auto certificate → Success screen. UI locked during wipe.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtGui import QColor

from app.config.constants import DeviceStatus, WipeAlgorithm
from app.config.settings import settings
from app.core.wipe_manager import WipeWorker
from app.models.device import Device
from app.ui.components.confirmation_dialog import ConfirmationDialog


class WipeView(QWidget):
    """Fully automated wipe flow with live progress."""

    wipe_complete = Signal(str, str)
    wipe_started = Signal()
    wipe_ended = Signal()
    go_back = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._device: Device | None = None
        self._worker: WipeWorker | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── Back button ──────────────────────────────────────────────────
        back_row = QHBoxLayout()
        self._back_btn = QPushButton("←  Back")
        self._back_btn.setObjectName("backButton")
        self._back_btn.setMaximumWidth(120)
        self._back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._back_btn.clicked.connect(self.go_back.emit)
        back_row.addWidget(self._back_btn)
        back_row.addStretch()
        layout.addLayout(back_row)
        layout.addSpacing(16)

        # ── Title ────────────────────────────────────────────────────────
        title = QLabel("🗑  Secure Device Wipe")
        title.setObjectName("pageTitle")
        title.setStyleSheet("font-size: 22px; color: #E5334A;")
        layout.addWidget(title)
        layout.addSpacing(4)

        self._dev_info = QLabel("")
        self._dev_info.setStyleSheet("font-size: 12px; color: #555570;")
        layout.addWidget(self._dev_info)
        layout.addSpacing(20)

        # ═══ Config Section ══════════════════════════════════════════════
        self._config_section = QFrame()
        self._config_section.setObjectName("cardPanel")
        self._config_section.setMaximumWidth(520)

        c_layout = QVBoxLayout(self._config_section)
        c_layout.setSpacing(16)
        c_layout.setContentsMargins(28, 24, 28, 24)

        # Simulation warning
        if settings.wipe_simulation_mode:
            sim = QLabel("🧪  SIMULATION MODE — No actual data will be erased")
            sim.setObjectName("warningBanner")
            sim.setWordWrap(True)
            c_layout.addWidget(sim)

        # Algorithm selector
        algo_label = QLabel("Wipe Algorithm")
        algo_label.setStyleSheet("font-weight: 700; font-size: 13px; color: #C0C0D8;")
        c_layout.addWidget(algo_label)

        self._algo_combo = QComboBox()
        for algo in WipeAlgorithm:
            if algo == WipeAlgorithm.DOD_5220_22M:
                self._algo_combo.addItem("DoD 5220.22-M  ·  3 passes", algo)
            elif algo == WipeAlgorithm.GUTMANN:
                self._algo_combo.addItem("Gutmann  ·  35 passes", algo)
            else:
                self._algo_combo.addItem("Single Pass Random  ·  1 pass", algo)
        self._algo_combo.currentIndexChanged.connect(self._update_desc)
        c_layout.addWidget(self._algo_combo)

        self._algo_desc = QLabel(
            "Zeros → Ones → Random. Meets US DoD standard for certified destruction."
        )
        self._algo_desc.setStyleSheet("font-size: 11px; color: #555570;")
        self._algo_desc.setWordWrap(True)
        c_layout.addWidget(self._algo_desc)

        # Danger warning
        danger = QLabel(
            "⚠️  This operation is IRREVERSIBLE. All data on this device "
            "will be permanently destroyed."
        )
        danger.setObjectName("errorBanner")
        danger.setWordWrap(True)
        c_layout.addWidget(danger)

        # Start button
        self._start_btn = QPushButton("🗑  Begin Secure Wipe")
        self._start_btn.setObjectName("dangerBtn")
        self._start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._start_btn.setMinimumHeight(48)
        self._start_btn.clicked.connect(self._on_start)
        c_layout.addWidget(self._start_btn)

        layout.addWidget(self._config_section)
        layout.addSpacing(16)

        # ═══ Progress Section ════════════════════════════════════════════
        self._progress_section = QFrame()
        self._progress_section.setObjectName("cardPanel")
        self._progress_section.setMaximumWidth(520)
        self._progress_section.setVisible(False)

        p_layout = QVBoxLayout(self._progress_section)
        p_layout.setSpacing(14)
        p_layout.setContentsMargins(28, 24, 28, 24)

        # Lock banner
        self._lock_banner = QLabel(
            "🔒  UI locked — wipe in progress. Do not disconnect the device."
        )
        self._lock_banner.setObjectName("warningBanner")
        self._lock_banner.setWordWrap(True)
        p_layout.addWidget(self._lock_banner)

        self._progress_status = QLabel("Preparing wipe…")
        self._progress_status.setStyleSheet("font-size: 14px; font-weight: 600; color: #C0C0D8;")
        p_layout.addWidget(self._progress_status)

        self._progress_bar = QProgressBar()
        self._progress_bar.setObjectName("wipeProgressBar")
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setFormat("%p%")
        p_layout.addWidget(self._progress_bar)

        pass_row = QHBoxLayout()
        self._pass_label = QLabel("")
        self._pass_label.setStyleSheet("font-size: 12px; color: #7B7B95;")
        pass_row.addWidget(self._pass_label)
        pass_row.addStretch()
        self._pct_label = QLabel("0%")
        self._pct_label.setStyleSheet("font-size: 14px; font-weight: 700; color: #E5334A;")
        pass_row.addWidget(self._pct_label)
        p_layout.addLayout(pass_row)

        layout.addWidget(self._progress_section)

        # ═══ Success Section ═════════════════════════════════════════════
        self._success_section = QFrame()
        self._success_section.setObjectName("cardPanel")
        self._success_section.setMaximumWidth(520)
        self._success_section.setVisible(False)

        s_layout = QVBoxLayout(self._success_section)
        s_layout.setSpacing(14)
        s_layout.setContentsMargins(28, 28, 28, 28)

        success_icon = QLabel("✅")
        success_icon.setStyleSheet("font-size: 44px;")
        success_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s_layout.addWidget(success_icon)

        success_title = QLabel("Device Wiped & Verified")
        success_title.setStyleSheet("font-size: 20px; font-weight: 700; color: #27C77A;")
        success_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s_layout.addWidget(success_title)

        success_desc = QLabel("Certificate generated automatically")
        success_desc.setStyleSheet("font-size: 13px; color: #555570;")
        success_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s_layout.addWidget(success_desc)

        self._cert_label = QLabel("")
        self._cert_label.setObjectName("successBanner")
        self._cert_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s_layout.addWidget(self._cert_label)

        done_btn = QPushButton("Done — Return to Devices")
        done_btn.setObjectName("primaryBtn")
        done_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        done_btn.clicked.connect(self.go_back.emit)
        s_layout.addWidget(done_btn)

        layout.addWidget(self._success_section)

        # ── Error ────────────────────────────────────────────────────────
        self._error_label = QLabel("")
        self._error_label.setObjectName("errorBanner")
        self._error_label.setWordWrap(True)
        self._error_label.setMaximumWidth(520)
        self._error_label.setVisible(False)
        layout.addWidget(self._error_label)

        layout.addStretch()

    # ── Public API ───────────────────────────────────────────────────────

    def set_device(self, device: Device) -> None:
        self._device = device
        self._dev_info.setText(
            f"Device: {device.name}  ·  {device.serial_number}  ·  {device.capacity_gb} GB"
        )
        self._reset()

    # ── Algorithm description ────────────────────────────────────────────

    def _update_desc(self) -> None:
        algo = self._algo_combo.currentData()
        descs = {
            WipeAlgorithm.DOD_5220_22M: "Zeros → Ones → Random. Meets US DoD standard.",
            WipeAlgorithm.GUTMANN: "35-pass full pattern suite. Maximum security, longest time.",
            WipeAlgorithm.SINGLE_PASS_RANDOM: "Single random pass. Fast, recommended for SSDs.",
        }
        self._algo_desc.setText(descs.get(algo, ""))

    # ── Wipe execution ───────────────────────────────────────────────────

    def _on_start(self) -> None:
        if not self._device:
            return

        dialog = ConfirmationDialog(self._device, self)
        if dialog.exec() != ConfirmationDialog.DialogCode.Accepted:
            return

        # Lock everything
        self._config_section.setVisible(False)
        self._back_btn.setEnabled(False)
        self._progress_section.setVisible(True)
        self._error_label.setVisible(False)
        self.wipe_started.emit()

        algo = self._algo_combo.currentData()
        self._worker = WipeWorker(self._device, algo)
        self._worker.wipe_progress.connect(self._on_progress)
        self._worker.status_message.connect(self._on_status)
        self._worker.wipe_complete.connect(self._on_complete)
        self._worker.wipe_failed.connect(self._on_failed)
        self._worker.start()

    def _on_progress(self, pct: int, current_pass: int, total_passes: int) -> None:
        self._progress_bar.setValue(pct)
        self._pct_label.setText(f"{pct}%")
        self._pass_label.setText(f"Pass {current_pass} / {total_passes}")

    def _on_status(self, msg: str) -> None:
        self._progress_status.setText(msg)

    def _on_complete(self, serial: str, cert_id: str) -> None:
        self._progress_section.setVisible(False)
        self._success_section.setVisible(True)
        self._cert_label.setText(f"📜  Certificate ID: {cert_id[:12]}…")
        self._back_btn.setEnabled(True)
        self.wipe_ended.emit()
        self.wipe_complete.emit(serial, cert_id)

    def _on_failed(self, error: str) -> None:
        self._progress_section.setVisible(False)
        self._config_section.setVisible(True)
        self._error_label.setText(f"✗  Wipe failed: {error}")
        self._error_label.setVisible(True)
        self._back_btn.setEnabled(True)
        self.wipe_ended.emit()

    def _reset(self) -> None:
        self._config_section.setVisible(True)
        self._progress_section.setVisible(False)
        self._progress_bar.setValue(0)
        self._pct_label.setText("0%")
        self._pass_label.setText("")
        self._success_section.setVisible(False)
        self._error_label.setVisible(False)
        self._back_btn.setEnabled(True)
