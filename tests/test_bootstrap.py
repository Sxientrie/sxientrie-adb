import unittest
from unittest.mock import patch, MagicMock
from sxentrie.cli.commands.bootstrap import run_bootstrap

class TestBootstrapFlow(unittest.TestCase):

    def setUp(self):
        self.which_patcher = patch('sxentrie.cli.commands.bootstrap.shutil.which')
        self.mock_which = self.which_patcher.start()
        self.mock_which.side_effect = lambda cmd: f'/fake/bin/{cmd}'
        self.display_patcher = patch('sxentrie.cli.commands.bootstrap.display_welcome_message')
        self.display_patcher.start()
        self.step_patcher = patch('sxentrie.cli.commands.bootstrap.display_process_step')
        self.step_patcher.start()
        self.status_patcher = patch('sxentrie.cli.commands.bootstrap.print_status')
        self.status_patcher.start()
        self.detail_patcher = patch('sxentrie.cli.commands.bootstrap.print_detail')
        self.detail_patcher.start()
        self.instruction_patcher = patch('sxentrie.cli.commands.bootstrap.print_instruction')
        self.instruction_patcher.start()

    def tearDown(self):
        self.which_patcher.stop()
        self.display_patcher.stop()
        self.step_patcher.stop()
        self.status_patcher.stop()
        self.detail_patcher.stop()
        self.instruction_patcher.stop()

    @patch('sxentrie.cli.commands.bootstrap.print_error')
    def test_bootstrap_missing_dependencies(self, mock_error):
        self.mock_which.side_effect = None
        self.mock_which.return_value = None
        mock_adb = MagicMock()
        run_bootstrap(mock_adb, 60)
        mock_error.assert_called_once_with('Error: Termux:API dependencies are not installed.')

    @patch('sxentrie.cli.commands.bootstrap.check_wifi_conn')
    @patch('sxentrie.cli.commands.bootstrap.print_error')
    def test_bootstrap_no_wifi(self, mock_error, mock_wifi):
        mock_wifi.return_value = (False, None, None)
        mock_adb = MagicMock()
        run_bootstrap(mock_adb, 60)
        mock_error.assert_called_once_with('Not connected to Wi-Fi. Wireless ADB requires a Wi-Fi connection.')

    @patch('sxentrie.cli.commands.bootstrap.check_wifi_conn')
    @patch('sxentrie.cli.commands.bootstrap.print_error')
    def test_bootstrap_proot_missing(self, mock_error, mock_wifi):
        mock_wifi.return_value = (True, 'MyWifi', '192.168.1.5')
        mock_adb = MagicMock()
        mock_adb.is_proot_installed.return_value = False
        run_bootstrap(mock_adb, 60)
        mock_error.assert_called_once_with("Error: 'proot' is required for pairing but not found. Please install it.")

    @patch('sxentrie.cli.commands.bootstrap.check_wifi_conn')
    @patch('sxentrie.cli.commands.bootstrap.print_success')
    def test_bootstrap_already_connected(self, mock_success, mock_wifi):
        mock_wifi.return_value = (True, 'MyWifi', '192.168.1.5')
        mock_adb = MagicMock()
        mock_adb.is_proot_installed.return_value = True
        mock_adb.is_connected.return_value = True
        run_bootstrap(mock_adb, 60)
        mock_success.assert_called_once_with('Device is already connected.')

    @patch('sxentrie.cli.commands.bootstrap.check_wifi_conn')
    @patch('sxentrie.cli.commands.bootstrap.keep_device_awake')
    @patch('sxentrie.cli.commands.bootstrap.open_wireless_dbg_settings')
    @patch('sxentrie.cli.commands.bootstrap._discover_dev_with_ui')
    @patch('sxentrie.cli.commands.bootstrap.allow_device_to_sleep')
    @patch('sxentrie.cli.commands.bootstrap.print_error')
    def test_bootstrap_discovery_fails(self, mock_error, mock_sleep, mock_discover, mock_open, mock_awake, mock_wifi):
        mock_wifi.return_value = (True, 'MyWifi', '192.168.1.5')
        mock_adb = MagicMock()
        mock_adb.is_proot_installed.return_value = True
        mock_adb.is_connected.return_value = False
        mock_discover.return_value = None
        run_bootstrap(mock_adb, 60)
        mock_error.assert_called_once_with('Error: Could not find the device.')
        mock_sleep.assert_called_once()

    @patch('sxentrie.cli.commands.bootstrap.check_wifi_conn')
    @patch('sxentrie.cli.commands.bootstrap.keep_device_awake')
    @patch('sxentrie.cli.commands.bootstrap.open_wireless_dbg_settings')
    @patch('sxentrie.cli.commands.bootstrap._discover_dev_with_ui')
    @patch('sxentrie.cli.commands.bootstrap._handle_conn_post_discovery')
    @patch('sxentrie.cli.commands.bootstrap.allow_device_to_sleep')
    def test_bootstrap_post_discovery_connects(self, mock_sleep, mock_post_conn, mock_discover, mock_open, mock_awake, mock_wifi):
        mock_wifi.return_value = (True, 'MyWifi', '192.168.1.5')
        mock_adb = MagicMock()
        mock_adb.is_proot_installed.return_value = True
        mock_adb.is_connected.return_value = False
        mock_discover.return_value = {'dev_addr': '192.168.1.10', 'pair_port': 37001, 'conn_port': 5555}
        mock_post_conn.return_value = True
        run_bootstrap(mock_adb, 60)
        mock_post_conn.assert_called_once()
        mock_sleep.assert_called_once()

    @patch('sxentrie.cli.commands.bootstrap.check_wifi_conn')
    @patch('sxentrie.cli.commands.bootstrap.keep_device_awake')
    @patch('sxentrie.cli.commands.bootstrap.open_wireless_dbg_settings')
    @patch('sxentrie.cli.commands.bootstrap._discover_dev_with_ui')
    @patch('sxentrie.cli.commands.bootstrap._handle_conn_post_discovery')
    @patch('sxentrie.cli.commands.bootstrap._handle_pairing_and_conn')
    @patch('sxentrie.cli.commands.bootstrap.allow_device_to_sleep')
    def test_bootstrap_goes_to_pairing(self, mock_sleep, mock_pairing, mock_post_conn, mock_discover, mock_open, mock_awake, mock_wifi):
        mock_wifi.return_value = (True, 'MyWifi', '192.168.1.5')
        mock_adb = MagicMock()
        mock_adb.is_proot_installed.return_value = True
        mock_adb.is_connected.return_value = False
        res = {'dev_addr': '192.168.1.10', 'pair_port': 37001, 'conn_port': None}
        mock_discover.return_value = res
        mock_post_conn.return_value = False
        run_bootstrap(mock_adb, 60, name='MyTestDevice', use_qr=True)
        mock_pairing.assert_called_once_with(mock_adb, res, 60, 'MyTestDevice', True)
        mock_sleep.assert_called_once()

    @patch('sxentrie.cli.commands.bootstrap.get_clipboard_content')
    @patch('sxentrie.cli.commands.bootstrap.ask_user_for_pair_code')
    def test_get_pairing_code_clipboard_polling(self, mock_ask, mock_get_clip):
        from sxentrie.cli.commands.bootstrap import _get_pairing_code
        mock_get_clip.side_effect = ['old_clip', 'old_clip', '123456']
        
        def fake_ask(timeout, check_callback):
            if check_callback:
                res1 = check_callback()
                res2 = check_callback()
                return res2, None
            return None, 'Failed'
        
        mock_ask.side_effect = fake_ask
        code, err = _get_pairing_code(use_qr=False, timeout=10, seen_codes=set())
        self.assertEqual(code, '123456')
        self.assertIsNone(err)

if __name__ == '__main__':
    unittest.main()