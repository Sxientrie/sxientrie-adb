import json
import os
import uuid
import logging
from pathlib import Path
from typing import Optional
logger = logging.getLogger(__name__)

def _load_raw_profile() -> dict:
    profile_path = Path.home() / '.sxentrie_profile'
    if not profile_path.exists():
        return {}
    try:
        with open(profile_path, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}

def _save_raw_profile(data: dict):
    profile_path = Path.home() / '.sxentrie_profile'
    tmp = None
    try:
        tmp = profile_path.parent / f'.sxentrie_profile.tmp.{uuid.uuid4().hex}'
        fd = os.open(str(tmp), os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f)
        os.replace(tmp, profile_path)
    except OSError as e:
        logger.warning('Failed to save profile: %s', e)
        if tmp is not None:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

def save_profile(device_address: str, port: int):
    data = _load_raw_profile()
    data['device_address'] = device_address
    data['port'] = port
    _save_raw_profile(data)

def load_profile() -> Optional[tuple[str, int]]:
    data = _load_raw_profile()
    if 'device_address' in data and 'port' in data:
        return (data['device_address'], data['port'])
    return None

def clear_profile():
    data = _load_raw_profile()
    data.pop('device_address', None)
    data.pop('port', None)
    _save_raw_profile(data)