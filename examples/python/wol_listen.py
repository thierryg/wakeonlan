#!/usr/bin/env python3
"""wol_listen.py - the SERVER side: receive and parse Wake-on-LAN Magic Packets.

A real NIC matches the Magic Packet in firmware, so there is normally no
software to run on the target. This listener is the software counterpart, useful
for:
  * a WoL relay / sleep-proxy that re-emits the packet on another segment,
  * a detector / IDS that logs who is sending wake-ups (see Part 10),
  * a software "target" that performs a local action (e.g. an isolated
    power-button pulse on a Raspberry Pi) when its own MAC is seen.

It binds a UDP socket, receives datagrams, validates the 6x 0xFF + MAC x16
pattern anywhere in the payload, extracts the target MAC and optional SecureOn
password, and invokes a callback (default: log it).

    sudo wol_listen.py                 # listen on 0.0.0.0:9 (needs root for <1024)
    wol_listen.py -p 9999              # unprivileged test port
    wol_listen.py -a 00:11:22:33:44:55 # only act on this MAC (allowlist)
"""
import argparse
import logging
import socket
import sys
from dataclasses import dataclass

log = logging.getLogger("wol-listen")


@dataclass
class MagicPacket:
    mac: str                      # "aa:bb:cc:dd:ee:ff"
    secureon: bytes | None        # 4 or 6 bytes, or None
    offset: int                   # where the 0xFF sync began in the payload


def parse_magic(payload: bytes) -> MagicPacket | None:
    """Return a MagicPacket if payload contains a valid 0xFF*6 + MAC*16 run.

    The pattern may appear anywhere, so scan for the 6x 0xFF sync, then verify
    the next 96 bytes are one 6-byte value repeated 16 times.
    """
    sync = b"\xff" * 6
    start = 0
    while True:
        i = payload.find(sync, start)
        if i < 0 or i + 6 + 96 > len(payload):
            return None
        mac = payload[i + 6:i + 12]
        if payload[i + 6:i + 6 + 96] == mac * 16:
            pw = None
            tail = payload[i + 102:]
            if len(tail) >= 6:
                pw = tail[:6]
            elif len(tail) >= 4:
                pw = tail[:4]
            return MagicPacket(mac=mac.hex(":"), secureon=pw, offset=i)
        start = i + 1            # false positive (e.g. ff in data); keep scanning


def listen(bind="0.0.0.0", port=9, allow=None, on_match=None):
    """Receive datagrams forever, parsing each for a Magic Packet."""
    allow = {m.lower() for m in (allow or [])}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((bind, port))
        log.info("listening for Magic Packets on %s:%d", bind, port)
        while True:
            data, src = s.recvfrom(2048)
            mp = parse_magic(data)
            if not mp:
                log.debug("non-magic datagram from %s (%d bytes)", src[0], len(data))
                continue
            if allow and mp.mac.lower() not in allow:
                log.warning("magic packet for %s from %s NOT in allowlist", mp.mac, src[0])
                continue
            pw = f" secureon={mp.secureon.hex(':')}" if mp.secureon else ""
            log.info("MAGIC PACKET for %s from %s:%d%s", mp.mac, src[0], src[1], pw)
            if on_match:
                on_match(mp, src)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Receive and parse WoL Magic Packets.")
    ap.add_argument("-b", "--bind", default="0.0.0.0")
    ap.add_argument("-p", "--port", type=int, default=9)
    ap.add_argument("-a", "--allow", action="append", help="only act on this MAC (repeatable)")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    try:
        listen(args.bind, args.port, args.allow)
    except PermissionError:
        log.error("binding port %d needs root; try -p 9999 for testing", args.port)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
