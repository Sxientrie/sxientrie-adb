from sxentrie.core.adb import DevConn
from sxentrie.ui.notifications import show_quick_connect, hide_quick_connect

def run_ui_mgr(action: str, adb: DevConn):
    if action == 'show':
        show_quick_connect(adb.is_connected())
    else:
        hide_quick_connect()