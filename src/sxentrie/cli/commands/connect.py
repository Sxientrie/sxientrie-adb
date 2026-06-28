from typing import Optional
from sxentrie.core.adb import DevConn
from sxentrie.core.mdns import discover_conn_port
from sxentrie.core.profile import save_profile, load_profile
from sxentrie.ui.theme import print_success, print_detail, print_error
from sxentrie.core.validators import validate_ip, validate_port
from .ui_manager import run_ui_mgr

def run_connect(adb: DevConn, address: Optional[str]) -> bool:
    if not address:
        profile = load_profile()
        if not profile:
            print_error("Error: No saved profile found. Please run 'bootstrap' first.")
            return False
        dev_addr, port = profile
        ok, msg = adb.connect(dev_addr, port)
        if ok:
            run_ui_mgr('show', adb)
            print_success('Connection successful.')
            return True
        print_detail(f'Saved port {port} failed, scanning for new port...')
        new_port = discover_conn_port(dev_addr, timeout=5)
        if new_port:
            print_detail(f'Found new port: {new_port}')
            ok, msg = adb.connect(dev_addr, new_port)
            if ok:
                save_profile(dev_addr, new_port)
                run_ui_mgr('show', adb)
                print_success('Connection successful.')
                return True
        else:
            msg = 'Port scan found no active debugging service. Is Wireless Debugging still enabled?'
        print_error(f'Connection failed: {msg}')
        print_detail('Try: sxentrie bootstrap (to re-pair)')
        print_detail('  or: sxentrie connect <IP>:<port> (with the port from Wireless Debugging settings)')
        return False
    if ':' not in address:
        print_error('Error: Invalid address format. Use IP:port.')
        return False
    dev_addr, port_str = address.rsplit(':', 1)
    if not validate_ip(dev_addr):
        print_error(f"Error: Invalid IP address: '{dev_addr}'.")
        return False
    try:
        port = int(port_str)
        if not validate_port(port):
            print_error(f'Error: Invalid port: {port}.')
            return False
    except ValueError:
        print_error(f"Error: Invalid port format: '{port_str}'.")
        return False
    ok, msg = adb.connect(dev_addr, port)
    if ok:
        save_profile(dev_addr, port)
        run_ui_mgr('show', adb)
        print_success('Connection successful.')
        return True
    print_error(f'Connection failed: {msg}')
    print_detail('Try: sxentrie bootstrap (to re-pair)')
    print_detail('  or: sxentrie connect <IP>:<port> (with the port from Wireless Debugging settings)')
    return False