"""
Logs view v2 — Premium audit log browser.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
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

from app.config.constants import OperationType
from app.core.audit_logger import audit_logger


class LogsView(QWidget):
    """Audit log browser with filtering."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # Header
        title = QLabel("Audit Logs")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        subtitle = QLabel("Tamper-evident, append-only log of all operations")
        subtitle.setObjectName("pageSubtitle")
        layout.addWidget(subtitle)

        layout.addSpacing(4)

        # Filters
        filter_row = QHBoxLayout()
        filter_row.setSpacing(12)

        filter_label = QLabel("Filter:")
        filter_label.setStyleSheet("font-weight: 700; color: #7B7B95;")
        filter_row.addWidget(filter_label)

        self._type_filter = QComboBox()
        self._type_filter.addItem("All Operations", None)
        for op in OperationType:
            self._type_filter.addItem(op.value, op.value)
        self._type_filter.currentIndexChanged.connect(self._load_logs)
        self._type_filter.setMinimumWidth(180)
        filter_row.addWidget(self._type_filter)

        filter_row.addStretch()

        refresh_btn = QPushButton("🔄  Refresh")
        refresh_btn.setMaximumWidth(120)
        refresh_btn.clicked.connect(self._load_logs)
        filter_row.addWidget(refresh_btn)

        layout.addLayout(filter_row)

        # Table
        self._table = QTableWidget()
        self._table.setColumnCount(7)
        self._table.setHorizontalHeaderLabels([
            "Timestamp", "Operation", "Device", "Result", "Duration", "User", "Details"
        ])
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self._table.setAlternatingRowColors(True)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.verticalHeader().setVisible(False)
        layout.addWidget(self._table, 1)

    def _load_logs(self) -> None:
        op_type = self._type_filter.currentData()
        try:
            entries = audit_logger.get_logs(operation_type=op_type, limit=500)
        except Exception:
            entries = []

        self._table.setRowCount(len(entries))

        for row, entry in enumerate(entries):
            ts = entry.started_at.strftime("%Y-%m-%d %H:%M:%S") if entry.started_at else ""
            self._table.setItem(row, 0, QTableWidgetItem(ts))
            self._table.setItem(row, 1, QTableWidgetItem(entry.operation_type))
            self._table.setItem(row, 2, QTableWidgetItem(entry.device_serial))

            result = QTableWidgetItem(entry.result)
            if entry.result == "SUCCESS":
                result.setForeground(QColor("#27C77A"))
            elif entry.result == "FAILED":
                result.setForeground(QColor("#E5334A"))
            elif entry.result == "IN_PROGRESS":
                result.setForeground(QColor("#F5A623"))
            self._table.setItem(row, 3, result)

            self._table.setItem(row, 4, QTableWidgetItem(
                f"{entry.duration_seconds:.1f}s" if entry.duration_seconds else ""
            ))
            self._table.setItem(row, 5, QTableWidgetItem(
                entry.user_id[:8] if entry.user_id else ""
            ))
            self._table.setItem(row, 6, QTableWidgetItem(
                entry.error_details[:80] if entry.error_details else ""
            ))

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._load_logs()
