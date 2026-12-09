/*
 * magicpacket.h - build and send Wake-on-LAN Magic Packets (POSIX C).
 *
 * A Magic Packet is 6 bytes of 0xFF followed by the 6-byte target MAC repeated
 * 16 times (102 bytes), optionally followed by a 4- or 6-byte SecureOn
 * password. It is delivered as a UDP datagram (conventionally to port 9, or 7)
 * sent to a broadcast address so every NIC in the broadcast domain sees it.
 */
#ifndef MAGICPACKET_H
#define MAGICPACKET_H

#include <stddef.h>
#include <stdint.h>

#define WOL_MAC_LEN 6
#define WOL_SYNC_LEN 6
#define WOL_MAC_REPEAT 16
#define WOL_PACKET_LEN (WOL_SYNC_LEN + WOL_MAC_REPEAT * WOL_MAC_LEN) /* 102 */
#define WOL_PACKET_MAX (WOL_PACKET_LEN + 6)  /* + optional SecureOn (4 or 6) */

/* Parse "aa:bb:cc:dd:ee:ff" (or '-' separated) into 6 bytes. 0 on success. */
int wol_parse_mac(const char *s, uint8_t mac[WOL_MAC_LEN]);

/* Parse a SecureOn password "aa:bb:cc:dd[:ee:ff]" (4 or 6 bytes). Returns the
 * byte count (4 or 6) on success, or -1 on error. */
int wol_parse_secureon(const char *s, uint8_t pw[6]);

/* Build the magic packet into buf (must be >= WOL_PACKET_MAX). If pw != NULL
 * append pw_len (4 or 6) SecureOn bytes. Returns the total length written. */
size_t wol_build(uint8_t *buf, const uint8_t mac[WOL_MAC_LEN],
                 const uint8_t *pw, int pw_len);

/* Send a prebuilt packet as a UDP broadcast datagram.
 *   bcast : destination IPv4 (e.g. "255.255.255.255" or a subnet broadcast)
 *   port  : UDP port (7 or 9 conventionally)
 * Returns 0 on success, -1 on error (errno set). */
int wol_send(const uint8_t *pkt, size_t len, const char *bcast, uint16_t port);

#endif /* MAGICPACKET_H */
