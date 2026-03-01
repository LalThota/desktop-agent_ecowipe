"""
Certificates view v2 — Premium certificate history browser.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtGui import QColor

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config.settings import settings
from app.models.wipe_certificate import WipeCertificateDB, Base


class CertificatesView(QWidget):
    """Certificate history with PDF view/export."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        title = QLabel("Wipe Certificates")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        subtitle = QLabel("Compliance-grade certificates from verified secure wipe operations")
        subtitle.setObjectName("pageSubtitle")
        layout.addWidget(subtitle)

        layout.addSpacing(4)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)

        self._cert_count = QLabel("0 certificates")
        self._cert_count.setStyleSheet("font-size: 12px; color: #555570; font-weight: 600;")
        toolbar.addWidget(self._cert_count)
        toolbar.addStretch()

        open_btn = QPushButton("📁  Open Folder")
        open_btn.setMaximumWidth(150)
        open_btn.clicked.connect(self._open_folder)
        toolbar.addWidget(open_btn)

        refresh_btn = QPushButton("🔄  Refresh")
        refresh_btn.setMaximumWidth(100)
        refresh_btn.clicked.connect(self._load_certs)
        toolbar.addWidget(refresh_btn)

        layout.addLayout(toolbar)

        # Table
        self._table = QTableWidget()
        self._table.setColumnCount(8)
        self._table.setHorizontalHeaderLabels([
            "Date", "Device", "Serial", "Algorithm", "Passes",
            "Verified", "Certificate ID", "Actions",
        ])
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self._table.setAlternatingRowColors(True)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.verticalHeader().setVisible(False)
        layout.addWidget(self._table, 1)

    def _load_certs(self) -> None:
        try:
            engine = create_engine(f"sqlite:///{settings.database_path}")
            Base.metadata.create_all(engine)
            Session = sessionmaker(bind=engine)
            with Session() as session:
                rows = (
                    session.query(WipeCertificateDB)
                    .order_by(WipeCertificateDB.completed_at.desc())
                    .limit(200)
                    .all()
                )
        except Exception:
            rows = []

        self._cert_count.setText(f"{len(rows)} certificate{'s' if len(rows) != 1 else ''}")
        self._table.setRowCount(len(rows))

        for i, cert in enumerate(rows):
            ts = cert.completed_at.strftime("%Y-%m-%d %H:%M") if cert.completed_at else ""
            self._table.setItem(i, 0, QTableWidgetItem(ts))
            self._table.setItem(i, 1, QTableWidgetItem(cert.device_name or ""))
            self._table.setItem(i, 2, QTableWidgetItem(cert.device_serial or ""))
            self._table.setItem(i, 3, QTableWidgetItem(cert.algorithm or ""))
            self._table.setItem(i, 4, QTableWidgetItem(str(cert.passes or 0)))

            verified = QTableWidgetItem("✓ PASSED" if cert.verification_result else "✗ FAILED")
            verified.setForeground(
                QColor("#27C77A") if cert.verification_result else QColor("#E5334A")
            )
            self._table.setItem(i, 5, verified)

            self._table.setItem(i, 6, QTableWidgetItem(
                cert.id[:12] + "…" if cert.id else ""
            ))

            if cert.pdf_path and os.path.exists(cert.pdf_path):
                btn = QPushButton("📄 View")
                btn.setMaximumWidth(80)
                pdf_path = cert.pdf_path
                btn.clicked.connect(lambda _, p=pdf_path: self._open_pdf(p))
                self._table.setCellWidget(i, 7, btn)

    def _open_pdf(self, path: str) -> None:
        try:
            if sys.platform == "win32":
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
        except Exception:
            pass

    def _open_folder(self) -> None:
        try:
            cert_dir = str(settings.certificates_dir)
            if sys.platform == "win32":
                os.startfile(cert_dir)
            elif sys.platform == "darwin":
                subprocess.run(["open", cert_dir])
            else:
                subprocess.run(["xdg-open", cert_dir])
        except Exception:
            pass

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._load_certs()
