import json
import subprocess
import unittest
from unittest.mock import patch, MagicMock

class TestCheckWifiConn(unittest.TestCase):

    @patch('sxentrie.core.system.subprocess.run')
    def test_connected_wifi(self, mock_run):
        wifi_data = {'supplicant_state': 'COMPLETED', 'network_name': 'MyWifi', 'ip': '192.168.1.42'}
        mock_run.return_value = MagicMock(returncode=0, stdout=json.dumps(wifi_data))
        from sxentrie.core.system import check_wifi_conn
        connected, name, addr = check_wifi_conn()
        self.assertTrue(connected)
        self.assertEqual(name, 'MyWifi')
        self.assertEqual(addr, '192.168.1.42')

    @patch('sxentrie.core.system.subprocess.run')
    def test_connected_wifi_uses_ssid_fallback(self, mock_run):
        wifi_data = {'supplicant_state': 'COMPLETED', 'ssid': 'FallbackSSID', 'device_address': '10.0.0.5'}
        mock_run.return_value = MagicMock(returncode=0, stdout=json.dumps(wifi_data))
        from sxentrie.core.system import check_wifi_conn
        connected, name, addr = check_wifi_conn()
        self.assertTrue(connected)
        self.assertEqual(name, 'FallbackSSID')
        self.assertEqual(addr, '10.0.0.5')

    @patch('sxentrie.core.system.subprocess.run')
    def test_not_connected_supplicant_scanning(self, mock_run):
        wifi_data = {'supplicant_state': 'SCANNING'}
        mock_run.return_value = MagicMock(returncode=0, stdout=json.dumps(wifi_data))
        from sxentrie.core.system import check_wifi_conn
        connected, name, addr = check_wifi_conn()
        self.assertFalse(connected)
        self.assertIsNone(name)
        self.assertIsNone(addr)

    @patch('sxentrie.core.system.subprocess.run')
    def test_not_connected_supplicant_disconnected(self, mock_run):
        wifi_data = {'supplicant_state': 'DISCONNECTED'}
        mock_run.return_value = MagicMock(returncode=0, stdout=json.dumps(wifi_data))
        from sxentrie.core.system import check_wifi_conn
        connected, name, addr = check_wifi_conn()
        self.assertFalse(connected)

    @patch('sxentrie.core.system.subprocess.run')
    def test_command_returns_nonzero(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout='')
        from sxentrie.core.system import check_wifi_conn
        connected, name, addr = check_wifi_conn()
        self.assertFalse(connected)
        self.assertIsNone(name)
        self.assertIsNone(addr)

    @patch('sxentrie.core.system.subprocess.run', side_effect=FileNotFoundError)
    def test_termux_api_missing(self, mock_run):
        from sxentrie.core.system import check_wifi_conn
        connected, name, addr = check_wifi_conn()
        self.assertFalse(connected)
        self.assertIsNone(name)
        self.assertIsNone(addr)

    @patch('sxentrie.core.system.subprocess.run', side_effect=subprocess.TimeoutExpired(cmd='', timeout=5))
    def test_timeout(self, mock_run):
        from sxentrie.core.system import check_wifi_conn
        connected, name, addr = check_wifi_conn()
        self.assertFalse(connected)

    @patch('sxentrie.core.system.subprocess.run')
    def test_invalid_json_response(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout='not json{{')
        from sxentrie.core.system import check_wifi_conn
        connected, name, addr = check_wifi_conn()
        self.assertFalse(connected)

    @patch('sxentrie.core.system.subprocess.run')
    def test_connected_unknown_defaults(self, mock_run):
        wifi_data = {'supplicant_state': 'COMPLETED'}
        mock_run.return_value = MagicMock(returncode=0, stdout=json.dumps(wifi_data))
        from sxentrie.core.system import check_wifi_conn
        connected, name, addr = check_wifi_conn()
        self.assertTrue(connected)
        self.assertEqual(name, '<unknown>')
        self.assertEqual(addr, '<unknown>')

