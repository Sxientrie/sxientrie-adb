import asyncio
import logging
from typing import Optional, Callable, TypedDict, Any
from sxentrie.core.validators import validate_ip, validate_port
logger = logging.getLogger(__name__)
import importlib.util

class DevicePorts(TypedDict):
    dev_addr: Optional[str]
    pair_port: Optional[int]
    conn_port: Optional[int]
_ZEROCONF_AVAILABLE = importlib.util.find_spec('zeroconf') is not None
WAIT_TIME_AFTER_FINDING_DEVICE = 0.2

def discover_ports(timeout: int=60, print_err: Callable[[str], None]=print, print_status: Callable[[str], None]=print) -> Optional[DevicePorts]:
    if not _ZEROCONF_AVAILABLE:
        logger.warning('zeroconf not installed — falling back to manual entry')
        return _fallback_manual(print_err, print_status)
    try:
        return asyncio.run(search_net_for_dev(timeout))
    except Exception as exc:
        logger.error('mDNS discovery failed: %s', exc)
        return None

async def search_net_for_dev(timeout: int) -> Optional[DevicePorts]:
    from zeroconf import ServiceStateChange
    from zeroconf.asyncio import AsyncServiceBrowser, AsyncZeroconf
    res: DevicePorts = {'dev_addr': None, 'pair_port': None, 'conn_port': None}
    found_event = asyncio.Event()
    res_lock = asyncio.Lock()
    loop = asyncio.get_running_loop()
    pending: set[asyncio.Task] = set()
    net_scanner = AsyncZeroconf()

    def on_change(zeroconf: Any, service_type: str, name: str, state_change: Any) -> None:
        if state_change is not ServiceStateChange.Added:
            return
        coro = get_dev_net_details(zeroconf, service_type, name, res, found_event, loop, res_lock)

        def _track() -> None:
            task = loop.create_task(coro)
            pending.add(task)
            task.add_done_callback(pending.discard)
        loop.call_soon_threadsafe(_track)
    services = ['_adb-tls-pairing._tcp.local.', '_adb-tls-connect._tcp.local.']
    browser = AsyncServiceBrowser(net_scanner.zeroconf, services, handlers=[on_change])
    try:
        await asyncio.wait_for(found_event.wait(), timeout=timeout)
    except asyncio.TimeoutError:
        pass
    finally:
        await browser.async_cancel()
        if pending:
            done, pending = await asyncio.wait(pending, timeout=2.0, return_when=asyncio.ALL_COMPLETED)
            if pending:
                for task in pending:
                    task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)
        await net_scanner.async_close()
    if res['dev_addr'] and (res['pair_port'] or res['conn_port']):
        return res
    return None

async def get_dev_net_details(zeroconf: Any, svc_type: str, name: str, res: DevicePorts, found_event: asyncio.Event, loop: Any, res_lock: asyncio.Lock) -> None:
    from zeroconf.asyncio import AsyncServiceInfo
    info = AsyncServiceInfo(svc_type, name)
    for attempt in range(3):
        try:
            await info.async_request(zeroconf, 3000)
            if info.parsed_scoped_addresses():
                break
        except asyncio.CancelledError:
            raise
        except Exception:
            if attempt == 2:
                return
            await asyncio.sleep(0.5)
    addresses = info.parsed_scoped_addresses()
    addr = next((a for a in addresses if ':' not in a), addresses[0] if addresses else None)
    if addr is None:
        return
    fmt_ip = f'[{addr}]' if ':' in addr else addr
    async with res_lock:
        if '_adb-tls-pairing' in svc_type:
            res['dev_addr'] = fmt_ip
            res['pair_port'] = info.port
            if res.get('conn_port'):
                found_event.set()
            else:
                loop.call_later(WAIT_TIME_AFTER_FINDING_DEVICE, found_event.set)
        elif '_adb-tls-connect' in svc_type:
            res['dev_addr'] = res['dev_addr'] or fmt_ip
            res['conn_port'] = info.port
            if res.get('pair_port'):
                found_event.set()
            else:
                loop.call_later(WAIT_TIME_AFTER_FINDING_DEVICE, found_event.set)

def _scan_port_sync(host: str, port: int) -> Optional[int]:
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.005)
            if s.connect_ex((host, port)) == 0:
                return port
    except Exception:
        pass
    return None

