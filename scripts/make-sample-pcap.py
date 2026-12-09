#!/usr/bin/env python3
"""Generate tests/wol-sample.pcap: one Ethernet/IPv4/UDP frame carrying a
102-byte Wake-on-LAN Magic Packet for de:ad:be:ef:12:34, broadcast to
192.168.1.255:9. Dependency-free (writes the pcap bytes directly).

    python3 scripts/make-sample-pcap.py tests/wol-sample.pcap
Analyze it with:
    tshark -r tests/wol-sample.pcap --disable-protocol kip
"""
import struct, sys

def build(mac_hex="deadbeef1234", src="192.168.1.50", dst="192.168.1.255", dport=9):
    payload = b"\xff" * 6 + bytes.fromhex(mac_hex) * 16
    udp = struct.pack("!HHHH", 40000, dport, 8 + len(payload), 0) + payload
    sip = bytes(map(int, src.split(".")));  dip = bytes(map(int, dst.split(".")))
    total = 20 + len(udp)
    iph = struct.pack("!BBHHHBBH4s4s", 0x45, 0, total, 0x1234, 0, 64, 17, 0, sip, dip)
    s = sum(((iph[i] << 8) | iph[i + 1]) for i in range(0, 20, 2))
    s = (s >> 16) + (s & 0xffff); s = (s >> 16) + (s & 0xffff)
    iph = iph[:10] + struct.pack("!H", (~s) & 0xffff) + iph[12:]
    eth = b"\xff" * 6 + bytes.fromhex("001122334455") + b"\x08\x00"
    return eth + iph + udp

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "wol-sample.pcap"
    frame = build()
    gh = struct.pack("!IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1)  # LINKTYPE_ETHERNET
    rec = struct.pack("!IIII", 1700000000, 0, len(frame), len(frame)) + frame
    with open(out, "wb") as f:
        f.write(gh + rec)
    print(f"wrote {out}: {len(frame)}-byte frame, 102-byte magic packet")

if __name__ == "__main__":
    main()
