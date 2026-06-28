import json
import logging
import os
import subprocess
from typing import Optional
logger = logging.getLogger(__name__)

def get_temporary_folder() -> str:
    return os.environ.get('TMPDIR', '/data/data/com.termux/files/usr/tmp')

def check_wifi_conn() -> tuple[bool, Optional[str], Optional[str]]:
    try:
        result = subprocess.run(['termux-wifi-connectioninfo'], capture_output=True, text=True, timeout=5)
        if result.returncode != 0:
            return (False, None, None)
        data = json.loads(result.stdout)
        if data.get('supplicant_state') != 'COMPLETED':
            return (False, None, None)
        network_name = data.get('network_name') or data.get('ssid', '<unknown>')
        device_address = data.get('ip') or data.get('device_address', '<unknown>')
        return (True, network_name, device_address)
    except (FileNotFoundError, subprocess.TimeoutExpired, json.JSONDecodeError):
        logger.warning('Could not check Wi-Fi status')
    return (False, None, None)

def keep_device_awake() -> bool:
    try:
        subprocess.run(['termux-wake-lock'], check=False, timeout=5)
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False

def allow_device_to_sleep() -> None:
    try:
        subprocess.run(['termux-wake-unlock'], check=False, timeout=5)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

def open_wireless_dbg_settings():
    args = ['start', '-a', 'android.settings.APPLICATION_DEVELOPMENT_SETTINGS', '--es', ':settings:fragment_args_key', 'toggle_adb_wireless', '--ez', ':settings:show_fragment_args', 'true']
    try:
        res = subprocess.run(['termux-am'] + args, capture_output=True, check=False, timeout=5)
        if res.returncode != 0:
            subprocess.run(['am'] + args, capture_output=True, check=False, timeout=5)
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass

def get_clipboard_content() -> Optional[str]:
    try:
        result = subprocess.run(['termux-clipboard-get'], capture_output=True, text=True, timeout=2, check=False)
        if result.returncode == 0:
            return result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return None