def scan_local_ports(host: str='127.0.0.1') -> Optional[int]:
    import asyncio

    async def _check_port(p):
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(host, p), timeout=0.03)
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            return p
        except Exception:
            return None

    async def _scan():
        port_range = list(range(37000, 47001))
        batch_size = 100
        for i in range(0, len(port_range), batch_size):
            batch = port_range[i:i + batch_size]
            tasks = [_check_port(p) for p in batch]
            for coro in asyncio.as_completed(tasks):
                res = await coro
                if res is not None:
                    return res
        return None
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import concurrent.futures
        port_range = range(37000, 47001)
        batch_size = 100
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=50)
        try:
            for i in range(0, len(port_range), batch_size):
                batch = port_range[i:i + batch_size]
                futures = {executor.submit(_scan_port_sync, host, p) for p in batch}
                for future in concurrent.futures.as_completed(futures):
                    res = future.result()
                    if res is not None:
                        return res
        finally:
            executor.shutdown(wait=False, cancel_futures=True)
        return None
    try:
        return asyncio.run(_scan())
    except Exception:
        return None

def discover_conn_port(addr: str, timeout: int=5) -> Optional[int]:
    p = scan_local_ports(addr)
    if p:
        return p
    try:
        res = asyncio.run(_async_discover_conn_only(addr, timeout))
        if res and res.get('conn_port'):
            return res.get('conn_port')
    except Exception:
        pass
    return None

async def _async_discover_conn_only(ip: str, timeout: int) -> Optional[dict]:
    from zeroconf import ServiceStateChange
    from zeroconf.asyncio import AsyncServiceBrowser, AsyncServiceInfo, AsyncZeroconf
    res = {'dev_addr': ip, 'conn_port': None}
    found_event = asyncio.Event()
    res_lock = asyncio.Lock()
    loop = asyncio.get_running_loop()
    pending: set[asyncio.Task] = set()
    net_scanner = AsyncZeroconf()

    def on_change(zeroconf: Any, service_type: str, name: str, state_change: Any) -> None:
        if state_change != ServiceStateChange.Added:
            return

        async def _fetch() -> None:
            info = AsyncServiceInfo(service_type, name)
            if await info.async_request(zeroconf, 2000):
                addresses = info.parsed_scoped_addresses()
                for a in addresses:
                    fmt_ip = f'[{a}]' if ':' in a else a
                    if fmt_ip == ip:
                        async with res_lock:
                            res['conn_port'] = info.port
                        found_event.set()
                        break

        def _track() -> None:
            task = loop.create_task(_fetch())
            pending.add(task)
            task.add_done_callback(pending.discard)
        loop.call_soon_threadsafe(_track)
    browser = AsyncServiceBrowser(net_scanner.zeroconf, ['_adb-tls-connect._tcp.local.'], handlers=[on_change])
    try:
        await asyncio.wait_for(found_event.wait(), timeout=timeout)
    except asyncio.TimeoutError:
        pass
    finally:
        await browser.async_cancel()
        if pending:
            done, pending = await asyncio.wait(pending, timeout=1.0)
            if pending:
                for task in pending:
                    task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)
        await net_scanner.async_close()
    return res if res['conn_port'] else None

def _fallback_manual(print_err: Callable[[str], None]=print, print_status: Callable[[str], None]=print) -> Optional[DevicePorts]:
    try:
        print_status('Manual entry mode (mDNS library not available)')
        addr = input('  │ Device IP address: ').strip()
        if not validate_ip(addr):
            print_err(f"Error: '{addr}' is not a valid IP address")
            return None
        p_str = input('  │ Pairing port (from Wireless Debugging screen): ').strip()
        try:
            p = int(p_str)
        except ValueError:
            print_err(f"Error: '{p_str}' is not a valid port number")
            return None
        if not validate_port(p):
            print_err(f'Error: Port {p} is out of range (1–65535)')
            return None
        c_str = input('  │ Connection port (leave blank if unknown): ').strip()
        c = None
        if c_str:
            try:
                c = int(c_str)
            except ValueError:
                print_err(f"Error: '{c_str}' is not a valid port number")
                return None
            if not validate_port(c):
                print_err(f'Error: Port {c} is out of range (1–65535)')
                return None
        return {'dev_addr': addr, 'pair_port': p, 'conn_port': c}
    except EOFError:
        return None