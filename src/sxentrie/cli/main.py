import argparse
import logging
import shutil
import sys
import os
import re
from importlib.metadata import version, PackageNotFoundError
from sxentrie.core.adb import DevConn
from sxentrie.cli.commands import run_bootstrap, run_connect, run_ui_mgr
from sxentrie.core.profile import load_profile, clear_profile
from sxentrie.ui.theme import print_error, print_success, print_status, console
try:
    __version__ = version('sxentrie')
except PackageNotFoundError:
    __version__ = '1.1.1'
_FLAG_TO_COMMAND = {'--disconnect': 'disconnect', '-d': 'disconnect', '--connect': 'connect', '-c': 'connect', '--bootstrap': 'bootstrap', '-b': 'bootstrap', '--status': 'status', '--watch': 'watch', '-w': 'watch', '--shell': 'shell', '-s': 'shell'}

def _rewrite_flag_shortcuts(argv: list[str]) -> list[str]:
    if not argv:
        return argv
    rewritten = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in _FLAG_TO_COMMAND:
            rewritten.append(_FLAG_TO_COMMAND[arg])
        elif arg.startswith('--') and '=' in arg:
            flag, _, value = arg.partition('=')
            if flag in _FLAG_TO_COMMAND:
                rewritten.append(_FLAG_TO_COMMAND[flag])
                if value:
                    rewritten.append(value)
            else:
                rewritten.append(arg)
        else:
            rewritten.append(arg)
        i += 1
    return rewritten

class RichArgumentParser(argparse.ArgumentParser):

    def print_help(self, file=None):
        from rich.table import Table
        console.print()
        console.print('  [accent]sxentrie[/accent] [dim]— wireless adb for termux[/dim]')
        console.print()
        console.print(f'  [dim]version {__version__}[/dim]')
        console.print()
        commands_table = Table.grid(padding=(0, 2))
        commands_table.add_column(width=2)
        commands_table.add_column(style='base')
        commands_table.add_column(style='dim')
        console.print('  [bright]Commands[/bright]')
        commands_table.add_row('', 'bootstrap, b', 'Pair + connect to a new device')
        commands_table.add_row('', 'connect, c', 'Reconnect to a paired device')
        commands_table.add_row('', 'disconnect, d', 'Drop the connection')
        commands_table.add_row('', 'shell, s', 'Run a command on the device')
        commands_table.add_row('', 'watch, w', 'Auto-reconnect if connection drops')
        commands_table.add_row('', 'status', 'Show current connection state')
        commands_table.add_row('', 'ui [show|hide]', 'Manage quick-connect notification')
        console.print(commands_table)
        console.print()
        options_table = Table.grid(padding=(0, 2))
        options_table.add_column(width=2)
        options_table.add_column(style='base')
        options_table.add_column(style='dim')
        console.print('  [bright]Options[/bright]')
        options_table.add_row('', '-v, --verbose', 'Show debug output')
        options_table.add_row('', '--name NAME', 'Custom device name for pairing')
        options_table.add_row('', '--timeout N', 'Discovery timeout in seconds (default: 60)')
        options_table.add_row('', '-h, --help', 'Show this help')
        options_table.add_row('', '--version', 'Show version')
        console.print(options_table)
        console.print()
        console.print('  [bright]Examples[/bright]')
        console.print('  [dim]  sxentrie                         [/dim][base]Auto-connect or bootstrap[/base]')
        console.print('  [dim]  sxentrie connect 192.168.1.5:5555[/dim][base]Connect to specific address[/base]')
        console.print('  [dim]  sxentrie shell getprop ro.build.version.release[/dim]')
        console.print('  [dim]  sxentrie -d                      [/dim][base]Quick disconnect[/base]')
        console.print()

    def print_usage(self, file=None):
        console.print('  [dim]usage:[/dim] [base]sxentrie[/base] [dim][command] [options][/dim]')
        console.print('  [dim]run[/dim] [base]sxentrie --help[/base] [dim]for available commands[/dim]')

    def error(self, message):
        if 'unrecognized arguments:' in message:
            bad_arg = message.split('unrecognized arguments:')[-1].strip()
            print_error(f'Unknown option: {bad_arg}')
            console.print('  [dim]run[/dim] [base]sxentrie --help[/base] [dim]for available commands[/dim]')
        else:
            print_error(message)
        sys.exit(2)

    def _print_message(self, message, file=None):
        if message:
            console.print(message, style='base')