class TestKeepDeviceAwake(unittest.TestCase):

    @patch('sxentrie.core.system.subprocess.run')
    def test_keep_awake_success(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.core.system import keep_device_awake
        self.assertTrue(keep_device_awake())
        mock_run.assert_called_once_with(['termux-wake-lock'], check=False, timeout=5)

    @patch('sxentrie.core.system.subprocess.run', side_effect=FileNotFoundError)
    def test_keep_awake_missing_command(self, mock_run):
        from sxentrie.core.system import keep_device_awake
        self.assertFalse(keep_device_awake())

    @patch('sxentrie.core.system.subprocess.run', side_effect=subprocess.TimeoutExpired(cmd='', timeout=5))
    def test_keep_awake_timeout(self, mock_run):
        from sxentrie.core.system import keep_device_awake
        self.assertFalse(keep_device_awake())

class TestAllowDeviceToSleep(unittest.TestCase):

    @patch('sxentrie.core.system.subprocess.run')
    def test_allow_sleep_success(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.core.system import allow_device_to_sleep
        allow_device_to_sleep()
        mock_run.assert_called_once_with(['termux-wake-unlock'], check=False, timeout=5)

    @patch('sxentrie.core.system.subprocess.run', side_effect=FileNotFoundError)
    def test_allow_sleep_missing_command(self, mock_run):
        from sxentrie.core.system import allow_device_to_sleep
        allow_device_to_sleep()

    @patch('sxentrie.core.system.subprocess.run', side_effect=subprocess.TimeoutExpired(cmd='', timeout=5))
    def test_allow_sleep_timeout(self, mock_run):
        from sxentrie.core.system import allow_device_to_sleep
        allow_device_to_sleep()

class TestGetClipboardContent(unittest.TestCase):

    @patch('sxentrie.core.system.subprocess.run')
    def test_clipboard_returns_content(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout='  hello world  ')
        from sxentrie.core.system import get_clipboard_content
        self.assertEqual(get_clipboard_content(), 'hello world')

    @patch('sxentrie.core.system.subprocess.run')
    def test_clipboard_returns_empty_string_as_none(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout='   ')
        from sxentrie.core.system import get_clipboard_content
        result = get_clipboard_content()
        self.assertEqual(result, '')

    @patch('sxentrie.core.system.subprocess.run')
    def test_clipboard_nonzero_returncode(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout='')
        from sxentrie.core.system import get_clipboard_content
        self.assertIsNone(get_clipboard_content())

    @patch('sxentrie.core.system.subprocess.run', side_effect=FileNotFoundError)
    def test_clipboard_command_missing(self, mock_run):
        from sxentrie.core.system import get_clipboard_content
        self.assertIsNone(get_clipboard_content())

    @patch('sxentrie.core.system.subprocess.run', side_effect=subprocess.TimeoutExpired(cmd='', timeout=2))
    def test_clipboard_timeout(self, mock_run):
        from sxentrie.core.system import get_clipboard_content
        self.assertIsNone(get_clipboard_content())

class TestGetTemporaryFolder(unittest.TestCase):

    @patch.dict('os.environ', {'TMPDIR': '/custom/tmp'})
    def test_uses_tmpdir_env(self):
        from sxentrie.core.system import get_temporary_folder
        self.assertEqual(get_temporary_folder(), '/custom/tmp')

    @patch.dict('os.environ', {}, clear=True)
    def test_uses_default_when_no_env(self):
        from sxentrie.core.system import get_temporary_folder
        self.assertEqual(get_temporary_folder(), '/data/data/com.termux/files/usr/tmp')

class TestOpenWirelessDbgSettings(unittest.TestCase):

    @patch('sxentrie.core.system.subprocess.run')
    def test_success_with_termux_am(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.core.system import open_wireless_dbg_settings
        open_wireless_dbg_settings()
        self.assertEqual(mock_run.call_count, 1)
        call_args = mock_run.call_args[0][0]
        self.assertEqual(call_args[0], 'termux-am')

    @patch('sxentrie.core.system.subprocess.run')
    def test_falls_back_to_am_on_failure(self, mock_run):
        mock_run.side_effect = [MagicMock(returncode=1), MagicMock(returncode=0)]
        from sxentrie.core.system import open_wireless_dbg_settings
        open_wireless_dbg_settings()
        self.assertEqual(mock_run.call_count, 2)
        second_call_args = mock_run.call_args_list[1][0][0]
        self.assertEqual(second_call_args[0], 'am')

    @patch('sxentrie.core.system.subprocess.run', side_effect=FileNotFoundError)
    def test_handles_missing_am(self, mock_run):
        from sxentrie.core.system import open_wireless_dbg_settings
        open_wireless_dbg_settings()
if __name__ == '__main__':
    unittest.main()