import re
import time
import threading
import subprocess
import logging
import shutil
from typing import Optional
logger = logging.getLogger(__name__)
from sxentrie.core.adb import DevConn
from sxentrie.core.mdns import discover_ports, discover_conn_port
from sxentrie.core.system import check_wifi_conn, keep_device_awake, allow_device_to_sleep, open_wireless_dbg_settings, get_clipboard_content
from sxentrie.core.logcat import find_pair_code_in_logs
from sxentrie.ui.notifications import ask_user_for_pair_code, prompt_for_conn_port
from sxentrie.ui.theme import display_welcome_message, display_process_step, print_status, print_detail, print_instruction, print_success, print_error, console
from sxentrie.core.profile import save_profile
from sxentrie.cli.commands.ui_manager import run_ui_mgr
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
_POST_PAIR_GRACE_PERIOD = 2.0

def _wait_for_qr_code(timeout: int) -> tuple[Optional[str], Optional[str]]:
    print_status('Waiting for QR code payload in clipboard...')
    start_time = time.time()
    initial_clip = get_clipboard_content()
    code = None
    err = None
    while time.time() - start_time < timeout:
        clip = get_clipboard_content()
        if clip and clip != initial_clip and ('WIFI:T:ADB;' in clip):
            match = re.search('P:([^;]+)', clip)
            if match:
                code = match.group(1)
                break
        time.sleep(0.5)
    if not code:
        err = 'Timed out waiting for QR code in clipboard.'
    return (code, err)

def _get_pairing_code(use_qr: bool, timeout: int, seen_codes: set) -> tuple[Optional[str], Optional[str]]:
    if use_qr:
        return _wait_for_qr_code(timeout)
    try:
        code = find_pair_code_in_logs(timeout=0, seen_codes=seen_codes)
        if code:
            print_detail('Pairing code extracted from system logs.')
            return (code, None)
    except PermissionError:
        print_error('Missing READ_LOGS permission. Cannot auto-detect pairing code.')
        print_instruction('To enable auto-detection, run:\npm grant com.termux android.permission.READ_LOGS')
    found_auto_code = [None]

    def monitor_logs():
        try:
            found_auto_code[0] = find_pair_code_in_logs(timeout=timeout - 5 if timeout > 10 else timeout, seen_codes=seen_codes)
        except PermissionError:
            pass
    monitor_thread = threading.Thread(target=monitor_logs, daemon=True)
    monitor_thread.start()

    initial_clip = get_clipboard_content()

    def check_external() -> Optional[str]:
        if found_auto_code[0]:
            return found_auto_code[0]
        clip = get_clipboard_content()
        if clip and clip != initial_clip:
            clean = re.sub('\\D', '', clip)
            if len(clean) == 6 and clean not in seen_codes:
                return clean
        return None

    code, err = ask_user_for_pair_code(timeout=timeout, check_callback=check_external)
    if code:
        if code == found_auto_code[0]:
            print_detail('Pairing code extracted from system logs.')
        return (code, None)
    return (None, err)

def try_to_pair_dev(adb: DevConn, addr: str, port: int, timeout: int, name: str, use_qr: bool=False) -> bool:
    if use_qr:
        print_instruction("Settings app should be open.\n1. Tap 'Wireless Debugging'\n2. Tap 'Pair device with QR code'\n3. Use a QR scanner app to scan it and copy to clipboard.")
    else:
        print_instruction("Settings app should be open.\n1. Tap 'Wireless Debugging' (Highlighted)\n2. Tap 'Pair device with pairing code'")
    max_retries = 3
    seen_codes = set()
    for attempt in range(max_retries):
        code, err = _get_pairing_code(use_qr, timeout, seen_codes)
        if err:
            print_error(err)
            return False
        if not code or (not use_qr and (not re.fullmatch('\\d{6}', code))):
            print_error(f"Error: '{code or 'None'}' is not a valid pairing code.")
            if attempt < max_retries - 1:
                print_status('Please try again.')
                continue
            return False
        ok, msg = adb.pair(addr, port, code, name)
        if ok:
            print_detail('Paired.')
            return True
        seen_codes.add(code)
        if attempt < max_retries - 1:
            print_detail(f'Attempt {attempt + 1}/{max_retries} failed, retrying...')
        else:
            print_error(f'Pairing failed: {msg}')
            return False
    return False

def try_to_connect_dev(adb: DevConn, addr: str, port: int, timeout: int) -> bool:
    ok, msg = adb.connect(addr, port)
    if not ok:
        print_detail('Retrying with fresh network scan...')
        new_port = discover_conn_port(addr, timeout=5)
        if new_port and new_port != port:
            print_detail(f'Found new port: {new_port}')
            ok, msg = adb.connect(addr, new_port)
            port = new_port
    if not ok:
        print_detail('Prompting for manual port entry...')
        new_port, err = prompt_for_conn_port(timeout=timeout)
        if new_port:
            ok, msg = adb.connect(addr, new_port)
            port = new_port
    if ok:
        save_profile(addr, port)
        return True
    print_error(f'Connection failed: {msg}')
    return False


