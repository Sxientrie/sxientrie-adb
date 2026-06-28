import ipaddress
import re

def validate_ip(ip: str) -> bool:
    if ip.startswith('[') and ip.endswith(']'):
        ip = ip[1:-1]
    try:
        ipaddress.ip_address(ip)
        return True
    except ValueError:
        return False

def validate_port(port: int) -> bool:
    return 1 <= port <= 65535

def validate_device_name(name: str) -> bool:
    return bool(re.fullmatch('[A-Za-z0-9_-]{1,32}', name))