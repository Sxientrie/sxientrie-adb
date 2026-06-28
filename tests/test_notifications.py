import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock, call

class TestEnsureChannel(unittest.TestCase):

    @patch('sxentrie.ui.notifications.subprocess.run')
    def test_ensure_channel_calls_termux(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.ui.notifications import _ensure_channel
        _ensure_channel()
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], 'termux-notification-channel')
        self.assertIn('sxentrie-automation', args)

    @patch('sxentrie.ui.notifications.subprocess.run', side_effect=FileNotFoundError)
    def test_ensure_channel_handles_missing_command(self, mock_run):
        from sxentrie.ui.notifications import _ensure_channel
        _ensure_channel()

class TestHideQuickConnect(unittest.TestCase):

    @patch('sxentrie.ui.notifications.subprocess.run')
    def test_hide_quick_connect(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.ui.notifications import hide_quick_connect
        hide_quick_connect()
        mock_run.assert_called_once_with(['termux-notification-remove', 'sxentrie-quick-connect'], check=False, timeout=5)

    @patch('sxentrie.ui.notifications.subprocess.run', side_effect=FileNotFoundError)
    def test_hide_quick_connect_missing_command(self, mock_run):
        from sxentrie.ui.notifications import hide_quick_connect
        hide_quick_connect()

    @patch('sxentrie.ui.notifications.subprocess.run', side_effect=OSError('some error'))
    def test_hide_quick_connect_os_error(self, mock_run):
        from sxentrie.ui.notifications import hide_quick_connect
        hide_quick_connect()

class TestShowQuickConnect(unittest.TestCase):

    @patch('sxentrie.ui.notifications.shutil.which', return_value='/usr/bin/sxentrie')
    @patch('sxentrie.ui.notifications.subprocess.run')
    def test_show_connected(self, mock_run, mock_which):
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.ui.notifications import show_quick_connect
        show_quick_connect(is_connected=True)
        self.assertEqual(mock_run.call_count, 2)
        notif_args = mock_run.call_args_list[1][0][0]
        self.assertIn('--title', notif_args)
        title_idx = notif_args.index('--title') + 1
        self.assertIn('Connected', notif_args[title_idx])
        btn_action_idx = notif_args.index('--button1-action') + 1
        self.assertIn('disconnect', notif_args[btn_action_idx])

    @patch('sxentrie.ui.notifications.shutil.which', return_value=None)
    @patch('sxentrie.ui.notifications.subprocess.run')
    def test_show_ready_to_connect(self, mock_run, mock_which):
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.ui.notifications import show_quick_connect
        show_quick_connect(is_connected=False)
        self.assertEqual(mock_run.call_count, 2)
        notif_args = mock_run.call_args_list[1][0][0]
        title_idx = notif_args.index('--title') + 1
        self.assertIn('Ready to Connect', notif_args[title_idx])
        btn_action_idx = notif_args.index('--button1-action') + 1
        self.assertIn('bootstrap', notif_args[btn_action_idx])

    @patch('sxentrie.ui.notifications.shutil.which', return_value='/usr/bin/sxentrie')
    @patch('sxentrie.ui.notifications.subprocess.run', side_effect=FileNotFoundError)
    def test_show_handles_missing_command(self, mock_run, mock_which):
        from sxentrie.ui.notifications import show_quick_connect
        show_quick_connect()

class TestAskUserForPairCode(unittest.TestCase):

    @patch('sxentrie.ui.notifications.subprocess.run')
    @patch('sxentrie.ui.notifications.time.sleep')
    @patch('sxentrie.ui.notifications.time.time')
    @patch('sxentrie.ui.notifications.uuid.uuid4')
    @patch('sxentrie.ui.notifications.get_temporary_folder')
    def test_returns_valid_code(self, mock_tmpfolder, mock_uuid, mock_time, mock_sleep, mock_run):
        tmpdir = tempfile.mkdtemp()
        mock_tmpfolder.return_value = tmpdir
        mock_uuid.return_value = MagicMock(hex='abc123')
        mock_time.side_effect = [0.0, 0.1]
        mock_run.return_value = MagicMock(returncode=0)
        reply_path = Path(tmpdir) / 'sx_pair_abc123'
        from sxentrie.ui.notifications import ask_user_for_pair_code
        original_touch = Path.touch

        def fake_touch(self, **kwargs):
            original_touch(self, **kwargs)
            self.write_text('  654321  ')
        with patch.object(Path, 'touch', fake_touch):
            code, err = ask_user_for_pair_code(timeout=60)
        self.assertEqual(code, '654321')
        self.assertIsNone(err)
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)

    @patch('sxentrie.ui.notifications.subprocess.run')
    @patch('sxentrie.ui.notifications.time.sleep')
    @patch('sxentrie.ui.notifications.time.time')
    @patch('sxentrie.ui.notifications.uuid.uuid4')
    @patch('sxentrie.ui.notifications.get_temporary_folder')
    def test_returns_error_when_notification_fails(self, mock_tmpfolder, mock_uuid, mock_time, mock_sleep, mock_run):
        tmpdir = tempfile.mkdtemp()
        mock_tmpfolder.return_value = tmpdir
        mock_uuid.return_value = MagicMock(hex='def456')
        mock_time.return_value = 0.0
        mock_run.side_effect = [MagicMock(returncode=0), MagicMock(returncode=1), MagicMock(returncode=0)]
        from sxentrie.ui.notifications import ask_user_for_pair_code
        code, err = ask_user_for_pair_code(timeout=60)
        self.assertIsNone(code)
        self.assertIn('Failed to display notification', err)
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)

    @patch('sxentrie.ui.notifications.subprocess.run')
    @patch('sxentrie.ui.notifications.time.sleep')
    @patch('sxentrie.ui.notifications.time.time')
    @patch('sxentrie.ui.notifications.uuid.uuid4')
    @patch('sxentrie.ui.notifications.get_temporary_folder')
    def test_timeout_returns_none(self, mock_tmpfolder, mock_uuid, mock_time, mock_sleep, mock_run):
        tmpdir = tempfile.mkdtemp()
        mock_tmpfolder.return_value = tmpdir
        mock_uuid.return_value = MagicMock(hex='ghi789')
        mock_time.side_effect = [0.0, 0.0, 100.0]
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.ui.notifications import ask_user_for_pair_code
        code, err = ask_user_for_pair_code(timeout=5)
        self.assertIsNone(code)
        self.assertIn('timed out', err)
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)

    @patch('sxentrie.ui.notifications.subprocess.run')
    @patch('sxentrie.ui.notifications.time.sleep')
    @patch('sxentrie.ui.notifications.time.time')
    @patch('sxentrie.ui.notifications.uuid.uuid4')
    @patch('sxentrie.ui.notifications.get_temporary_folder')
    def test_ignores_non_numeric_input(self, mock_tmpfolder, mock_uuid, mock_time, mock_sleep, mock_run):
        tmpdir = tempfile.mkdtemp()
        mock_tmpfolder.return_value = tmpdir
        mock_uuid.return_value = MagicMock(hex='jkl000')
        mock_time.side_effect = [0.0, 0.1, 100.0]
        mock_run.return_value = MagicMock(returncode=0)
        reply_path = Path(tmpdir) / 'sx_pair_jkl000'
        from sxentrie.ui.notifications import ask_user_for_pair_code
        original_touch = Path.touch

        def fake_touch(self, **kwargs):
            original_touch(self, **kwargs)
            self.write_text('abc')
        with patch.object(Path, 'touch', fake_touch):
            code, err = ask_user_for_pair_code(timeout=5)
        self.assertIsNone(code)
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)

