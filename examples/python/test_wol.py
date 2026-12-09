"""Unit tests for wol.py.  Run: python3 -m pytest   (or: python3 -m unittest)"""
import unittest

import wol


class TestMagicPacket(unittest.TestCase):
    def test_parse_mac(self):
        self.assertEqual(wol.parse_mac("00:11:22:33:44:55"),
                         b"\x00\x11\x22\x33\x44\x55")
        self.assertEqual(wol.parse_mac("aa-bb-cc-dd-ee-ff"),
                         b"\xaa\xbb\xcc\xdd\xee\xff")

    def test_parse_mac_rejects(self):
        for bad in ("00:11:22:33:44", "zz:11:22:33:44:55",
                    "00:11:22:33:44:55:66", "", "not-a-mac"):
            with self.assertRaises(ValueError):
                wol.parse_mac(bad)

    def test_build_structure(self):
        pkt = wol.build_packet(wol.parse_mac("de:ad:be:ef:12:34"))
        self.assertEqual(len(pkt), 102)
        self.assertEqual(pkt[:6], b"\xff" * 6)
        for rep in range(16):
            self.assertEqual(pkt[6 + rep * 6:12 + rep * 6],
                             b"\xde\xad\xbe\xef\x12\x34")

    def test_secureon(self):
        mac = wol.parse_mac("de:ad:be:ef:12:34")
        self.assertEqual(len(wol.build_packet(mac, wol.parse_secureon("11:22:33:44"))), 106)
        self.assertEqual(len(wol.build_packet(mac, wol.parse_secureon("11:22:33:44:55:66"))), 108)
        with self.assertRaises(ValueError):
            wol.parse_secureon("11:22:33")  # 3 bytes invalid

    def test_send_loopback(self):
        # Sending to a local broadcast must not raise.
        pkt = wol.build_packet(wol.parse_mac("ca:fe:ba:be:00:01"))
        wol.send(pkt, "127.255.255.255", 9)


if __name__ == "__main__":
    unittest.main()
