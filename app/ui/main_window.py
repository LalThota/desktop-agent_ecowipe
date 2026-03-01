"""
Main window v2 — Premium guided device-first workflow.

Sidebar navigation with stacked content views. Smart flow:
  Devices → Select → Action Selection → Backup / Wipe → Done
"""

from __future__ import annotations

from typing import List

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.config.constants import APP_NAME, APP_VERSION, DeviceStatus
from app.core.device_detector import DeviceDetectorThread
from app.models.device import Device
from app.ui.views.action_view import ActionView
from app.ui.views.backup_view import BackupView
from app.ui.views.certificates_view import CertificatesView
from app.ui.views.devices_view import DevicesView
from app.ui.views.logs_view import LogsView
from app.ui.views.settings_view import SettingsView
from app.ui.views.wipe_view import WipeView


# View indices
IDX_DEVICES = 0
IDX_ACTION = 1
IDX_BACKUP = 2
IDX_WIPE = 3
IDX_LOGS = 4
IDX_CERTS = 5
IDX_SETTINGS = 6


class MainWindow(QMainWindow):
    """Application root window with sidebar + stacked content."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME}  ·  v{APP_VERSION}")
        self.setMinimumSize(1100, 700)
        self.resize(1280, 820)

        self._devices: List[Device] = []
        self._wipe_locked = False

        self._build_ui()
        self._wire_signals()
        self._start_detector()

    # ═══════════════════════════════════════════════════════════════════
    # UI Construction
    # ═══════════════════════════════════════════════════════════════════

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Sidebar ──────────────────────────────────────────────────────
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        sb = QVBoxLayout(sidebar)
        sb.setContentsMargins(0, 0, 0, 0)
        sb.setSpacing(0)

        # App title
        title = QLabel(f"🛡  {APP_NAME}")
        title.setObjectName("sidebarTitle")
        sb.addWidget(title)

        version = QLabel(f"v{APP_VERSION}")
        version.setObjectName("sidebarVersion")
        sb.addWidget(version)

        sb.addSpacing(12)

        # Navigation
        self._nav_buttons: list[QPushButton] = []
        nav_items = [
            ("💻  Devices", IDX_DEVICES),
            ("📋  Audit Logs", IDX_LOGS),
            ("📜  Certificates", IDX_CERTS),
            ("⚙  Settings", IDX_SETTINGS),
        ]

        for label, idx in nav_items:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _, i=idx: self._navigate(i))
            sb.addWidget(btn)
            self._nav_buttons.append(btn)

        sb.addStretch()

        # Status
        self._status_label = QLabel("🔍  Scanning devices…")
        self._status_label.setObjectName("sidebarStatus")
        self._status_label.setWordWrap(True)
        sb.addWidget(self._status_label)

        root.addWidget(sidebar)

        # ── Content ──────────────────────────────────────────────────────
        content = QWidget()
        content.setObjectName("contentArea")
        c_layout = QVBoxLayout(content)
        c_layout.setContentsMargins(32, 28, 32, 28)

        self._stack = QStackedWidget()

        # 0: Devices
        self._devices_view = DevicesView()
        self._stack.addWidget(self._devices_view)

        # 1: Action Selection
        self._action_view = ActionView()
        self._stack.addWidget(self._action_view)

        # 2: Backup
        self._backup_view = BackupView()
        self._stack.addWidget(self._backup_view)

        # 3: Wipe
        self._wipe_view = WipeView()
        self._stack.addWidget(self._wipe_view)

        # 4: Logs
        self._logs_view = LogsView()
        self._stack.addWidget(self._logs_view)

        # 5: Certificates
        self._certs_view = CertificatesView()
        self._stack.addWidget(self._certs_view)

        # 6: Settings
        self._settings_view = SettingsView()
        self._stack.addWidget(self._settings_view)

        c_layout.addWidget(self._stack)
        root.addWidget(content, 1)

        # Default view
        self._navigate(IDX_DEVICES)

    # ═══════════════════════════════════════════════════════════════════
    # Signal Wiring
    # ═══════════════════════════════════════════════════════════════════

    def _wire_signals(self) -> None:
        # Device → Action
        self._devices_view.device_selected.connect(self._on_device_selected)

        # Action → Backup / Wipe
        self._action_view.go_back.connect(lambda: self._navigate(IDX_DEVICES))
        self._action_view.backup_requested.connect(self._show_backup)
        self._action_view.wipe_requested.connect(self._show_wipe)

        # Backup flow
        self._backup_view.go_back.connect(lambda: self._show_action_for_current())
        self._backup_view.backup_complete.connect(self._on_backup_complete)
        self._backup_view.proceed_to_wipe.connect(self._show_wipe)

        # Wipe flow
        self._wipe_view.go_back.connect(lambda: self._show_action_for_current())
        self._wipe_view.wipe_started.connect(self._lock_ui)
        self._wipe_view.wipe_ended.connect(self._unlock_ui)
        self._wipe_view.wipe_complete.connect(self._on_wipe_complete)

    # ═══════════════════════════════════════════════════════════════════
    # Navigation
    # ═══════════════════════════════════════════════════════════════════

    def _navigate(self, index: int) -> None:
        if self._wipe_locked:
            return

        self._stack.setCurrentIndex(index)

        # Map stack indices to nav button indices
        nav_map = {
            IDX_DEVICES: 0, IDX_ACTION: 0, IDX_BACKUP: 0, IDX_WIPE: 0,
            IDX_LOGS: 1, IDX_CERTS: 2, IDX_SETTINGS: 3,
        }
        active_nav = nav_map.get(index, 0)

        for i, btn in enumerate(self._nav_buttons):
            btn.setChecked(i == active_nav)
            btn.setProperty("active", i == active_nav)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _show_action_for_current(self) -> None:
        """Go back to action view for the current device."""
        if self._action_view._device:
            self._navigate(IDX_ACTION)
        else:
            self._navigate(IDX_DEVICES)

    # ═══════════════════════════════════════════════════════════════════
    # Device Detector & Cloud Sync
    # ═══════════════════════════════════════════════════════════════════

    def _start_detector(self) -> None:
        self._detector = DeviceDetectorThread()
        self._detector.devices_updated.connect(self._on_devices_updated)
        self._detector.start()
        
        # Start background cloud sync
        from app.core.cloud_sync import CloudSyncWorker
        self._sync_worker = CloudSyncWorker(interval_seconds=30)
        self._sync_worker.sync_status.connect(self._settings_view.update_sync_status)
        self._sync_worker.start()

    def _on_devices_updated(self, devices: List[Device]) -> None:
        self._devices = devices
        self._devices_view.update_devices(devices)

        non_sys = [d for d in devices if not d.is_system_disk]
        self._status_label.setText(
            f"📡  {len(devices)} device{'s' if len(devices) != 1 else ''}\n"
            f"     {len(non_sys)} available"
        )

    # ═══════════════════════════════════════════════════════════════════
    # Flow Handlers
    # ═══════════════════════════════════════════════════════════════════

    def _on_device_selected(self, device: Device) -> None:
        self._action_view.set_device(device)
        self._navigate(IDX_ACTION)

    def _show_backup(self, device: Device) -> None:
        self._backup_view.set_device(device)
        self._navigate(IDX_BACKUP)

    def _show_wipe(self, device: Device) -> None:
        self._wipe_view.set_device(device)
        self._navigate(IDX_WIPE)

    def _on_backup_complete(self, serial: str, backup_id: str) -> None:
        for dev in self._devices:
            if dev.serial_number == serial:
                dev.status = DeviceStatus.BACKED_UP
        self._devices_view.update_devices(self._devices)
        self._action_view.set_backup_status(True)

    def _on_wipe_complete(self, serial: str, cert_id: str) -> None:
        for dev in self._devices:
            if dev.serial_number == serial:
                dev.status = DeviceStatus.WIPED
        self._devices_view.update_devices(self._devices)

    # ═══════════════════════════════════════════════════════════════════
    # UI Lock
    # ═══════════════════════════════════════════════════════════════════

    def _lock_ui(self) -> None:
        self._wipe_locked = True
        for btn in self._nav_buttons:
            btn.setEnabled(False)

    def _unlock_ui(self) -> None:
        self._wipe_locked = False
        for btn in self._nav_buttons:
            btn.setEnabled(True)

    # ═══════════════════════════════════════════════════════════════════
    # Cleanup
    # ═══════════════════════════════════════════════════════════════════

    def closeEvent(self, event) -> None:
        if hasattr(self, "_detector"):
            self._detector.stop()
        if hasattr(self, "_sync_worker"):
            self._sync_worker.stop()
            self._sync_worker.wait(2000)
        super().closeEvent(event)
