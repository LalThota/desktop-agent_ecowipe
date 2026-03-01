"""
Settings view v2 — Premium enterprise configuration panel.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtGui import QColor

from app.config.constants import APP_VERSION
from app.config.settings import settings
from app.integrations.supabase_client import supabase_client


class SettingsView(QWidget):
    """Application settings panel."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(24)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Header
        title = QLabel("Settings")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        subtitle = QLabel("Enterprise configuration and security controls")
        subtitle.setObjectName("pageSubtitle")
        layout.addWidget(subtitle)

        layout.addSpacing(8)

        # ═══ Enterprise Policy ═══════════════════════════════════════════
        layout.addWidget(self._section("Enterprise Policy"))

        policy_card = self._card()
        p = QVBoxLayout(policy_card)
        p.setSpacing(14)

        self._backup_required = QCheckBox("Require backup before wipe")
        self._backup_required.setChecked(settings.require_backup_before_wipe)
        self._backup_required.stateChanged.connect(self._on_backup_policy)
        p.addWidget(self._backup_required)

        desc = QLabel(
            "When enabled, wipe is blocked until a verified backup exists "
            "that is less than the configured maximum age."
        )
        desc.setStyleSheet("font-size: 12px; color: #555570;")
        desc.setWordWrap(True)
        p.addWidget(desc)

        age_row = QHBoxLayout()
        age_row.addWidget(QLabel("Max backup age (hours):"))
        self._age_spin = QSpinBox()
        self._age_spin.setRange(1, 720)
        self._age_spin.setValue(settings.backup_max_age_hours)
        self._age_spin.valueChanged.connect(self._on_age)
        age_row.addWidget(self._age_spin)
        age_row.addStretch()
        p.addLayout(age_row)

        layout.addWidget(policy_card)

        # ═══ Security ════════════════════════════════════════════════════
        layout.addWidget(self._section("Security"))

        sec_card = self._card()
        s = QVBoxLayout(sec_card)
        s.setSpacing(14)

        self._sim_mode = QCheckBox("Wipe simulation mode (no data erased)")
        self._sim_mode.setChecked(settings.wipe_simulation_mode)
        self._sim_mode.stateChanged.connect(self._on_sim)
        s.addWidget(self._sim_mode)

        sim_warn = QLabel(
            "⚠️  When disabled, wipe operations permanently destroy data. "
            "Only disable with a sacrificial device."
        )
        sim_warn.setObjectName("warningBanner")
        sim_warn.setWordWrap(True)
        s.addWidget(sim_warn)

        layout.addWidget(sec_card)

        # ── Advanced ─────────────────────────────────────────────────────────────
        layout.addWidget(self._section("Advanced"))

        adv_card = self._card()
        adv_card.setSizePolicy(adv_card.sizePolicy().horizontalPolicy(), adv_card.sizePolicy().Policy.Minimum)
        adv_layout = QVBoxLayout(adv_card)
        adv_layout.setSpacing(8)
        
        db_label = QLabel("Audit Log Storage:")
        db_label.setStyleSheet("font-size: 13px; color: #94A3B8; font-weight: 600;")
        adv_layout.addWidget(db_label)
        
        db_val = QLabel(settings.database_url if hasattr(settings, "database_url") else str(settings.database_path))
        db_val.setStyleSheet("font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #00F0FF;")
        db_val.setWordWrap(True)
        db_val.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        adv_layout.addWidget(db_val)
        
        adv_layout.addSpacing(4)
        sync_label = QLabel("Cloud Sync Status:")
        sync_label.setStyleSheet("font-size: 13px; color: #94A3B8; font-weight: 600;")
        adv_layout.addWidget(sync_label)
        
        self._sync_status_val = QLabel("Waiting for network...")
        self._sync_status_val.setStyleSheet("font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #00F0FF;")
        self._sync_status_val.setWordWrap(True)
        self._sync_status_val.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        adv_layout.addWidget(self._sync_status_val)
        
        adv_layout.addSpacing(10)
        
        rec_btn = QPushButton("🔓  Test Enterprise Master Key Recovery")
        rec_btn.setObjectName("actionButton")
        rec_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        rec_btn.clicked.connect(self._on_recover)
        adv_layout.addWidget(rec_btn)
        
        layout.addWidget(adv_card)

    def update_sync_status(self, text: str) -> None:
        """Update the cloud sync status label."""
        if hasattr(self, "_sync_status_val"):
            self._sync_status_val.setText(text)

    def _on_recover(self) -> None:
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        from app.core.crypto_engine import decrypt_file
        from pathlib import Path

        enc_path, _ = QFileDialog.getOpenFileName(
            self, "Select Encrypted Backup", str(settings.app_data_dir), "Encrypted Files (*.enc)"
        )
        if not enc_path:
            return
            
        pem_path, _ = QFileDialog.getOpenFileName(
            self, "Select Admin Private Key", str(settings.app_data_dir), "PEM Files (*.pem)"
        )
        if not pem_path:
            return
            
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Save Decrypted Data", str(settings.app_data_dir), "ZIP Files (*.zip)"
        )
        if not out_path:
            return
            
        try:
            priv_key = Path(pem_path).read_bytes()
            decrypt_file(src=Path(enc_path), dst=Path(out_path), private_key_pem=priv_key)
            QMessageBox.information(self, "Recovery Success", f"Successfully recovered backup to:\n{out_path}")
        except Exception as e:
            QMessageBox.critical(self, "Recovery Failed", f"Failed to decrypt backup:\n{e}")

        # ═══ About ═══════════════════════════════════════════════════════
        layout.addWidget(self._section("About"))

        about_card = self._card()
        ab = QVBoxLayout(about_card)

        ab.addWidget(QLabel(f"Secure Device Manager v{APP_VERSION}"))
        ab_desc = QLabel(
            "Enterprise device management with zero-knowledge encryption, "
            "certified secure wipe, and tamper-evident audit logging."
        )
        ab_desc.setStyleSheet("font-size: 12px; color: #555570;")
        ab_desc.setWordWrap(True)
        ab.addWidget(ab_desc)

        layout.addWidget(about_card)
        layout.addStretch()

    def _section(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet(
            "font-size: 14px; font-weight: 700; color: #7B7B95; "
            "letter-spacing: 0.3px;"
        )
        return label

    def _card(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("cardPanel")
        frame.setMaximumWidth(560)
        shadow = QGraphicsDropShadowEffect(frame)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 50))
        shadow.setOffset(0, 4)
        frame.setGraphicsEffect(shadow)
        return frame

    def _on_backup_policy(self, state: int) -> None:
        settings.require_backup_before_wipe = state == Qt.CheckState.Checked.value

    def _on_age(self, value: int) -> None:
        settings.backup_max_age_hours = value

    def _on_sim(self, state: int) -> None:
        settings.wipe_simulation_mode = state == Qt.CheckState.Checked.value
