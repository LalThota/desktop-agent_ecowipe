"""
Backup view v2 — Guided encrypted backup flow.

Password entry → Strength meter → Confirm → Progress → Success → Offer Wipe.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtGui import QColor

from pydantic import SecretStr

from app.config.settings import settings
from app.core.backup_manager import BackupWorker
from app.models.device import Device
from app.core.mtp_handler import find_mtp_device


class MtpBrowserDialog(QWidget):
    """Custom dialog to browse MTP device folders using win32com."""
    
    def __init__(self, device_name: str, parent=None):
        from PySide6.QtWidgets import QDialog, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QDialogButtonBox
        super().__init__(parent, Qt.WindowType.Dialog)
        self._device_name = device_name
        self.selected_path = ""
        self.setWindowTitle(f"Select Folder on {device_name}")
        self.resize(500, 400)
        
        layout = QVBoxLayout(self)
        
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemExpanded.connect(self._on_item_expanded)
        layout.addWidget(self.tree)
        
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        self._load_root()
        
    def _load_root(self):
        from PySide6.QtWidgets import QTreeWidgetItem
        device_item = find_mtp_device(self._device_name)
        if not device_item:
            root = QTreeWidgetItem(["Device not found or not connected"])
            self.tree.addTopLevelItem(root)
            return
            
        try:
            folder = device_item.GetFolder
            if folder:
                for child in folder.Items():
                    if child.IsFolder:
                        item = QTreeWidgetItem([child.Name])
                        item.setData(0, Qt.ItemDataRole.UserRole, child.Name) # Relative path
                        # Add a dummy child to make it expandable
                        item.addChild(QTreeWidgetItem(["Loading..."]))
                        self.tree.addTopLevelItem(item)
        except Exception as e:
            root = QTreeWidgetItem([f"Error: {e}"])
            self.tree.addTopLevelItem(root)
            
    def _on_item_expanded(self, item):
        from PySide6.QtWidgets import QTreeWidgetItem
        # Remove dummy
        if item.childCount() == 1 and item.child(0).text(0) == "Loading...":
            item.removeChild(item.child(0))
            
            # Load actual children
            path_segments = item.data(0, Qt.ItemDataRole.UserRole).split("/")
            from app.core.mtp_handler import get_mtp_folder_from_path, find_mtp_device
            
            dev = find_mtp_device(self._device_name)
            if not dev: return
            
            folder = get_mtp_folder_from_path(dev, path_segments)
            if folder:
                for child in folder.Items():
                    if child.IsFolder:
                        child_item = QTreeWidgetItem([child.Name])
                        new_path = f"{item.data(0, Qt.ItemDataRole.UserRole)}/{child.Name}"
                        child_item.setData(0, Qt.ItemDataRole.UserRole, new_path)
                        child_item.addChild(QTreeWidgetItem(["Loading..."]))
                        item.addChild(child_item)
                        
    def accept(self):
        selected = self.tree.selectedItems()
        if selected and self.tree.topLevelItemCount() > 0 and self.tree.topLevelItem(0).text(0) != "Device not found or not connected":
            self.selected_path = f"MTP://{selected[0].data(0, Qt.ItemDataRole.UserRole)}"
        self.close()
        
    def reject(self):
        self.selected_path = ""
        self.close()
        
    def exec(self) -> int:
        from PySide6.QtWidgets import QDialog
        # Simple workaround since we inherited from QWidget with Qt.Dialog flag
        # We need an event loop, but simplify by using standard QDialog paradigm if we used QDialog base.
        # Actually, let's just make it a real QDialog inline to be safe.
        pass

# We redefine as a real QDialog below inside the button handler if needed to avoid base class issues.



def _strength_color(score: int) -> str:
    return {0: "#E5334A", 1: "#E5334A", 2: "#F5A623", 3: "#3B7BF5", 4: "#27C77A"}.get(score, "#22223A")


def _strength_label(score: int) -> str:
    return {0: "Very Weak", 1: "Weak", 2: "Fair", 3: "Strong", 4: "Very Strong"}.get(score, "")


class BackupView(QWidget):
    """Full guided backup flow."""

    backup_complete = Signal(str, str)
    backup_cancelled = Signal()
    go_back = Signal()
    proceed_to_wipe = Signal(object)  # Device

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._device: Device | None = None
        self._worker: BackupWorker | None = None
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
        title = QLabel("☁  Encrypted Backup")
        title.setObjectName("pageTitle")
        title.setStyleSheet("font-size: 22px;")
        layout.addWidget(title)
        layout.addSpacing(4)

        # ── Device info ──────────────────────────────────────────────────
        self._dev_info = QLabel("")
        self._dev_info.setStyleSheet("font-size: 12px; color: #555570;")
        layout.addWidget(self._dev_info)
        layout.addSpacing(20)

        # ── Form Container ───────────────────────────────────────────────
        self._form = QFrame()
        self._form.setObjectName("cardPanel")
        self._form.setMaximumWidth(520)

        f_layout = QVBoxLayout(self._form)
        f_layout.setSpacing(16)
        f_layout.setContentsMargins(28, 24, 28, 24)

        # Zero-knowledge badge
        zk = QLabel("🔒  Zero-knowledge — your password is never stored or transmitted")
        zk.setObjectName("infoBanner")
        zk.setWordWrap(True)
        f_layout.addWidget(zk)

        # Source Directory (Optional)
        src_label = QLabel("Select Data to Backup")
        src_label.setStyleSheet("font-weight: 700; font-size: 13px; color: #C0C0D8;")
        f_layout.addWidget(src_label)

        src_row = QHBoxLayout()
        self._src_input = QLineEdit()
        self._src_input.setPlaceholderText("Full Device selected by default...")
        self._src_input.setReadOnly(True)
        src_row.addWidget(self._src_input)

        browse_btn = QPushButton("Browse")
        browse_btn.setObjectName("actionButton")
        browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_btn.clicked.connect(self._on_browse_source)
        src_row.addWidget(browse_btn)
        f_layout.addLayout(src_row)

        f_layout.addSpacing(8)

        # Password
        pwd_label = QLabel("Encryption Password")
        pwd_label.setStyleSheet("font-weight: 700; font-size: 13px; color: #C0C0D8;")
        f_layout.addWidget(pwd_label)

        self._pwd_input = QLineEdit()
        self._pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._pwd_input.setPlaceholderText("Enter a strong password…")
        self._pwd_input.textChanged.connect(self._on_password_changed)
        f_layout.addWidget(self._pwd_input)

        # Strength meter
        strength_row = QHBoxLayout()
        self._strength_bar = QProgressBar()
        self._strength_bar.setRange(0, 4)
        self._strength_bar.setValue(0)
        self._strength_bar.setFixedHeight(4)
        self._strength_bar.setTextVisible(False)
        self._strength_bar.setStyleSheet(
            "QProgressBar { background: #14141E; border: none; border-radius: 2px; }"
            "QProgressBar::chunk { background: #22223A; border-radius: 2px; }"
        )
        strength_row.addWidget(self._strength_bar, 1)
        self._strength_label = QLabel("")
        self._strength_label.setStyleSheet("font-size: 11px; font-weight: 600; min-width: 70px;")
        strength_row.addWidget(self._strength_label)
        f_layout.addLayout(strength_row)

        # Confirm password
        confirm_label = QLabel("Confirm Password")
        confirm_label.setStyleSheet("font-weight: 700; font-size: 13px; color: #C0C0D8;")
        f_layout.addWidget(confirm_label)

        self._pwd_confirm = QLineEdit()
        self._pwd_confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self._pwd_confirm.setPlaceholderText("Confirm password…")
        self._pwd_confirm.textChanged.connect(self._on_password_changed)
        f_layout.addWidget(self._pwd_confirm)

        self._match_label = QLabel("")
        self._match_label.setStyleSheet("font-size: 11px; color: #E5334A;")
        f_layout.addWidget(self._match_label)

        # Start button
        self._start_btn = QPushButton("☁  Start Encrypted Backup")
        self._start_btn.setObjectName("primaryBtn")
        self._start_btn.setEnabled(False)
        self._start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._start_btn.clicked.connect(self._start_backup)
        f_layout.addWidget(self._start_btn)

        layout.addWidget(self._form)
        layout.addSpacing(16)

        # ── Progress Section ─────────────────────────────────────────────
        self._progress_section = QFrame()
        self._progress_section.setObjectName("cardPanel")
        self._progress_section.setMaximumWidth(520)
        self._progress_section.setVisible(False)

        p_layout = QVBoxLayout(self._progress_section)
        p_layout.setSpacing(12)
        p_layout.setContentsMargins(28, 24, 28, 24)

        self._progress_status = QLabel("Initializing…")
        self._progress_status.setStyleSheet("font-size: 14px; font-weight: 600; color: #C0C0D8;")
        p_layout.addWidget(self._progress_status)

        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setFormat("%p%")
        p_layout.addWidget(self._progress_bar)

        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setObjectName("backButton")
        self._cancel_btn.clicked.connect(self._cancel_backup)
        p_layout.addWidget(self._cancel_btn)

        layout.addWidget(self._progress_section)

        # ── Success Section ──────────────────────────────────────────────
        self._success_section = QFrame()
        self._success_section.setObjectName("cardPanel")
        self._success_section.setMaximumWidth(520)
        self._success_section.setVisible(False)

        s_layout = QVBoxLayout(self._success_section)
        s_layout.setSpacing(16)
        s_layout.setContentsMargins(28, 24, 28, 24)

        success_icon = QLabel("✅")
        success_icon.setStyleSheet("font-size: 36px;")
        success_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s_layout.addWidget(success_icon)

        success_title = QLabel("Backup Completed Successfully")
        success_title.setStyleSheet("font-size: 18px; font-weight: 700; color: #27C77A;")
        success_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s_layout.addWidget(success_title)

        self._success_id = QLabel("")
        self._success_id.setStyleSheet(
            "font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #555570;"
        )
        self._success_id.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s_layout.addWidget(self._success_id)

        # Offer to wipe
        offer_label = QLabel("Would you like to securely wipe this device now?")
        offer_label.setStyleSheet("font-size: 14px; color: #C0C0D8; font-weight: 600;")
        offer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s_layout.addWidget(offer_label)

        offer_row = QHBoxLayout()
        offer_row.setSpacing(12)

        self._proceed_wipe_btn = QPushButton("🗑  Proceed to Wipe")
        self._proceed_wipe_btn.setObjectName("dangerBtn")
        self._proceed_wipe_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._proceed_wipe_btn.clicked.connect(self._on_proceed_wipe)
        offer_row.addWidget(self._proceed_wipe_btn)

        done_btn = QPushButton("Done")
        done_btn.setObjectName("backButton")
        done_btn.clicked.connect(self.go_back.emit)
        offer_row.addWidget(done_btn)

        s_layout.addLayout(offer_row)

        layout.addWidget(self._success_section)

        # ── Error Section ────────────────────────────────────────────────
        self._error_section = QLabel("")
        self._error_section.setObjectName("errorBanner")
        self._error_section.setWordWrap(True)
        self._error_section.setMaximumWidth(520)
        self._error_section.setVisible(False)
        layout.addWidget(self._error_section)

        layout.addStretch()

    # ── Public API ───────────────────────────────────────────────────────

    def set_device(self, device: Device) -> None:
        self._device = device
        self._dev_info.setText(
            f"Device: {device.name}  ·  {device.serial_number}  ·  {device.capacity_gb} GB"
        )
        self._reset_form()

    # ── Password validation ──────────────────────────────────────────────

    def _on_password_changed(self) -> None:
        pwd = self._pwd_input.text()
        confirm = self._pwd_confirm.text()

        score = 0
        if pwd:
            try:
                from zxcvbn import zxcvbn
                score = zxcvbn(pwd)["score"]
            except ImportError:
                score = min(len(pwd) // 4, 4)

        color = _strength_color(score)
        self._strength_bar.setValue(score)
        self._strength_bar.setStyleSheet(
            f"QProgressBar {{ background: #14141E; border: none; border-radius: 2px; }}"
            f"QProgressBar::chunk {{ background: {color}; border-radius: 2px; }}"
        )
        self._strength_label.setText(_strength_label(score))
        self._strength_label.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: 600; min-width: 70px;")

        if confirm and pwd != confirm:
            self._match_label.setText("Passwords do not match")
        else:
            self._match_label.setText("")

        can_start = bool(pwd and pwd == confirm and score >= 3)
        self._start_btn.setEnabled(can_start)

    # ── Backup execution ─────────────────────────────────────────────────

    def _start_backup(self) -> None:
        if not self._device:
            return

        pwd = SecretStr(self._pwd_input.text())
        self._pwd_input.clear()
        self._pwd_confirm.clear()

        self._form.setVisible(False)
        self._progress_section.setVisible(True)
        self._success_section.setVisible(False)
        self._error_section.setVisible(False)
        self._back_btn.setEnabled(False)

        src_path = self._src_input.text() or self._device.mount_path
        self._worker = BackupWorker(
            device_serial=self._device.serial_number,
            device_name=self._device.name,
            mount_path=src_path,
            password=pwd,
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.status_message.connect(self._on_status)
        self._worker.backup_complete.connect(self._on_complete)
        self._worker.backup_failed.connect(self._on_failed)
        self._worker.start()

    def _cancel_backup(self) -> None:
        if self._worker:
            self._worker.cancel()
        self._progress_status.setText("Cancelling…")
        self.backup_cancelled.emit()

    def _on_progress(self, pct: int) -> None:
        self._progress_bar.setValue(pct)

    def _on_status(self, msg: str) -> None:
        self._progress_status.setText(msg)

    def _on_complete(self, serial: str, backup_id: str) -> None:
        self._progress_section.setVisible(False)
        self._success_section.setVisible(True)
        self._success_id.setText(f"Backup ID: {backup_id}")
        self._back_btn.setEnabled(True)
        self.backup_complete.emit(serial, backup_id)

    def _on_failed(self, error: str) -> None:
        self._progress_section.setVisible(False)
        self._form.setVisible(True)
        self._error_section.setText(f"✗  Backup failed: {error}")
        self._error_section.setVisible(True)
        self._back_btn.setEnabled(True)

    def _on_proceed_wipe(self) -> None:
        if self._device:
            self.proceed_to_wipe.emit(self._device)

    def _reset_form(self) -> None:
        self._pwd_input.clear()
        self._pwd_confirm.clear()
        self._src_input.clear()
        self._strength_label.setText("")
        self._strength_bar.setValue(0)
        self._match_label.setText("")
        self._start_btn.setEnabled(False)
        self._form.setVisible(True)
        self._progress_section.setVisible(False)
        self._progress_bar.setValue(0)
        self._success_section.setVisible(False)
        self._error_section.setVisible(False)
        self._back_btn.setEnabled(True)

    def _on_browse_source(self) -> None:
        """Allow user to select a specific directory to backup instead of the whole mount."""
        if not self._device:
            return
            
        import os
        from PySide6.QtWidgets import QFileDialog, QDialog
        
        # If it's an MTP device, show our custom browser
        if self._device.mount_path.startswith("MTP://"):
            dialog = QDialog(self)
            dialog.setWindowTitle(f"Select Folder on {self._device.name}")
            dialog.resize(400, 300)
            
            from PySide6.QtWidgets import QVBoxLayout, QTreeWidget, QTreeWidgetItem, QDialogButtonBox
            layout = QVBoxLayout(dialog)
            
            tree = QTreeWidget()
            tree.setHeaderHidden(True)
            layout.addWidget(tree)
            
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            layout.addWidget(buttons)
            
            selected_path = [""]
            
            def load_root():
                from app.core.mtp_handler import find_mtp_device
                dev = find_mtp_device(self._device.name)
                if not dev:
                    tree.addTopLevelItem(QTreeWidgetItem(["Device not connected"]))
                    return
                try:
                    folder = dev.GetFolder
                    if folder:
                        for child in folder.Items():
                            if child.IsFolder:
                                item = QTreeWidgetItem([child.Name])
                                item.setData(0, Qt.ItemDataRole.UserRole, child.Name)
                                item.addChild(QTreeWidgetItem(["Loading..."]))
                                tree.addTopLevelItem(item)
                except Exception as e:
                    tree.addTopLevelItem(QTreeWidgetItem([f"Error: {e}"]))
                    
            def on_expanded(item):
                if item.childCount() == 1 and item.child(0).text(0) == "Loading...":
                    item.removeChild(item.child(0))
                    path_segments = item.data(0, Qt.ItemDataRole.UserRole).split("/")
                    from app.core.mtp_handler import find_mtp_device, get_mtp_folder_from_path
                    dev = find_mtp_device(self._device.name)
                    if not dev: return
                    folder = get_mtp_folder_from_path(dev, path_segments)
                    if folder:
                        for child in folder.Items():
                            if child.IsFolder:
                                c_item = QTreeWidgetItem([child.Name])
                                c_item.setData(0, Qt.ItemDataRole.UserRole, f"{item.data(0, Qt.ItemDataRole.UserRole)}/{child.Name}")
                                c_item.addChild(QTreeWidgetItem(["Loading..."]))
                                item.addChild(c_item)
                                
            tree.itemExpanded.connect(on_expanded)
            load_root()
            
            if dialog.exec():
                sel = tree.selectedItems()
                if sel and sel[0].text(0) != "Device not connected":
                    self._src_input.setText(f"MTP://{sel[0].data(0, Qt.ItemDataRole.UserRole)}")
            return
        
        start_dir = self._device.mount_path if os.path.exists(self._device.mount_path) else ""
        d = QFileDialog.getExistingDirectory(self, "Select Directory to Backup", start_dir)
        if d:
            self._src_input.setText(os.path.normpath(d))

