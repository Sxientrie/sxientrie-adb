import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

class TestProfilePersistence(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.mock_home = Path(self.tmpdir)
        self.patcher = patch('sxentrie.core.profile.Path.home', return_value=self.mock_home)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_save_and_load_profile(self):
        from sxentrie.core.profile import save_profile, load_profile
        save_profile('192.168.1.10', 5555)
        result = load_profile()
        self.assertIsNotNone(result)
        self.assertEqual(result, ('192.168.1.10', 5555))

    def test_load_empty_profile(self):
        from sxentrie.core.profile import load_profile
        result = load_profile()
        self.assertIsNone(result)

    def test_clear_profile(self):
        from sxentrie.core.profile import save_profile, load_profile, clear_profile
        save_profile('10.0.0.1', 4321)
        clear_profile()
        result = load_profile()
        self.assertIsNone(result)

    def test_profile_file_permissions(self):
        from sxentrie.core.profile import save_profile
        save_profile('192.168.1.10', 5555)
        profile_path = self.mock_home / '.sxentrie_profile'
        mode = oct(profile_path.stat().st_mode & 511)
        self.assertEqual(mode, '0o600', f'Profile should be owner-only, got {mode}')

    def test_save_overwrites_existing(self):
        from sxentrie.core.profile import save_profile, load_profile
        save_profile('192.168.1.10', 5555)
        save_profile('10.0.0.2', 9999)
        result = load_profile()
        self.assertEqual(result, ('10.0.0.2', 9999))

    def test_load_corrupted_profile_returns_none(self):
        from sxentrie.core.profile import load_profile
        profile_path = self.mock_home / '.sxentrie_profile'
        profile_path.write_text('not valid json {{{')
        result = load_profile()
        self.assertIsNone(result)

    def test_load_incomplete_profile_returns_none(self):
        from sxentrie.core.profile import load_profile
        profile_path = self.mock_home / '.sxentrie_profile'
        profile_path.write_text(json.dumps({'device_address': '1.2.3.4'}))
        result = load_profile()
        self.assertIsNone(result)
if __name__ == '__main__':
    unittest.main()