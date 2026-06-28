import unittest
from unittest.mock import patch, MagicMock
from sxentrie.cli.commands.watchdog import run_watchdog

class TestWatchdog(unittest.TestCase):

    @patch('sxentrie.cli.commands.watchdog.load_profile')
    @patch('sxentrie.cli.commands.watchdog.print_error')
    def test_watchdog_no_profile(self, mock_error, mock_load):
        mock_load.return_value = None
        mock_adb = MagicMock()
        with self.assertRaises(SystemExit):
            run_watchdog(mock_adb)
        mock_error.assert_called_once()

    @patch('sxentrie.cli.commands.watchdog.load_profile')
    @patch('sxentrie.cli.commands.watchdog.run_ui_mgr')
    @patch('sxentrie.cli.commands.watchdog.Live')
    @patch('sxentrie.cli.commands.watchdog.time.sleep')
    def test_watchdog_loop_healthy(self, mock_sleep, mock_live, mock_ui, mock_load):
        mock_load.return_value = ('192.168.1.50', 5555)
        mock_adb = MagicMock()
        mock_adb.is_connected.return_value = True
        mock_sleep.side_effect = KeyboardInterrupt()
        run_watchdog(mock_adb)
        mock_adb.is_connected.assert_called()
        mock_ui.assert_called_with('show', mock_adb)

    @patch('sxentrie.cli.commands.watchdog.load_profile')
    @patch('sxentrie.cli.commands.watchdog.run_ui_mgr')
    @patch('sxentrie.cli.commands.watchdog.run_connect')
    @patch('sxentrie.cli.commands.watchdog.Live')
    @patch('sxentrie.cli.commands.watchdog.time.sleep')
    def test_watchdog_reconnects(self, mock_sleep, mock_live, mock_connect, mock_ui, mock_load):
        mock_load.return_value = ('192.168.1.50', 5555)
        mock_adb = MagicMock()
        mock_adb.is_connected.side_effect = [False, False]
        mock_connect.return_value = True
        mock_sleep.side_effect = KeyboardInterrupt()
        run_watchdog(mock_adb)
        mock_connect.assert_called_once_with(mock_adb, None)
        mock_ui.assert_any_call('show', mock_adb)
if __name__ == '__main__':
    unittest.main()