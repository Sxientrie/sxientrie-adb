from sxentrie.core.adb import DevConn
from sxentrie.core.profile import load_profile, save_profile
from sxentrie.core.mdns import scan_local_ports
from sxentrie.ui.theme import display_welcome_message, print_status, print_success, print_detail
from sxentrie.cli.commands.connect import run_connect
from sxentrie.cli.commands.bootstrap import run_bootstrap

def run_interactive_start(adb: DevConn):
    display_welcome_message()
    if adb.is_connected():
        print_success("Device connected. Run 'sxentrie shell' to start.")
        return
    profile = load_profile()
    if profile:
        print_status('Checking for local Wireless ADB service...')
        local_port = scan_local_ports('127.0.0.1')
        if local_port:
            print_detail(f'Detected active local port: {local_port}')
            print_detail('Connecting...')
            ok, msg = adb.connect('127.0.0.1', local_port)
            if ok:
                save_profile('127.0.0.1', local_port)
                print_success('Connection successful.')
                return
        print_status('Reconnecting to saved profile...')
        if not run_connect(adb, None):
            print_detail('Saved profile failed, starting fresh setup...')
            run_bootstrap(adb, 60, 'Sxentrie', False, show_banner=False)
    else:
        print_detail('No saved profile found. Starting setup...')
        run_bootstrap(adb, 60, 'Sxentrie', False, show_banner=False)