import logging
import os
import re
import shutil
import subprocess
import time
from collections import deque
try:
    import fcntl
except ImportError:
    fcntl = None
from datetime import datetime
from pathlib import Path
from typing import Optional
from sxentrie.core.validators import validate_ip, validate_port, validate_device_name
logger = logging.getLogger(__name__)
_IP_PORT_DEVICE_RE = re.compile('^(\\[[a-fA-F0-9:]+\\]|\\d{1,3}(?:\\.\\d{1,3}){3}):(\\d+)\\s+device$')
DEVICE_CHECK_WAIT_TIME = 5
_ADB_PAIR_TIMEOUT = 20
_ADB_CONNECT_TIMEOUT = 8

class DevConn:

    def __init__(self, path: str='adb'):
        self.path = path

    def _audit_log(self, action: str, address: str, outcome: str, details: str=''):
        if fcntl is None:
            return
        log_file = Path.home() / '.sxentrie_log'
        timestamp = datetime.now().isoformat()
        entry = f'[{timestamp}] ACTION={action} TARGET={address} OUTCOME={outcome} DETAILS={details}\n'
        try:
            fd = os.open(str(log_file), os.O_RDWR | os.O_CREAT, 384)
            with os.fdopen(fd, 'r+') as f:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX)
                    f.seek(0, 2)
                    file_size = f.tell()
                    if file_size > 1024 * 1024:
                        f.seek(0)
                        lines = deque(f, maxlen=500)
                        f.seek(0)
                        f.truncate()
                        f.writelines(lines)
                    f.seek(0, 2)
                    f.write(entry)
                    f.flush()
                finally:
                    fcntl.flock(f, fcntl.LOCK_UN)
        except OSError:
            pass

    def is_installed(self) -> bool:
        return shutil.which(self.path) is not None

    def is_proot_installed(self) -> bool:
        return shutil.which('proot') is not None

    def is_connected(self, target: Optional[str]=None) -> bool:
        if target:
            try:
                result = subprocess.run([self.path, '-s', target, 'get-state'], capture_output=True, text=True, timeout=DEVICE_CHECK_WAIT_TIME)
                return result.returncode == 0 and result.stdout.strip() == 'device'
            except (subprocess.TimeoutExpired, FileNotFoundError):
                return False
        try:
            result = subprocess.run([self.path, 'devices'], capture_output=True, text=True, check=True, timeout=DEVICE_CHECK_WAIT_TIME)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
            return False
        lines = result.stdout.strip().splitlines()
        for line in lines[1:]:
            match = _IP_PORT_DEVICE_RE.match(line.strip())
            if match:
                return True
        return False

    def pair(self, addr: str, port: int, code: str, name: str='Sxentrie') -> tuple[bool, str]:
        if not validate_ip(addr):
            return (False, f"Invalid IP address: '{addr}'")
        if not validate_port(port):
            return (False, f'Invalid port: {port}')
        if not validate_device_name(name):
            return (False, f"Invalid device name: '{name}'")
        if not re.match('^\\d{6}$', code):
            return (False, f"Invalid pairing code: '{code}' (must be exactly 6 digits)")
        if not self.is_proot_installed():
            self._audit_log('PAIR', f'{addr}:{port}', 'FAIL', 'proot not installed')
            return (False, 'proot not installed')
        address = f'{addr}:{port}'
        cmd = ['proot', '-i', f'{name}:{name}', self.path, 'pair', address, code]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=_ADB_PAIR_TIMEOUT)
            out = (result.stdout + result.stderr).strip()
            success = result.returncode == 0 and 'successfully paired' in out.lower()
            if success:
                self._audit_log('PAIR', address, 'SUCCESS')
                return (True, '')
            self._audit_log('PAIR', address, 'FAIL', out.replace('\n', ' '))
            return (False, out)
        except subprocess.TimeoutExpired:
            self._audit_log('PAIR', address, 'FAIL', 'timeout')
            return (False, 'ADB pair timed out')
        except FileNotFoundError:
            self._audit_log('PAIR', address, 'FAIL', 'adb not installed')
            return (False, 'ADB not installed')

    def connect(self, addr: str, port: int) -> tuple[bool, str]:
        if not validate_ip(addr):
            return (False, f"Invalid IP address: '{addr}'")
        if not validate_port(port):
            return (False, f'Invalid port: {port}')
        address = f'{addr}:{port}'
        try:
            result = subprocess.run([self.path, 'connect', address], capture_output=True, text=True, timeout=_ADB_CONNECT_TIMEOUT)
            out = (result.stdout + result.stderr).strip()
            if result.returncode != 0:
                self._audit_log('CONNECT', address, 'FAIL', out.replace('\n', ' '))
                return (False, out)
            out_lower = out.lower()
            connected_in_output = f'connected to {address}' in out_lower
            already_connected = f'already connected to {address}' in out_lower
            if connected_in_output or already_connected:
                for _ in range(20):
                    try:
                        state_result = subprocess.run([self.path, '-s', address, 'get-state'], capture_output=True, text=True, timeout=2)
                        if state_result.returncode == 0 and state_result.stdout.strip() == 'device':
                            self._audit_log('CONNECT', address, 'SUCCESS')
                            return (True, '')
                    except Exception:
                        pass
                    time.sleep(0.1)
                try:
                    subprocess.run([self.path, 'disconnect', address], capture_output=True, timeout=5)
                except subprocess.TimeoutExpired:
                    pass
                self._audit_log('CONNECT', address, 'FAIL', 'Device reported as offline or unauthorized')
                return (False, 'Device is offline or unauthorized. Keys may be mismatched. Try "sxentrie bootstrap" to re-pair.')
            self._audit_log('CONNECT', address, 'FAIL', out.replace('\n', ' '))
            return (False, out)
        except subprocess.TimeoutExpired:
            self._audit_log('CONNECT', address, 'FAIL', 'timeout')
            return (False, 'ADB connect timed out')
        except FileNotFoundError:
            self._audit_log('CONNECT', address, 'FAIL', 'adb not installed')
            return (False, 'ADB not installed')

    def disconnect(self, address: Optional[str]=None) -> tuple[bool, str]:
        cmd = [self.path, 'disconnect']
        if address:
            cmd.append(address)
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=_ADB_CONNECT_TIMEOUT)
            out = (result.stdout + result.stderr).strip()
            if result.returncode == 0:
                self._audit_log('DISCONNECT', address or 'ALL', 'SUCCESS')
                return (True, out)
            self._audit_log('DISCONNECT', address or 'ALL', 'FAIL', out.replace('\n', ' '))
            return (False, out)
        except subprocess.TimeoutExpired:
            self._audit_log('DISCONNECT', address or 'ALL', 'FAIL', 'timeout')
            return (False, 'ADB disconnect timed out')
        except FileNotFoundError:
            self._audit_log('DISCONNECT', address or 'ALL', 'FAIL', 'adb not installed')
            return (False, 'ADB not installed')

    def run_dev_cmd(self, *args: str, target: Optional[str]=None, capture: bool=False, timeout: Optional[int]=None) -> tuple[int, str]:
        cmd = [self.path]
        if target:
            cmd.extend(['-s', target])
        cmd.extend(['shell', *args])
        try:
            if capture:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
                return (result.returncode, (result.stdout + result.stderr).strip())
            else:
                result = subprocess.run(cmd, timeout=timeout)
                return (result.returncode, '')
        except FileNotFoundError:
            return (1, 'Error: ADB tools are not installed.')
        except subprocess.TimeoutExpired:
            return (1, 'Error: ADB command timed out.')