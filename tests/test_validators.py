import unittest
from sxentrie.core.validators import validate_ip, validate_port, validate_device_name

class TestValidators(unittest.TestCase):

    def test_validate_ip_ipv4(self):
        self.assertTrue(validate_ip('192.168.1.1'))
        self.assertTrue(validate_ip('10.0.0.1'))
        self.assertTrue(validate_ip('255.255.255.255'))
        self.assertTrue(validate_ip('0.0.0.0'))
        self.assertFalse(validate_ip('256.1.1.1'))
        self.assertFalse(validate_ip('192.168.1'))
        self.assertFalse(validate_ip('192.168.1.1.1'))

    def test_validate_ip_ipv6(self):
        self.assertTrue(validate_ip('::1'))
        self.assertTrue(validate_ip('fe80::1'))
        self.assertTrue(validate_ip('2001:db8::1'))
        self.assertTrue(validate_ip('[::1]'))
        self.assertTrue(validate_ip('[fe80::1]'))
        self.assertFalse(validate_ip('not-an-ip'))
        self.assertFalse(validate_ip(''))

    def test_validate_port(self):
        self.assertTrue(validate_port(1))
        self.assertTrue(validate_port(5555))
        self.assertTrue(validate_port(65535))
        self.assertFalse(validate_port(0))
        self.assertFalse(validate_port(-1))
        self.assertFalse(validate_port(65536))

    def test_validate_device_name(self):
        self.assertTrue(validate_device_name('MyDevice'))
        self.assertTrue(validate_device_name('device_1'))
        self.assertTrue(validate_device_name('dev-name'))
        self.assertFalse(validate_device_name(''))
        self.assertFalse(validate_device_name('dev:name'))
        self.assertFalse(validate_device_name('a' * 33))
if __name__ == '__main__':
    unittest.main()