def get_parser() -> argparse.ArgumentParser:
    parser = RichArgumentParser(prog='sxentrie', description='Wireless ADB automation for Termux.', formatter_class=argparse.RawDescriptionHelpFormatter, add_help=True)
    parser.add_argument('--version', action='version', version=f'sxentrie {__version__}')
    parser.add_argument('--verbose', '-v', action='store_true', help='Show debug output.')
    parser.add_argument('--name', default='Sxentrie', help='Custom device name for pairing.')
    subparsers = parser.add_subparsers(dest='command', metavar='<command>')
    bp = subparsers.add_parser('bootstrap', aliases=['b'], help='Pair + connect')
    bp.add_argument('--timeout', type=int, default=60, help='Discovery timeout (seconds).')
    bp.add_argument('--qr', action='store_true', help='Use QR code for pairing.')
    cp = subparsers.add_parser('connect', aliases=['c'], help='Reconnect to paired device')
    cp.add_argument('address', nargs='?', help='IP:port (uses saved profile if omitted).')
    dp = subparsers.add_parser('disconnect', aliases=['d'], help='Drop connection')
    dp.add_argument('address', nargs='?', help='IP:port to disconnect (all if omitted).')
    sp = subparsers.add_parser('shell', aliases=['s'], help='Run device command')
    sp.add_argument('cmd', nargs=argparse.REMAINDER, help='Command to run.')
    wp = subparsers.add_parser('watch', aliases=['w'], help='Auto-reconnect watchdog')
    wp.add_argument('--interval', type=int, default=60, help='Seconds between connection checks (default: 60).')
    subparsers.add_parser('status', help='Show connection state')
    up = subparsers.add_parser('ui', help='Manage notification')
    up.add_argument('action', choices=['show', 'hide'], default='show', nargs='?')
    return parser
_ALIAS_MAP = {'b': 'bootstrap', 'c': 'connect', 'd': 'disconnect', 's': 'shell', 'w': 'watch'}

def main():
    sys.argv[1:] = _rewrite_flag_shortcuts(sys.argv[1:])
    parser = get_parser()
    args = parser.parse_args()
    log_level = logging.DEBUG if args.verbose else logging.WARNING
    logging.basicConfig(level=log_level, format='%(name)s [%(levelname)s] %(message)s', stream=sys.stderr)
    command = _ALIAS_MAP.get(args.command, args.command)
    if command is None:
        command = 'interactive'
    adb = DevConn()
    if command == 'interactive':
        from sxentrie.cli.commands import run_interactive_start
        run_interactive_start(adb)
        sys.exit(0)
    if command == 'status':
        profile = load_profile()
        if adb.is_connected():
            if profile:
                addr, port = profile
                print_success(f'Connected to {addr}:{port}')
            else:
                print_success('Connected (no saved profile).')
        elif profile:
            addr, port = profile
            print_status(f'Not connected. Last profile: {addr}:{port}')
        else:
            print_status('Not connected. No saved profile.')
        sys.exit(0)
    if command == 'shell':
        if not adb.is_installed():
            print_error('ADB tools are not installed.')
            sys.exit(1)
        target = None
        target_args = []
        profile = load_profile()
        if profile:
            device_address, port = profile
            target = f'{device_address}:{port}'
            target_args = ['-s', target]
        if not args.cmd:
            try:
                os.execvp('adb', ['adb', *target_args, 'shell'])
            except OSError as e:
                print_error(f'Failed to launch interactive shell: {e}')
                sys.exit(1)
        else:
            rc, output = adb.run_dev_cmd(*args.cmd, target=target, capture=True, timeout=60)
            if output:
                print(output)
            sys.exit(rc)
    if not adb.is_installed():
        print_error('ADB tools are not installed.')
        sys.exit(1)
    if command == 'bootstrap':
        if not re.fullmatch('[A-Za-z0-9_-]{1,32}', args.name):
            print_error('--name must be alphanumeric (plus _ or -), 1–32 characters.')
            sys.exit(1)
        run_bootstrap(adb, discovery_timeout=args.timeout, name=args.name, use_qr=getattr(args, 'qr', False))
    elif command == 'connect':
        run_connect(adb, args.address)
    elif command == 'watch':
        from sxentrie.cli.commands import run_watchdog
        run_watchdog(adb, interval=getattr(args, 'interval', 60))
    elif command == 'disconnect':
        addr = args.address
        if addr:
            if ':' not in addr:
                print_error('Invalid address format. Use IP:port.')
                sys.exit(1)
            dev_addr, port_str = addr.rsplit(':', 1)
            from sxentrie.core.validators import validate_ip, validate_port
            if not validate_ip(dev_addr) or not port_str.isdigit() or (not validate_port(int(port_str))):
                print_error('Invalid address format. Use IP:port.')
                sys.exit(1)
        ok, msg = adb.disconnect(addr)
        if ok:
            print_success('Disconnected.')
            if not addr:
                clear_profile()
        else:
            print_error(f'Disconnect failed: {msg}')
        run_ui_mgr('show', adb)
    elif command == 'ui':
        run_ui_mgr(args.action, adb)