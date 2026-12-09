# wol.zeek - log and alert on Wake-on-LAN Magic Packets.
# Load with: zeek -i eth0 wol.zeek   (or on a pcap: zeek -r wol.pcap wol.zeek)
#
# Zeek has no built-in WoL analyzer, so match the payload heuristically on UDP
# 7/9: 6x 0xFF followed by a 6-byte MAC repeated 16 times.
@load base/frameworks/notice

module WoL;

export {
    redef enum Notice::Type += { WoL::MagicPacket, WoL::OffHours };
    # Senders allowed to emit WoL (your gateways/relays). Everyone else alerts.
    const allowed_senders: set[addr] = { 10.0.10.5 } &redef;
}

event udp_contents(u: connection, is_orig: bool, contents: string)
    {
    if ( u$id$resp_p != 9/udp && u$id$resp_p != 7/udp ) return;
    if ( |contents| < 102 ) return;
    # 6x 0xFF sync
    if ( contents[0:6] != "\xff\xff\xff\xff\xff\xff" ) return;
    local mac = contents[6:12];
    # verify MAC repeated 16 times
    local i = 0;
    while ( i < 16 ) {
        if ( contents[6 + i*6 : 12 + i*6] != mac ) return;
        ++i;
    }
    local target = fmt("%02x:%02x:%02x:%02x:%02x:%02x",
        byte_len(mac) >= 6 ? bytestring_to_count(mac[0]) : 0,
        bytestring_to_count(mac[1]), bytestring_to_count(mac[2]),
        bytestring_to_count(mac[3]), bytestring_to_count(mac[4]),
        bytestring_to_count(mac[5]));

    if ( u$id$orig_h !in allowed_senders )
        NOTICE([$note=WoL::MagicPacket,
                $conn=u,
                $msg=fmt("Magic Packet for %s from unapproved sender %s",
                         target, u$id$orig_h)]);
    }
