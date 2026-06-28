import unittest
from unittest.mock import patch, MagicMock, PropertyMock

class TestFindPairCodeInLogs(unittest.TestCase):

    def setUp(self):
        self.run_patcher = patch('sxentrie.core.logcat.subprocess.run')
        self.mock_run = self.run_patcher.start()
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ''
        mock_result.stderr = ''
        self.mock_run.return_value = mock_result

    def tearDown(self):
        self.run_patcher.stop()

    def _make_mock_process(self, chunks):
        mock_proc = MagicMock()
        mock_proc.__enter__.return_value = mock_proc
        mock_proc.__exit__.return_value = None
        mock_stdout = MagicMock()
        mock_stdout.fileno.return_value = 3
        chunk_iter = iter(chunks)

        def read_side_effect(size):
            try:
                return next(chunk_iter)
            except StopIteration:
                return b''
        mock_stdout.read.side_effect = read_side_effect
        mock_proc.stdout = mock_stdout
        mock_proc.stderr = MagicMock()
        mock_proc.kill.return_value = None
        mock_proc.communicate.return_value = (b'', b'')
        return mock_proc

    @patch('sxentrie.core.logcat.time')
    @patch('sxentrie.core.logcat.select.select')
    @patch('sxentrie.core.logcat.os.set_blocking')
    @patch('sxentrie.core.logcat.subprocess.Popen')
    def test_returns_code_on_match(self, mock_popen, mock_set_blocking, mock_select, mock_time):
        log_line = b'06-01 12:00:00.000  1234  5678 D WifiSettings: updateUIPairCode: 654321\n'
        mock_proc = self._make_mock_process([log_line])
        mock_popen.return_value = mock_proc
        mock_time.time.side_effect = [0.0, 0.1]
        mock_select.return_value = ([mock_proc.stdout], [], [])
        from sxentrie.core.logcat import find_pair_code_in_logs
        result = find_pair_code_in_logs(timeout=10)
        self.assertEqual(result, '654321')
        mock_proc.kill.assert_called_once()
        mock_proc.communicate.assert_called_once()

    @patch('sxentrie.core.logcat.time')
    @patch('sxentrie.core.logcat.select.select')
    @patch('sxentrie.core.logcat.os.set_blocking')
    @patch('sxentrie.core.logcat.subprocess.Popen')
    def test_returns_none_when_logcat_not_found(self, mock_popen, mock_set_blocking, mock_select, mock_time):
        mock_popen.side_effect = FileNotFoundError('logcat not found')
        from sxentrie.core.logcat import find_pair_code_in_logs
        result = find_pair_code_in_logs(timeout=5)
        self.assertIsNone(result)

    @patch('sxentrie.core.logcat.time')
    @patch('sxentrie.core.logcat.select.select')
    @patch('sxentrie.core.logcat.os.set_blocking')
    @patch('sxentrie.core.logcat.subprocess.Popen')
    def test_raises_permission_error_on_permission_denied(self, mock_popen, mock_set_blocking, mock_select, mock_time):
        mock_popen.side_effect = PermissionError('permission denied')
        from sxentrie.core.logcat import find_pair_code_in_logs
        with self.assertRaises(PermissionError):
            find_pair_code_in_logs(timeout=5)

    @patch('sxentrie.core.logcat.time')
    @patch('sxentrie.core.logcat.select.select')
    @patch('sxentrie.core.logcat.os.set_blocking')
    @patch('sxentrie.core.logcat.subprocess.Popen')
    def test_skips_seen_codes(self, mock_popen, mock_set_blocking, mock_select, mock_time):
        lines = b'06-01 12:00:00.000 D WifiSettings: updateUIPairCode: 111111\n06-01 12:00:01.000 D WifiSettings: updateUIPairCode: 222222\n'
        mock_proc = self._make_mock_process([lines])
        mock_popen.return_value = mock_proc
        mock_time.time.side_effect = [0.0, 0.1]
        mock_select.return_value = ([mock_proc.stdout], [], [])
        from sxentrie.core.logcat import find_pair_code_in_logs
        seen = {'111111'}
        result = find_pair_code_in_logs(timeout=10, seen_codes=seen)
        self.assertEqual(result, '222222')

    @patch('sxentrie.core.logcat.time')
    @patch('sxentrie.core.logcat.select.select')
    @patch('sxentrie.core.logcat.os.set_blocking')
    @patch('sxentrie.core.logcat.subprocess.Popen')
    def test_returns_none_on_timeout(self, mock_popen, mock_set_blocking, mock_select, mock_time):
        mock_proc = self._make_mock_process([])
        mock_popen.return_value = mock_proc
        mock_time.time.side_effect = [0.0, 100.0]
        mock_select.return_value = ([], [], [])
        from sxentrie.core.logcat import find_pair_code_in_logs
        result = find_pair_code_in_logs(timeout=5)
        self.assertIsNone(result)
        mock_proc.kill.assert_called_once()

    @patch('sxentrie.core.logcat.time')
    @patch('sxentrie.core.logcat.select.select')
    @patch('sxentrie.core.logcat.os.set_blocking')
    @patch('sxentrie.core.logcat.subprocess.Popen')
    def test_returns_none_when_no_match_in_logs(self, mock_popen, mock_set_blocking, mock_select, mock_time):
        log_line = b'06-01 12:00:00.000 D SomeOtherTag: random log message\n'
        mock_proc = self._make_mock_process([log_line, b''])
        mock_popen.return_value = mock_proc
        mock_time.time.side_effect = [0.0, 0.1, 0.2, 100.0]
        mock_select.side_effect = [([mock_proc.stdout], [], []), ([mock_proc.stdout], [], []), ([], [], [])]
        from sxentrie.core.logcat import find_pair_code_in_logs
        result = find_pair_code_in_logs(timeout=5)
        self.assertIsNone(result)

    @patch('sxentrie.core.logcat.time')
    @patch('sxentrie.core.logcat.select.select')
    @patch('sxentrie.core.logcat.os.set_blocking')
    @patch('sxentrie.core.logcat.subprocess.Popen')
    def test_all_codes_seen_returns_none(self, mock_popen, mock_set_blocking, mock_select, mock_time):
        lines = b'06-01 12:00:00.000 D WifiSettings: updateUIPairCode: 999999\n'
        mock_proc = self._make_mock_process([lines, b''])
        mock_popen.return_value = mock_proc
        mock_time.time.side_effect = [0.0, 0.1, 0.2, 100.0]
        mock_select.side_effect = [([mock_proc.stdout], [], []), ([mock_proc.stdout], [], []), ([], [], [])]
        from sxentrie.core.logcat import find_pair_code_in_logs
        result = find_pair_code_in_logs(timeout=5, seen_codes={'999999'})
        self.assertIsNone(result)

    @patch('sxentrie.core.logcat.time')
    @patch('sxentrie.core.logcat.select.select')
    @patch('sxentrie.core.logcat.os.set_blocking')
    @patch('sxentrie.core.logcat.subprocess.Popen')
    def test_popen_called_with_correct_args(self, mock_popen, mock_set_blocking, mock_select, mock_time):
        mock_proc = self._make_mock_process([])
        mock_popen.return_value = mock_proc
        mock_time.time.side_effect = [0.0, 100.0]
        mock_select.return_value = ([], [], [])
        from sxentrie.core.logcat import find_pair_code_in_logs
        find_pair_code_in_logs(timeout=1)
        mock_popen.assert_called_once()
        call_args = mock_popen.call_args
        self.assertEqual(call_args[0][0], ['logcat', '-T', '1', '-e', 'updateUIPairCode:'])

    @patch('sxentrie.core.logcat.time')
    @patch('sxentrie.core.logcat.select.select')
    @patch('sxentrie.core.logcat.os.set_blocking')
    @patch('sxentrie.core.logcat.subprocess.Popen')
    def test_returns_first_unseen_code(self, mock_popen, mock_set_blocking, mock_select, mock_time):
        log_line = b'06-01 12:00:00.000 D WifiSettings: updateUIPairCode: 123456\n'
        mock_proc = self._make_mock_process([log_line])
        mock_popen.return_value = mock_proc
        mock_time.time.side_effect = [0.0, 0.1]
        mock_select.return_value = ([mock_proc.stdout], [], [])
        from sxentrie.core.logcat import find_pair_code_in_logs
        result = find_pair_code_in_logs(timeout=10, seen_codes=set())
        self.assertEqual(result, '123456')
if __name__ == '__main__':
    unittest.main()