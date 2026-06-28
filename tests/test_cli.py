import unittest

class TestGetParser(unittest.TestCase):

    def setUp(self):
        from sxentrie.cli.main import get_parser
        self.parser = get_parser()

    def test_bootstrap_command(self):
        args = self.parser.parse_args(['bootstrap'])
        self.assertEqual(args.command, 'bootstrap')

    def test_bootstrap_alias(self):
        args = self.parser.parse_args(['b'])
        self.assertEqual(args.command, 'b')

    def test_bootstrap_with_timeout(self):
        args = self.parser.parse_args(['bootstrap', '--timeout', '120'])
        self.assertEqual(args.timeout, 120)

    def test_connect_command_no_address(self):
        args = self.parser.parse_args(['connect'])
        self.assertEqual(args.command, 'connect')
        self.assertIsNone(args.address)

    def test_connect_alias(self):
        args = self.parser.parse_args(['c'])
        self.assertEqual(args.command, 'c')

    def test_connect_command_with_address(self):
        args = self.parser.parse_args(['connect', '192.168.1.5:5555'])
        self.assertEqual(args.address, '192.168.1.5:5555')

    def test_disconnect_command(self):
        args = self.parser.parse_args(['disconnect'])
        self.assertEqual(args.command, 'disconnect')

    def test_disconnect_alias(self):
        args = self.parser.parse_args(['d'])
        self.assertEqual(args.command, 'd')

    def test_shell_command(self):
        args = self.parser.parse_args(['shell', 'whoami'])
        self.assertEqual(args.command, 'shell')
        self.assertEqual(args.cmd, ['whoami'])

    def test_shell_alias(self):
        args = self.parser.parse_args(['s', 'whoami'])
        self.assertEqual(args.command, 's')

    def test_shell_command_empty(self):
        args = self.parser.parse_args(['shell'])
        self.assertEqual(args.command, 'shell')
        self.assertEqual(args.cmd, [])

    def test_watch_command(self):
        args = self.parser.parse_args(['watch'])
        self.assertEqual(args.command, 'watch')

    def test_watch_alias(self):
        args = self.parser.parse_args(['w'])
        self.assertEqual(args.command, 'w')

    def test_status_command(self):
        args = self.parser.parse_args(['status'])
        self.assertEqual(args.command, 'status')

    def test_ui_show(self):
        args = self.parser.parse_args(['ui', 'show'])
        self.assertEqual(args.command, 'ui')
        self.assertEqual(args.action, 'show')

    def test_ui_hide(self):
        args = self.parser.parse_args(['ui', 'hide'])
        self.assertEqual(args.action, 'hide')

    def test_verbose_flag(self):
        args = self.parser.parse_args(['--verbose', 'bootstrap'])
        self.assertTrue(args.verbose)

    def test_custom_name(self):
        args = self.parser.parse_args(['--name', 'MyDevice', 'bootstrap'])
        self.assertEqual(args.name, 'MyDevice')

    def test_default_name(self):
        args = self.parser.parse_args(['bootstrap'])
        self.assertEqual(args.name, 'Sxentrie')

    def test_no_command_defaults_to_none(self):
        args = self.parser.parse_args([])
        self.assertIsNone(args.command)

class TestFlagShortcuts(unittest.TestCase):

    def setUp(self):
        from sxentrie.cli.main import _rewrite_flag_shortcuts
        self.rewrite = _rewrite_flag_shortcuts

    def test_disconnect_flag(self):
        self.assertEqual(self.rewrite(['--disconnect']), ['disconnect'])

    def test_disconnect_short(self):
        self.assertEqual(self.rewrite(['-d']), ['disconnect'])

    def test_connect_flag(self):
        self.assertEqual(self.rewrite(['--connect']), ['connect'])

    def test_connect_short(self):
        self.assertEqual(self.rewrite(['-c']), ['connect'])

    def test_connect_with_address(self):
        self.assertEqual(self.rewrite(['--connect', '192.168.1.5:5555']), ['connect', '192.168.1.5:5555'])

    def test_bootstrap_flag(self):
        self.assertEqual(self.rewrite(['--bootstrap']), ['bootstrap'])

    def test_bootstrap_short(self):
        self.assertEqual(self.rewrite(['-b']), ['bootstrap'])

    def test_status_flag(self):
        self.assertEqual(self.rewrite(['--status']), ['status'])

    def test_shell_short(self):
        self.assertEqual(self.rewrite(['-s']), ['shell'])

    def test_watch_flag(self):
        self.assertEqual(self.rewrite(['--watch']), ['watch'])

    def test_watch_short(self):
        self.assertEqual(self.rewrite(['-w']), ['watch'])

    def test_shell_flag(self):
        self.assertEqual(self.rewrite(['--shell']), ['shell'])

    def test_flag_equals_value(self):
        self.assertEqual(self.rewrite(['--connect=192.168.1.5:5555']), ['connect', '192.168.1.5:5555'])

    def test_passthrough_unknown(self):
        self.assertEqual(self.rewrite(['--verbose', 'bootstrap']), ['--verbose', 'bootstrap'])

    def test_empty_args(self):
        self.assertEqual(self.rewrite([]), [])

    def test_mixed_flags_and_commands(self):
        self.assertEqual(self.rewrite(['--verbose', '--disconnect']), ['--verbose', 'disconnect'])
if __name__ == '__main__':
    unittest.main()