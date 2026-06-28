import unittest
from unittest.mock import patch, MagicMock
from sxentrie.cli.commands.interactive import run_interactive_start

class TestInteractiveStart(unittest.TestCase):

    @patch('sxentrie.cli.commands.interactive.display_welcome_message')
    @patch('sxentrie.cli.commands.interactive.print_success')
    def test_already_connected(self, mock_success, mock_welcome):
        mock_adb = MagicMock()
        mock_adb.is_connected.return_value = True
        run_interactive_start(mock_adb)
        mock_success.assert_called_once_with("Device connected. Run 'sxentrie shell' to start.")
        mock_adb.is_connected.assert_called_once()

    @patch('sxentrie.cli.commands.interactive.display_welcome_message')
    @patch('sxentrie.cli.commands.interactive.scan_local_ports')
    @patch('sxentrie.cli.commands.interactive.save_profile')
    @patch('sxentrie.cli.commands.interactive.print_success')
    def test_local_port_found_and_connects(self, mock_success, mock_save, mock_scan, mock_welcome):
        mock_adb = MagicMock()
        mock_adb.is_connected.return_value = False
        mock_scan.return_value = 37015
        mock_adb.connect.return_value = (True, '')
        run_interactive_start(mock_adb)
        mock_scan.assert_called_once_with('127.0.0.1')
        mock_adb.connect.assert_called_once_with('127.0.0.1', 37015)
        mock_save.assert_called_once_with('127.0.0.1', 37015)
        mock_success.assert_called_once_with('Connection successful.')

    @patch('sxentrie.cli.commands.interactive.display_welcome_message')
    @patch('sxentrie.cli.commands.interactive.scan_local_ports')
    @patch('sxentrie.cli.commands.interactive.load_profile')
    @patch('sxentrie.cli.commands.interactive.run_connect')
    def test_saved_profile_reconnect_success(self, mock_connect, mock_load, mock_scan, mock_welcome):
        mock_adb = MagicMock()
        mock_adb.is_connected.return_value = False
        mock_scan.return_value = None
        mock_load.return_value = ('192.168.1.50', 5555)
        mock_connect.return_value = True
        run_interactive_start(mock_adb)
        mock_connect.assert_called_once_with(mock_adb, None)

    @patch('sxentrie.cli.commands.interactive.display_welcome_message')
    @patch('sxentrie.cli.commands.interactive.scan_local_ports')
    @patch('sxentrie.cli.commands.interactive.load_profile')
    @patch('sxentrie.cli.commands.interactive.run_connect')
    @patch('sxentrie.cli.commands.interactive.run_bootstrap')
    def test_saved_profile_reconnect_fail_starts_bootstrap(self, mock_bootstrap, mock_connect, mock_load, mock_scan, mock_welcome):
        mock_adb = MagicMock()
        mock_adb.is_connected.return_value = False
        mock_scan.return_value = None
        mock_load.return_value = ('192.168.1.50', 5555)
        mock_connect.return_value = False
        run_interactive_start(mock_adb)
        mock_connect.assert_called_once_with(mock_adb, None)
        mock_bootstrap.assert_called_once_with(mock_adb, 60, 'Sxentrie', False, show_banner=False)

    @patch('sxentrie.cli.commands.interactive.display_welcome_message')
    @patch('sxentrie.cli.commands.interactive.scan_local_ports')
    @patch('sxentrie.cli.commands.interactive.load_profile')
    @patch('sxentrie.cli.commands.interactive.run_bootstrap')
    def test_no_profile_starts_bootstrap(self, mock_bootstrap, mock_load, mock_scan, mock_welcome):
        mock_adb = MagicMock()
        mock_adb.is_connected.return_value = False
        mock_scan.return_value = None
        mock_load.return_value = None
        run_interactive_start(mock_adb)
        mock_bootstrap.assert_called_once_with(mock_adb, 60, 'Sxentrie', False, show_banner=False)
if __name__ == '__main__':
    unittest.main()