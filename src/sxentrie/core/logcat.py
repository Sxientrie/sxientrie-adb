import subprocess
import re
import logging
import select
import time
from typing import Optional
import os
logger = logging.getLogger(__name__)
_LOG_PATTERN = re.compile('updateUIPairCode:\\s*(\\d{6})')

def find_pair_code_in_logs(timeout: int=10, seen_codes: Optional[set[str]]=None) -> Optional[str]:
    try:
        result = subprocess.run(['logcat', '-d', '-t', '200', '-e', 'updateUIPairCode:'], capture_output=True, text=True, timeout=5)
        if result.stderr and ('Permission denied' in result.stderr or 'failed to read' in result.stderr):
            raise PermissionError('READ_LOGS permission denied')
        if result.returncode == 0 and result.stdout:
            for line in reversed(result.stdout.splitlines()):
                match = _LOG_PATTERN.search(line)
                if match:
                    code = match.group(1)
                    if not seen_codes or code not in seen_codes:
                        return code
    except (subprocess.SubprocessError, FileNotFoundError):
        pass
    if timeout <= 0:
        return None
    try:
        process = subprocess.Popen(['logcat', '-T', '1', '-e', 'updateUIPairCode:'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            try:
                os.set_blocking(process.stdout.fileno(), False)
                os.set_blocking(process.stderr.fileno(), False)
            except OSError:
                process.kill()
                process.communicate()
                return None
            start_time = time.time()
            buffer = ''
            while time.time() - start_time < timeout:
                err = process.stderr.read(4096)
                if err and (b'Permission denied' in err or b'failed to read' in err):
                    raise PermissionError('READ_LOGS permission denied')
                readable, _, _ = select.select([process.stdout], [], [], 0.5)
                if readable:
                    chunk = process.stdout.read(4096)
                    if not chunk:
                        break
                    buffer += chunk.decode('utf-8', errors='replace')
                    while '\n' in buffer:
                        line, buffer = buffer.split('\n', 1)
                        line = line.rstrip()
                        match = _LOG_PATTERN.search(line)
                        if match:
                            code = match.group(1)
                            if seen_codes and code in seen_codes:
                                continue
                            return code
        finally:
            process.kill()
            process.communicate()
    except FileNotFoundError:
        return None
    except PermissionError:
        raise
    return None