def _discover_dev_with_ui(timeout: int):
    result_holder = [None]

    def _discover():
        result_holder[0] = discover_ports(timeout, print_err=print_error, print_status=print_status)
    t = threading.Thread(target=_discover)
    t.start()
    elapsed = 0
    with Progress(SpinnerColumn(spinner_name='dots', style='accent'), TextColumn('[bright]{task.description}[/bright]'), BarColumn(bar_width=20, style='border', complete_style='accent'), TextColumn('[dim]({task.completed}s / {task.total}s)[/dim]'), console=console, transient=True) as progress:
        task = progress.add_task('Listening for device signal...', total=timeout)
        while t.is_alive() and elapsed < timeout:
            t.join(timeout=1)
            elapsed += 1
            progress.update(task, completed=elapsed)
    return result_holder[0]

def _handle_conn_post_discovery(adb: DevConn, res: dict) -> bool:
    if res['conn_port']:
        print_status(f"Found device at {res['dev_addr']}:{res['conn_port']}")
        ok, msg = adb.connect(res['dev_addr'], res['conn_port'])
        if ok:
            save_profile(res['dev_addr'], res['conn_port'])
            run_ui_mgr('show', adb)
            print_success('Setup complete. Device connected.')
            return True
        else:
            print_detail('Cached session expired, proceeding to pairing...')
    return False

def _handle_pairing_and_conn(adb: DevConn, res: dict, timeout: int, name: str, use_qr: bool) -> None:
    if not res['pair_port']:
        print_error('Error: Could not find the pairing service for this device.')
        return
    display_process_step(f"Pairing with {res['dev_addr']}:{res['pair_port']}...")
    if not try_to_pair_dev(adb, res['dev_addr'], res['pair_port'], timeout, name, use_qr=use_qr):
        return
    conn_port = res['conn_port']
    if not conn_port:
        print_detail('Waiting for connection port broadcast...')
        time.sleep(_POST_PAIR_GRACE_PERIOD)
        conn_port = discover_conn_port(res['dev_addr'], timeout=5)
    if not conn_port:
        conn_port, err = prompt_for_conn_port(timeout=timeout)
        if err or not conn_port:
            print_error('Paired, but could not determine connection port.')
            return
    if try_to_connect_dev(adb, res['dev_addr'], conn_port, timeout):
        run_ui_mgr('show', adb)
        try:
            rc, _ = adb.run_dev_cmd('pm', 'grant', 'com.termux', 'android.permission.READ_LOGS', target=f"{res['dev_addr']}:{conn_port}", timeout=5)
            if rc == 0:
                logger.info('Auto-granted READ_LOGS permission to com.termux for automated pairing detection.')
                print_detail('Granted READ_LOGS permission for auto-pairing.')
            else:
                logger.warning(f'Failed to grant READ_LOGS permission (exit code: {rc})')
        except Exception as e:
            logger.warning(f'Failed to grant READ_LOGS permission: {e}', exc_info=True)
        print_success('Setup complete. Device connected.')
        try:
            subprocess.run(['termux-toast', 'ADB connected'], check=False, timeout=5)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
    else:
        print_error('Paired, but could not connect.')

def run_bootstrap(adb: DevConn, discovery_timeout: int=60, name: str='Sxentrie', use_qr: bool=False, show_banner: bool=True):
    if show_banner:
        display_welcome_message()
    display_process_step('Starting setup...')
    if not shutil.which('termux-notification') or not shutil.which('termux-wifi-connectioninfo'):
        print_error('Error: Termux:API dependencies are not installed.')
        print_instruction("To install Termux:API support, please:\n  1. Run: pkg install termux-api\n  2. Download and install the companion 'Termux:API' app from F-Droid.")
        return
    is_wifi_ok, net_name, dev_addr = check_wifi_conn()
    if not is_wifi_ok:
        print_error('Not connected to Wi-Fi. Wireless ADB requires a Wi-Fi connection.')
        return
    elif net_name in ('<unknown>', '<unknown network_name>', '<unknown ssid>'):
        print_status(f'Connected to Wi-Fi (IP: {dev_addr})')
    else:
        print_status(f'Connected to Wi-Fi: {net_name} (IP: {dev_addr})')
    if not adb.is_proot_installed():
        print_error("Error: 'proot' is required for pairing but not found. Please install it.")
        return
    if adb.is_connected():
        print_success('Device is already connected.')
        return
    keep_device_awake()
    try:
        open_wireless_dbg_settings()
        res = _discover_dev_with_ui(discovery_timeout)
        if res is None:
            print_error('Error: Could not find the device.')
            print_status("Make sure Wireless Debugging is on and you tapped 'Pair device'.")
            return
        if _handle_conn_post_discovery(adb, res):
            return
        _handle_pairing_and_conn(adb, res, discovery_timeout, name, use_qr)
    finally:
        allow_device_to_sleep()