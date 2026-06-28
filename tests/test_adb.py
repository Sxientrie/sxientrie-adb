import unittest
from unittest.mock import patch, MagicMock
import subprocess

class TestDeviceConnectionInstall(unittest.TestCase):

    def setUp(self):
        from sxentrie.core.adb import DevConn
        self.dc = DevConn()

    @patch('sxentrie.core.adb.shutil.which', return_value='/usr/bin/adb')
    def test_is_installed_true(self, mock_which):
        self.assertTrue(self.dc.is_installed())

    @patch('sxentrie.core.adb.shutil.which', return_value=None)
    def test_is_installed_false(self, mock_which):
        self.assertFalse(self.dc.is_installed())

    @patch('sxentrie.core.adb.shutil.which')
    def test_is_proot_installed(self, mock_which):
        mock_which.return_value = '/usr/bin/proot'
        self.assertTrue(self.dc.is_proot_installed())
        mock_which.return_value = None
        self.assertFalse(self.dc.is_proot_installed())

class TestDeviceConnectionConnected(unittest.TestCase):

    def setUp(self):
        from sxentrie.core.adb import DevConn
        self.dc = DevConn()

    @patch('subprocess.run')
    def test_connected_with_wireless_device(self, mock_run):
        mock_run.return_value = MagicMock(stdout='List of devices attached\n192.168.1.10:5555\tdevice\n', returncode=0)
        self.assertTrue(self.dc.is_connected())

    @patch('subprocess.run')
    def test_not_connected_empty_list(self, mock_run):
        mock_run.return_value = MagicMock(stdout='List of devices attached\n\n', returncode=0)
        self.assertFalse(self.dc.is_connected())

    @patch('subprocess.run')
    def test_not_connected_usb_only(self, mock_run):
        mock_run.return_value = MagicMock(stdout='List of devices attached\nABC123DEF\tdevice\n', returncode=0)
        self.assertFalse(self.dc.is_connected())

    @patch('subprocess.run', side_effect=FileNotFoundError)
    def test_not_connected_adb_missing(self, mock_run):
        self.assertFalse(self.dc.is_connected())

    @patch('subprocess.run', side_effect=subprocess.TimeoutExpired(cmd='adb', timeout=10))
    def test_not_connected_timeout(self, mock_run):
        self.assertFalse(self.dc.is_connected())

class TestDeviceConnectionConnect(unittest.TestCase):

    def setUp(self):
        from sxentrie.core.adb import DevConn
        self.dc = DevConn()
        self.audit_patcher = patch.object(DevConn, '_audit_log')
        self.mock_audit = self.audit_patcher.start()

    def tearDown(self):
        self.audit_patcher.stop()

    @patch('subprocess.run')
    def test_connect_success(self, mock_run):
        mock_run.side_effect = [MagicMock(stdout='connected to 192.168.1.10:5555', stderr='', returncode=0), MagicMock(stdout='device', stderr='', returncode=0)]
        ok, msg = self.dc.connect('192.168.1.10', 5555)
        self.assertTrue(ok)
        self.assertEqual(msg, '')

    @patch('subprocess.run')
    def test_connect_already_connected(self, mock_run):
        mock_run.side_effect = [MagicMock(stdout='already connected to 192.168.1.10:5555', stderr='', returncode=0), MagicMock(stdout='device', stderr='', returncode=0)]
        ok, msg = self.dc.connect('192.168.1.10', 5555)
        self.assertTrue(ok)

    @patch('subprocess.run')
    def test_connect_failure(self, mock_run):
        mock_run.return_value = MagicMock(stdout='failed to connect to 192.168.1.10:5555', stderr='', returncode=0)
        ok, msg = self.dc.connect('192.168.1.10', 5555)
        self.assertFalse(ok)

    @patch('subprocess.run', side_effect=subprocess.TimeoutExpired(cmd='adb', timeout=15))
    def test_connect_timeout(self, mock_run):
        ok, msg = self.dc.connect('192.168.1.10', 5555)
        self.assertFalse(ok)
        self.assertIn('timed out', msg)

class TestDeviceConnectionDisconnect(unittest.TestCase):

    def setUp(self):
        from sxentrie.core.adb import DevConn
        self.dc = DevConn()
        self.audit_patcher = patch.object(DevConn, '_audit_log')
        self.mock_audit = self.audit_patcher.start()

    def tearDown(self):
        self.audit_patcher.stop()

    @patch('subprocess.run')
    def test_disconnect_all_success(self, mock_run):
        mock_run.return_value = MagicMock(stdout='disconnected everything', stderr='', returncode=0)
        ok, msg = self.dc.disconnect()
        self.assertTrue(ok)

    @patch('subprocess.run')
    def test_disconnect_specific_success(self, mock_run):
        mock_run.return_value = MagicMock(stdout='disconnected 192.168.1.10:5555', stderr='', returncode=0)
        ok, msg = self.dc.disconnect('192.168.1.10:5555')
        self.assertTrue(ok)

class TestDeviceConnectionPair(unittest.TestCase):

    def setUp(self):
        from sxentrie.core.adb import DevConn
        self.dc = DevConn()
        self.audit_patcher = patch.object(DevConn, '_audit_log')
        self.mock_audit = self.audit_patcher.start()

    def tearDown(self):
        self.audit_patcher.stop()

    @patch('sxentrie.core.adb.shutil.which', return_value=None)
    def test_pair_without_proot(self, mock_which):
        ok, msg = self.dc.pair('192.168.1.10', 37000, '123456')
        self.assertFalse(ok)
        self.assertIn('proot', msg)

    @patch('sxentrie.core.adb.shutil.which', return_value='/usr/bin/proot')
    @patch('subprocess.run')
    def test_pair_success(self, mock_run, mock_which):
        mock_run.return_value = MagicMock(stdout='Successfully paired to 192.168.1.10:37000', stderr='', returncode=0)
        ok, msg = self.dc.pair('192.168.1.10', 37000, '123456')
        self.assertTrue(ok)

    @patch('sxentrie.core.adb.shutil.which', return_value='/usr/bin/proot')
    @patch('subprocess.run')
    def test_pair_failure_rejected(self, mock_run, mock_which):
        mock_run.return_value = MagicMock(stdout='', stderr='Failed: rejected', returncode=1)
        ok, msg = self.dc.pair('192.168.1.10', 37000, '123456')
        self.assertFalse(ok)

class TestRunDeviceCommand(unittest.TestCase):

    def setUp(self):
        from sxentrie.core.adb import DevConn
        self.dc = DevConn()

    @patch('subprocess.run')
    def test_captured_command(self, mock_run):
        mock_run.return_value = MagicMock(stdout='12\n', stderr='', returncode=0)
        rc, output = self.dc.run_dev_cmd('getprop', 'ro.build.version.sdk', capture=True)
        self.assertEqual(rc, 0)
        self.assertEqual(output, '12')

    @patch('subprocess.run', side_effect=FileNotFoundError)
    def test_command_adb_missing(self, mock_run):
        rc, output = self.dc.run_dev_cmd('whoami', capture=True)
        self.assertEqual(rc, 1)
        self.assertIn('not installed', output)
if __name__ == '__main__':
    unittest.main()