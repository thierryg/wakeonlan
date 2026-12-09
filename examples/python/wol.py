#!/usr/bin/env python3
"""wol.py - a Wake-on-LAN Magic Packet sender.

A Magic Packet is 6 bytes of 0xFF + the 6-byte target MAC repeated 16 times
(102 bytes), optionally followed by a 4- or 6-byte SecureOn password, delivered
as a UDP broadcast datagram (port 9 by default, or 7).

    wol.py 00:11:22:33:44:55
    wol.py -b 192.168.1.255 -p 7 00:11:22:33:44:55
    wol.py -s aa:bb:cc:dd 00:11:22:33:44:55
    wol.py -n 00:11:22:33:44:55          # dry run: print the packet, do not send
    wol.py -f devices.txt                # one MAC (or MAC,broadcast) per line
"""
import argparse
import ipaddress
import logging
import re
import socket
import sys

log = logging.getLogger("wol")
_MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}[:\-]){5}[0-9A-Fa-f]{2}$")


def parse_mac(s: str) -> bytes:
    """Return the 6 raw bytes of a MAC like 'aa:bb:cc:dd:ee:ff' (or '-')."""
    if not _MAC_RE.match(s):
        raise ValueError(f"invalid MAC address: {s!r}")
    return bytes(int(b, 16) for b in re.split("[:\\-]", s))


def parse_secureon(s: str) -> bytes:
    parts = re.split("[:\\-]", s)
    if len(parts) not in (4, 6) or not all(re.fullmatch("[0-9A-Fa-f]{2}", p) for p in parts):
        raise ValueError("SecureOn password must be 4 or 6 hex bytes")
    return bytes(int(p, 16) for p in parts)


def build_packet(mac: bytes, secureon: bytes | None = None) -> bytes:
    """Build the Magic Packet (102 bytes, + optional SecureOn)."""
    if len(mac) != 6:
        raise ValueError("MAC must be 6 bytes")
    pkt = b"\xff" * 6 + mac * 16
    if secureon:
        pkt += secureon
    return pkt


def send(packet: bytes, broadcast: str = "255.255.255.255", port: int = 9,
         iface_ip: str | None = None) -> None:
    """Send a prebuilt packet as a UDP broadcast datagram."""
    ipaddress.ip_address(broadcast)  # validates; raises on garbage
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        if iface_ip:
            s.bind((iface_ip, 0))      # choose the outgoing interface
        s.sendto(packet, (broadcast, port))


def wake(mac_str: str, broadcast="255.255.255.255", port=9,
         secureon: str | None = None, iface_ip: str | None = None) -> bytes:
    pw = parse_secureon(secureon) if secureon else None
    pkt = build_packet(parse_mac(mac_str), pw)
    send(pkt, broadcast, port, iface_ip)
    log.info("sent %d-byte magic packet for %s to %s:%d", len(pkt), mac_str, broadcast, port)
    return pkt


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Wake-on-LAN Magic Packet sender.")
    ap.add_argument("mac", nargs="*", help="target MAC address(es)")
    ap.add_argument("-b", "--broadcast", default="255.255.255.255")
    ap.add_argument("-p", "--port", type=int, default=9)
    ap.add_argument("-s", "--secureon", help="SecureOn password (4 or 6 hex bytes)")
    ap.add_argument("-i", "--iface-ip", help="source interface IP to send from")
    ap.add_argument("-f", "--file", help="file of 'MAC[,broadcast]' lines")
    ap.add_argument("-n", "--dry-run", action="store_true", help="print the packet, do not send")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(message)s")

    targets = [(m, args.broadcast) for m in args.mac]
    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            for line in fh:
                line = line.split("#", 1)[0].strip()
                if not line:
                    continue
                mac, _, bc = line.partition(",")
                targets.append((mac.strip(), bc.strip() or args.broadcast))
    if not targets:
        ap.error("give at least one MAC, or -f FILE")

    rc = 0
    for mac, bc in targets:
        try:
            pw = parse_secureon(args.secureon) if args.secureon else None
            pkt = build_packet(parse_mac(mac), pw)
            if args.dry_run:
                print(f"# {len(pkt)} bytes for {mac} -> {bc}:{args.port}")
                print(pkt.hex(" "))
            else:
                send(pkt, bc, args.port, args.iface_ip)
                print(f"sent {len(pkt)}-byte magic packet for {mac} to {bc}:{args.port}")
        except (ValueError, OSError) as e:
            print(f"error for {mac}: {e}", file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
