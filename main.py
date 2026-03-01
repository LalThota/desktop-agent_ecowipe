"""
Secure Device Manager — Application Entry Point

Initializes the Qt application, loads the dark theme stylesheet,
creates the main window, and starts the device detector thread.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from app.config.constants import APP_NAME, APP_ORG
from app.config.settings import settings


def load_stylesheet() -> str:
    """Load the global QSS stylesheet."""
    qss_path = Path(__file__).parent / "app" / "ui" / "styles" / "stylesheet.qss"
    if qss_path.exists():
        return qss_path.read_text(encoding="utf-8")
    return ""


def main() -> int:
    """Application entry point."""
    # Ensure app data directories exist
    settings.ensure_directories()

    # Create the Qt application
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_ORG)

    # Set default font
    font = QFont("Inter", 10)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)

    # Load dark theme
    stylesheet = load_stylesheet()
    if stylesheet:
        app.setStyleSheet(stylesheet)

    # Import and create main window (import after app creation for Qt init)
    from app.ui.main_window import MainWindow
    from app.ui.views.login_view import LoginWindow

    login_window = LoginWindow()
    main_window = None

    def on_login_success() -> None:
        nonlocal main_window
        main_window = MainWindow()
        main_window.show()
        login_window.close()

    login_window.login_successful.connect(on_login_success)
    login_window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
