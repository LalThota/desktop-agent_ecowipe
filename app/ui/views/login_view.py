"""
Login View — Application ingress barrier with hardcoded demo credentials.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config.constants import APP_NAME, APP_VERSION


class LoginWindow(QWidget):
    """Standalone Login Window that intercepts application launch."""

    # Signal emitted on successful authentication
    login_successful = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"Login  ·  {APP_NAME} v{APP_VERSION}")
        self.resize(520, 600)
        self.setMinimumSize(480, 560)
        self.setObjectName("loginWindow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("LoginWindow { background-color: #050814; }")

        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 60, 40, 60)
        layout.setSpacing(24)
        
        # Spacer
        layout.addStretch()

        # Logo / Title
        title_box = QVBoxLayout()
        title_box.setSpacing(8)
        
        icon = QLabel("🛡")
        icon.setStyleSheet("font-size: 48px;")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_box.addWidget(icon)

        title = QLabel(APP_NAME)
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #FFFFFF;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_box.addWidget(title)
        
        subtitle = QLabel("Enterprise Device Manager")
        subtitle.setStyleSheet("font-size: 14px; color: #8F8F9D;")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_box.addWidget(subtitle)

        layout.addLayout(title_box)
        layout.addSpacing(16)

        # Login Form Card
        self._form = QFrame()
        self._form.setObjectName("cardPanel")
        f_layout = QVBoxLayout(self._form)
        f_layout.setContentsMargins(28, 28, 28, 28)
        f_layout.setSpacing(16)

        # Email
        email_label = QLabel("Administrator Email")
        email_label.setStyleSheet("font-weight: 700; font-size: 12px; color: #C0C0D8;")
        f_layout.addWidget(email_label)

        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("name@enterprise.com")
        self._email_input.setMinimumHeight(44)
        self._email_input.textChanged.connect(self._clear_error)
        f_layout.addWidget(self._email_input)

        # Password
        pwd_label = QLabel("Master Password")
        pwd_label.setStyleSheet("font-weight: 700; font-size: 12px; color: #C0C0D8;")
        f_layout.addWidget(pwd_label)

        self._pwd_input = QLineEdit()
        self._pwd_input.setPlaceholderText("••••••••")
        self._pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._pwd_input.setMinimumHeight(44)
        self._pwd_input.textChanged.connect(self._clear_error)
        self._pwd_input.returnPressed.connect(self._on_login)
        f_layout.addWidget(self._pwd_input)

        # Error text
        self._error_label = QLabel("")
        self._error_label.setStyleSheet("color: #E5334A; font-size: 13px; font-weight: 600;")
        self._error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._error_label.setVisible(False)
        f_layout.addWidget(self._error_label)

        # Login Button
        f_layout.addSpacing(8)
        self._login_btn = QPushButton("Authenticate Session")
        self._login_btn.setObjectName("primaryBtn")
        self._login_btn.setMinimumHeight(44)
        self._login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._login_btn.clicked.connect(self._on_login)
        f_layout.addWidget(self._login_btn)

        layout.addWidget(self._form)
        
        # Spacer
        layout.addStretch()

    def _clear_error(self) -> None:
        self._error_label.setVisible(False)

    def _on_login(self) -> None:
        email = self._email_input.text().strip()
        pwd = self._pwd_input.text()

        if email == "admin@ecowipe.com" and pwd == "admin123":
            self.login_successful.emit()
        else:
            self._error_label.setText("Invalid credentials or unauthorized device.")
            self._error_label.setVisible(True)
            self._pwd_input.blockSignals(True)
            self._pwd_input.clear()
            self._pwd_input.blockSignals(False)
            self._pwd_input.setFocus()
