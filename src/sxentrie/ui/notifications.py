import logging
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Optional, Callable
from sxentrie.core.system import get_temporary_folder
logger = logging.getLogger(__name__)
_PAIRING_ID = 'sxentrie-pairing'
_PORT_ID = 'sxentrie-port'
_QUICK_CONNECT_ID = 'sxentrie-quick-connect'
_CHANNEL_ID = 'sxentrie-automation'

def _ensure_channel():
    try:
        subprocess.run(['termux-notification-channel', _CHANNEL_ID, 'Sxentrie ADB Automation'], check=False, timeout=5, capture_output=True)
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass

def hide_quick_connect() -> None:
    try:
        subprocess.run(['termux-notification-remove', _QUICK_CONNECT_ID], check=False, timeout=5)
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass

def show_quick_connect(is_connected: bool=True) -> None:
    _ensure_channel()
    title = 'Sxentrie: Connected' if is_connected else 'Sxentrie: Ready to Connect'
    content = 'Wireless ADB bridge is active' if is_connected else 'Tap to establish wireless connection'
    btn_text = 'DISCONNECT' if is_connected else 'BOOTSTRAP'
    sxentrie_path = shutil.which('sxentrie') or 'sxentrie'
    btn_action = f'"{sxentrie_path}" disconnect' if is_connected else f'"{sxentrie_path}" bootstrap'
    try:
        subprocess.run(['termux-notification', '--id', _QUICK_CONNECT_ID, '--channel', _CHANNEL_ID, '--title', title, '--content', content, '--priority', 'default', '--icon', 'settings_remote', '--ongoing', '--button1', btn_text, '--button1-action', btn_action], check=False, capture_output=True, timeout=10)
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass

def ask_user_for_pair_code(timeout: int=60, check_callback: Optional[Callable[[], Optional[str]]]=None) -> tuple[Optional[str], Optional[str]]:
    _ensure_channel()
    reply_file = Path(get_temporary_folder()) / f'sx_pair_{uuid.uuid4().hex}'
    reply_file.touch(mode=384, exist_ok=True)
    action_cmd = f"printf '%s' \"$REPLY\" > \"{reply_file}\""
    try:
        try:
            notif_result = subprocess.run(['termux-notification', '--id', _PAIRING_ID, '--channel', _CHANNEL_ID, '--title', 'Sxentrie: Authentication Required', '--content', 'Enter pairing code in the notification reply', '--priority', 'high', '--icon', 'vpn_key', '--button1', 'ENTER CODE', '--button1-action', action_cmd, '--vibrate', '250,100,250', '--led-color', 'cc5a2e', '--sound'], check=False, capture_output=True)
            if notif_result.returncode != 0:
                return (None, 'Failed to display notification. Is Termux:API installed?')
        except (FileNotFoundError, OSError):
            return (None, 'Failed to display notification. Is Termux:API installed?')
        start_time = time.time()
        while time.time() - start_time < timeout:
            if check_callback:
                external_code = check_callback()
                if external_code:
                    return (external_code, None)
            try:
                content = reply_file.read_text()[:256]
                reply_file.unlink(missing_ok=True)
                code = content.strip()
                if code:
                    clean_code = re.sub('\\D', '', code)
                    if len(clean_code) == 6:
                        return (clean_code, None)
                    else:
                        try:
                            subprocess.run(['termux-notification', '--id', _PAIRING_ID, '--channel', _CHANNEL_ID, '--title', 'Sxentrie: Invalid Pair Code', '--content', 'Code must be 6 digits. Enter code again.', '--priority', 'high', '--icon', 'vpn_key', '--button1', 'ENTER CODE', '--button1-action', action_cmd, '--vibrate', '250,100', '--led-color', 'cc5a2e'], check=False, capture_output=True, timeout=10)
                        except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
                            pass
            except FileNotFoundError:
                pass
            time.sleep(0.5)
    finally:
        try:
            subprocess.run(['termux-notification-remove', _PAIRING_ID], check=False, timeout=5)
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
            pass
        reply_file.unlink(missing_ok=True)
    return (None, 'Pairing authentication timed out.')

def prompt_for_conn_port(timeout: int=60) -> tuple[Optional[int], Optional[str]]:
    _ensure_channel()
    reply_file = Path(get_temporary_folder()) / f'sx_port_{uuid.uuid4().hex}'
    reply_file.touch(mode=384, exist_ok=True)
    action_cmd = f"printf '%s' \"$REPLY\" > \"{reply_file}\""
    try:
        try:
            subprocess.run(['termux-notification', '--id', _PORT_ID, '--channel', _CHANNEL_ID, '--title', 'Sxentrie: Connection Port', '--content', 'Enter the port number in the notification reply', '--priority', 'high', '--icon', 'router', '--button1', 'ENTER PORT', '--button1-action', action_cmd], check=False, timeout=10)
        except (FileNotFoundError, OSError):
            return (None, 'Failed to display notification. Is Termux:API installed?')
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                content = reply_file.read_text()[:64]
                reply_file.unlink(missing_ok=True)
                port_str = content.strip()
                if port_str:
                    if port_str.isdigit():
                        port = int(port_str)
                        if 1 <= port <= 65535:
                            return (port, None)
                    try:
                        subprocess.run(['termux-notification', '--id', _PORT_ID, '--channel', _CHANNEL_ID, '--title', 'Sxentrie: Invalid Port', '--content', 'Port must be 1-65535. Enter port again.', '--priority', 'high', '--icon', 'router', '--button1', 'ENTER PORT', '--button1-action', action_cmd], check=False, timeout=10)
                    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
                        pass
            except FileNotFoundError:
                pass
            time.sleep(0.5)
    finally:
        try:
            subprocess.run(['termux-notification-remove', _PORT_ID], check=False, timeout=5)
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
            pass
        reply_file.unlink(missing_ok=True)
    return (None, 'Connection port prompt timed out.')