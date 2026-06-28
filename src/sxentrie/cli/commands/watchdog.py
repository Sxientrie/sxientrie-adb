import sys
import time
from sxentrie.core.adb import DevConn
from sxentrie.core.profile import load_profile
from sxentrie.cli.commands.connect import run_connect
from sxentrie.cli.commands.ui_manager import run_ui_mgr
from sxentrie.ui.theme import display_welcome_message, print_error, console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table

def generate_watchdog_panel(adb: DevConn, status: str, uptime_str: str, check_str: str, failures: int, target: str) -> Panel:
    table = Table.grid(padding=(0, 2))
    table.add_column(style='dim', justify='right')
    table.add_column()
    table.add_row('Status:', status)
    table.add_row('Device:', f'[bright]{target}[/bright]')
    table.add_row('Uptime:', f'[bright]{uptime_str}[/bright]')
    table.add_row('Check:', check_str)
    table.add_row('Alerts:', f'[fail]{failures} failures[/fail]' if failures > 0 else '[ok]0 failures[/ok]')
    return Panel(table, title='[accent]sxentrie connection watchdog[/accent]', border_style='border', expand=False, padding=(1, 2))

def run_watchdog(adb: DevConn, interval: int=60):
    display_welcome_message()
    profile = load_profile()
    if not profile:
        print_error("Error: No saved profile found. Please run 'sxentrie bootstrap' first to establish an initial connection.")
        sys.exit(1)
    target = f'{profile[0]}:{profile[1]}'
    run_ui_mgr('show', adb)
    consecutive_failures = 0
    total_failures = 0
    MAX_INTERVAL = 600
    start_time = time.time()
    status_text = '[ok]Connected[/ok]' if adb.is_connected(target) else '[fail]Disconnected[/fail]'
    check_text = 'Pending...'

    def get_uptime():
        elapsed = int(time.time() - start_time)
        h = elapsed // 3600
        m = elapsed % 3600 // 60
        s = elapsed % 60
        return f'{h:02d}:{m:02d}:{s:02d}'
    countdown = 0
    panel = generate_watchdog_panel(adb, status_text, get_uptime(), check_text, total_failures, target)
    try:
        with Live(panel, console=console, refresh_per_second=4) as live:
            while True:
                if countdown <= 0:
                    check_text = '[bright]Checking connection...[/bright]'
                    live.update(generate_watchdog_panel(adb, status_text, get_uptime(), check_text, total_failures, target))
                    is_ok = adb.is_connected(target)
                    if not is_ok:
                        status_text = '[fail]Disconnected[/fail]'
                        consecutive_failures += 1
                        total_failures += 1
                        backoff = min(interval * 2 ** (consecutive_failures - 1), MAX_INTERVAL)
                        run_ui_mgr('show', adb)
                        check_text = f'[accent]Reconnecting (attempt {consecutive_failures})...[/accent]'
                        live.update(generate_watchdog_panel(adb, status_text, get_uptime(), check_text, total_failures, target))
                        live.stop()
                        try:
                            reconnected = run_connect(adb, None)
                        finally:
                            live.start()
                        if reconnected:
                            consecutive_failures = 0
                            status_text = '[ok]Connected[/ok]'
                            run_ui_mgr('show', adb)
                            countdown = interval
                        else:
                            countdown = backoff
                    else:
                        consecutive_failures = 0
                        status_text = '[ok]Connected[/ok]'
                        countdown = interval
                if consecutive_failures > 0:
                    check_text = f'[dim]Next retry in {countdown}s[/dim]'
                else:
                    check_text = f'[dim]Healthy (next check in {countdown}s)[/dim]'
                live.update(generate_watchdog_panel(adb, status_text, get_uptime(), check_text, total_failures, target))
                time.sleep(1)
                countdown -= 1
    except KeyboardInterrupt:
        console.print('\n[dim]Watchdog stopped by user.[/dim]')