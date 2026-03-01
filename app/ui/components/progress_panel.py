"""
Progress panel — live progress indicator with pass information.

Combines a QProgressBar with status text and pass counter labels.
Used by both backup and wipe flows.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
)

from app.ui.styles.theme import Colors


class ProgressPanel(QFrame):
    """Composite widget showing operation progress."""

    def __init__(self, title: str = "Operation Progress", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("progressPanel")
        self._build_ui(title)
        self.reset()

    def _build_ui(self, title: str) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(0, 0, 0, 0)

        # ── Title ────────────────────────────────────────────────────────
        self._title = QLabel(title)
        self._title.setObjectName("headingMedium")
        layout.addWidget(self._title)

        # ── Status text ──────────────────────────────────────────────────
        self._status = QLabel("Waiting…")
        self._status.setObjectName("caption")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)

        # ── Progress bar ─────────────────────────────────────────────────
        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setTextVisible(True)
        self._bar.setFormat("%p%")
        self._bar.setMinimumHeight(24)
        layout.addWidget(self._bar)

        # ── Bottom row: pass info + percentage ───────────────────────────
        bottom_row = QHBoxLayout()
        self._pass_label = QLabel("")
        self._pass_label.setObjectName("caption")
        bottom_row.addWidget(self._pass_label)

        bottom_row.addStretch()

        self._pct_label = QLabel("0%")
        self._pct_label.setObjectName("caption")
        self._pct_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-weight: 600;")
        bottom_row.addWidget(self._pct_label)
        layout.addLayout(bottom_row)

    # ── Public API ───────────────────────────────────────────────────────

    def set_title(self, title: str) -> None:
        self._title.setText(title)

    def set_status(self, message: str) -> None:
        self._status.setText(message)

    def set_progress(self, percent: int) -> None:
        self._bar.setValue(min(max(percent, 0), 100))
        self._pct_label.setText(f"{percent}%")

    def set_pass_info(self, current: int, total: int) -> None:
        self._pass_label.setText(f"Pass {current} / {total}")

    def set_wipe_mode(self, enabled: bool = True) -> None:
        """Switch the progress bar to red wipe styling."""
        if enabled:
            self._bar.setObjectName("wipeProgressBar")
        else:
            self._bar.setObjectName("")
        self._bar.style().unpolish(self._bar)
        self._bar.style().polish(self._bar)

    def reset(self) -> None:
        """Reset all indicators to their initial state."""
        self._status.setText("Waiting…")
        self._bar.setValue(0)
        self._pass_label.setText("")
        self._pct_label.setText("0%")
