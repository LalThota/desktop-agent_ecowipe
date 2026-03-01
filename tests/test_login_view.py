"""
Tests for the Login View authentication barrier.
"""

from __future__ import annotations

import sys
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

# Add project root to path
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.ui.views.login_view import LoginWindow


@pytest.fixture
def qtbot_app(qtbot: QtBot):
    """Fixture to provide a LoginWindow instance with qtbot."""
    window = LoginWindow()
    qtbot.addWidget(window)
    window.show()
    return window, qtbot


class TestLoginWindow:
    """Tests for the standalone Login Window."""

    def test_initial_state(self, qtbot_app):
        """Test the initial UI state of the login window."""
        window, qtbot = qtbot_app
        
        assert window.windowTitle().startswith("Login")
        assert window._email_input.text() == ""
        assert window._pwd_input.text() == ""
        assert window._error_label.isVisible() is False

    def test_successful_login(self, qtbot_app):
        """Test logging in with correct demo credentials emits the success signal."""
        window, qtbot = qtbot_app

        # Mock the signal
        mock_signal = MagicMock()
        window.login_successful.connect(mock_signal)

        # Enter correct credentials
        window._email_input.setText("admin@ecowipe.com")
        window._pwd_input.setText("admin123")
        
        # Click login
        qtbot.mouseClick(window._login_btn, Qt.MouseButton.LeftButton)

        # Signal should be emitted
        mock_signal.assert_called_once()
        assert window._error_label.isVisible() is False

    def test_failed_login_wrong_password(self, qtbot_app):
        """Test logging in with an incorrect password shows an error and does not emit."""
        window, qtbot = qtbot_app

        mock_signal = MagicMock()
        window.login_successful.connect(mock_signal)

        window._email_input.setText("admin@ecowipe.com")
        window._pwd_input.setText("wrongpassword")
        
        qtbot.mouseClick(window._login_btn, Qt.MouseButton.LeftButton)

        # Signal should NOT be emitted
        mock_signal.assert_not_called()
        
        # Error should be visible and password cleared
        assert window._error_label.isVisible() is True
        assert window._error_label.text() == "Invalid credentials or unauthorized device."
        assert window._pwd_input.text() == ""

    def test_failed_login_wrong_email(self, qtbot_app):
        """Test logging in with an incorrect email shows an error."""
        window, qtbot = qtbot_app

        mock_signal = MagicMock()
        window.login_successful.connect(mock_signal)

        window._email_input.setText("user@example.com")
        window._pwd_input.setText("admin123")
        
        qtbot.mouseClick(window._login_btn, Qt.MouseButton.LeftButton)

        mock_signal.assert_not_called()
        assert window._error_label.isVisible() is True

    def test_error_clears_on_typing(self, qtbot_app):
        """Test the error message disappears as soon as the user starts typing again."""
        window, qtbot = qtbot_app

        # Force an error
        window._email_input.setText("admin@ecowipe.com")
        window._pwd_input.setText("bad")
        qtbot.mouseClick(window._login_btn, Qt.MouseButton.LeftButton)
        assert window._error_label.isVisible() is True

        # Type in the password box again
        qtbot.keyClicks(window._pwd_input, "a")
        
        # Error should vanish
        assert window._error_label.isVisible() is False
