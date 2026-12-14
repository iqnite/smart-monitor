import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, cast
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from google.auth.exceptions import RefreshError, TransportError
from PySide6.QtWidgets import QApplication

from smartmonitor.config import GoogleConfig
from smartmonitor.widgets import agenda

if TYPE_CHECKING:
    from smartmonitor.main import SmartMonitorWindow


class GoogleCalendarCredentialsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.token_file = Path(self.temp_dir.name) / "token.json"
        self.token_file.write_text("existing token", encoding="utf-8")
        self.config = GoogleConfig(
            credentials_path="credentials.json",
            token_path=str(self.token_file),
            max_items=8,
            refresh_interval=300,
        )
        self.widget = agenda.GoogleCalendarWidget(
            None, cast("SmartMonitorWindow", SimpleNamespace()), self.config
        )

    def tearDown(self):
        self.widget.close()
        self.temp_dir.cleanup()

    @patch.object(agenda.Credentials, "from_authorized_user_file")
    @patch.object(agenda.InstalledAppFlow, "from_client_secrets_file")
    def test_transport_error_preserves_token_and_skips_reauthentication(
        self, create_flow, load_credentials
    ):
        credentials = Mock(valid=False, expired=True, refresh_token="refresh-token")
        credentials.refresh.side_effect = TransportError("network unavailable")
        load_credentials.return_value = credentials

        with self.assertRaises(TransportError):
            self.widget._get_credentials()

        self.assertTrue(self.token_file.exists())
        create_flow.assert_not_called()

    @patch.object(agenda.Credentials, "from_authorized_user_file")
    @patch.object(agenda.InstalledAppFlow, "from_client_secrets_file")
    def test_invalid_grant_removes_token_and_reauthenticates(
        self, create_flow, load_credentials
    ):
        credentials = Mock(valid=False, expired=True, refresh_token="refresh-token")
        credentials.refresh.side_effect = RefreshError(
            "invalid_grant: Token has been expired or revoked",
            {"error": "invalid_grant"},
            retryable=False,
        )
        load_credentials.return_value = credentials
        refreshed_credentials = Mock(valid=True, to_json=Mock(return_value="new token"))
        flow = Mock()
        flow.run_local_server.return_value = refreshed_credentials
        create_flow.return_value = flow

        result = self.widget._get_credentials()

        self.assertIs(result, refreshed_credentials)
        self.assertEqual(self.token_file.read_text(encoding="utf-8"), "new token")
        flow.run_local_server.assert_called_once()


if __name__ == "__main__":
    unittest.main()