class TestPromptForConnPort(unittest.TestCase):

    @patch('sxentrie.ui.notifications.subprocess.run')
    @patch('sxentrie.ui.notifications.time.sleep')
    @patch('sxentrie.ui.notifications.time.time')
    @patch('sxentrie.ui.notifications.uuid.uuid4')
    @patch('sxentrie.ui.notifications.get_temporary_folder')
    def test_returns_valid_port(self, mock_tmpfolder, mock_uuid, mock_time, mock_sleep, mock_run):
        tmpdir = tempfile.mkdtemp()
        mock_tmpfolder.return_value = tmpdir
        mock_uuid.return_value = MagicMock(hex='port01')
        mock_time.side_effect = [0.0, 0.1]
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.ui.notifications import prompt_for_conn_port
        original_touch = Path.touch

        def fake_touch(self, **kwargs):
            original_touch(self, **kwargs)
            self.write_text('5555')
        with patch.object(Path, 'touch', fake_touch):
            port, err = prompt_for_conn_port(timeout=60)
        self.assertEqual(port, 5555)
        self.assertIsNone(err)
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)

    @patch('sxentrie.ui.notifications.subprocess.run')
    @patch('sxentrie.ui.notifications.time.sleep')
    @patch('sxentrie.ui.notifications.time.time')
    @patch('sxentrie.ui.notifications.uuid.uuid4')
    @patch('sxentrie.ui.notifications.get_temporary_folder')
    def test_timeout_returns_none(self, mock_tmpfolder, mock_uuid, mock_time, mock_sleep, mock_run):
        tmpdir = tempfile.mkdtemp()
        mock_tmpfolder.return_value = tmpdir
        mock_uuid.return_value = MagicMock(hex='port02')
        mock_time.side_effect = [0.0, 0.0, 100.0]
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.ui.notifications import prompt_for_conn_port
        port, err = prompt_for_conn_port(timeout=5)
        self.assertIsNone(port)
        self.assertIn('timed out', err)
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)

    @patch('sxentrie.ui.notifications.subprocess.run')
    @patch('sxentrie.ui.notifications.time.sleep')
    @patch('sxentrie.ui.notifications.time.time')
    @patch('sxentrie.ui.notifications.uuid.uuid4')
    @patch('sxentrie.ui.notifications.get_temporary_folder')
    def test_ignores_non_digit_port(self, mock_tmpfolder, mock_uuid, mock_time, mock_sleep, mock_run):
        tmpdir = tempfile.mkdtemp()
        mock_tmpfolder.return_value = tmpdir
        mock_uuid.return_value = MagicMock(hex='port03')
        mock_time.side_effect = [0.0, 0.1, 100.0]
        mock_run.return_value = MagicMock(returncode=0)
        from sxentrie.ui.notifications import prompt_for_conn_port
        original_touch = Path.touch

        def fake_touch(self, **kwargs):
            original_touch(self, **kwargs)
            self.write_text('not-a-port')
        with patch.object(Path, 'touch', fake_touch):
            port, err = prompt_for_conn_port(timeout=5)
        self.assertIsNone(port)
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)
if __name__ == '__main__':
    unittest.main()