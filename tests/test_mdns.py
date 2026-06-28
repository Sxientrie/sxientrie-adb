import unittest
from unittest.mock import patch, MagicMock
import asyncio

class TestMdnsDiscovery(unittest.TestCase):

    @patch('sxentrie.core.mdns._ZEROCONF_AVAILABLE', False)
    @patch('sxentrie.core.mdns._fallback_manual')
    def test_discover_ports_no_zeroconf(self, mock_fallback):
        mock_fallback.return_value = {'dev_addr': '192.168.1.100', 'pair_port': 5555, 'conn_port': None}
        from sxentrie.core.mdns import discover_ports
        res = discover_ports()
        self.assertEqual(res, {'dev_addr': '192.168.1.100', 'pair_port': 5555, 'conn_port': None})
        mock_fallback.assert_called_once()

    @patch('sxentrie.core.mdns._ZEROCONF_AVAILABLE', True)
    @patch('sxentrie.core.mdns.search_net_for_dev')
    def test_discover_ports_with_zeroconf(self, mock_search):
        mock_search.return_value = {'dev_addr': '192.168.1.100', 'pair_port': 37001, 'conn_port': 5555}
        from sxentrie.core.mdns import discover_ports
        res = discover_ports()
        self.assertEqual(res, {'dev_addr': '192.168.1.100', 'pair_port': 37001, 'conn_port': 5555})

    @patch('sxentrie.core.mdns._ZEROCONF_AVAILABLE', True)
    @patch('sxentrie.core.mdns.search_net_for_dev', side_effect=RuntimeError('network error'))
    def test_discover_ports_exception(self, mock_search):
        from sxentrie.core.mdns import discover_ports
        res = discover_ports()
        self.assertIsNone(res)

    @patch('asyncio.get_running_loop')
    @patch('socket.socket')
    def test_scan_local_ports_found(self, mock_socket, mock_get_loop):
        mock_loop = MagicMock()
        mock_loop.is_running.return_value = True
        mock_get_loop.return_value = mock_loop
        mock_instance = MagicMock()
        mock_instance.__enter__.return_value = mock_instance
        mock_instance.connect_ex.side_effect = lambda addr_port: 0 if addr_port[1] == 37015 else 1
        mock_socket.return_value = mock_instance
        from sxentrie.core.mdns import scan_local_ports
        port = scan_local_ports('127.0.0.1')
        self.assertEqual(port, 37015)

    @patch('asyncio.get_running_loop')
    @patch('socket.socket')
    def test_scan_local_ports_not_found(self, mock_socket, mock_get_loop):
        mock_loop = MagicMock()
        mock_loop.is_running.return_value = True
        mock_get_loop.return_value = mock_loop
        mock_instance = MagicMock()
        mock_instance.__enter__.return_value = mock_instance
        mock_instance.connect_ex.return_value = 1
        mock_socket.return_value = mock_instance
        from sxentrie.core.mdns import scan_local_ports
        port = scan_local_ports('127.0.0.1')
        self.assertIsNone(port)

    @patch('sxentrie.core.mdns.scan_local_ports')
    @patch('sxentrie.core.mdns._async_discover_conn_only')
    def test_discover_conn_port_local_first(self, mock_async, mock_scan):
        mock_scan.return_value = 37015
        from sxentrie.core.mdns import discover_conn_port
        port = discover_conn_port('192.168.1.10')
        self.assertEqual(port, 37015)
        mock_async.assert_not_called()

    @patch('sxentrie.core.mdns.scan_local_ports')
    @patch('sxentrie.core.mdns._async_discover_conn_only')
    def test_discover_conn_port_async_fallback(self, mock_async, mock_scan):
        mock_scan.return_value = None

        async def mock_coro(ip, timeout):
            return {'dev_addr': ip, 'conn_port': 41005}
        mock_async.side_effect = mock_coro
        from sxentrie.core.mdns import discover_conn_port
        port = discover_conn_port('192.168.1.10')
        self.assertEqual(port, 41005)
        mock_scan.assert_called_once()
        mock_async.assert_called_once()

    @patch('builtins.input')
    def test_fallback_manual_success(self, mock_input):
        mock_input.side_effect = ['192.168.1.5', '37000', '5555']
        from sxentrie.core.mdns import _fallback_manual
        res = _fallback_manual()
        self.assertEqual(res, {'dev_addr': '192.168.1.5', 'pair_port': 37000, 'conn_port': 5555})

    @patch('builtins.input')
    def test_fallback_manual_success_no_conn_port(self, mock_input):
        mock_input.side_effect = ['192.168.1.5', '37000', '']
        from sxentrie.core.mdns import _fallback_manual
        res = _fallback_manual()
        self.assertEqual(res, {'dev_addr': '192.168.1.5', 'pair_port': 37000, 'conn_port': None})

    @patch('builtins.input')
    def test_fallback_manual_invalid_ip(self, mock_input):
        mock_input.side_effect = ['invalid_ip', '37000']
        from sxentrie.core.mdns import _fallback_manual
        res = _fallback_manual()
        self.assertIsNone(res)

    @patch('builtins.input')
    def test_fallback_manual_invalid_pair_port(self, mock_input):
        mock_input.side_effect = ['192.168.1.5', 'invalid_port']
        from sxentrie.core.mdns import _fallback_manual
        res = _fallback_manual()
        self.assertIsNone(res)

    @patch('builtins.input')
    def test_fallback_manual_invalid_conn_port(self, mock_input):
        mock_input.side_effect = ['192.168.1.5', '37000', 'invalid_port']
        from sxentrie.core.mdns import _fallback_manual
        res = _fallback_manual()
        self.assertIsNone(res)
if __name__ == '__main__':
    unittest.main()