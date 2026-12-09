/* test_magicpacket.c - unit tests for the Magic Packet builder/parser. */
#include "magicpacket.h"

#include <stdio.h>
#include <string.h>

static int fails;
#define CHECK(cond, msg) do { if (!(cond)) { printf("FAIL: %s\n", msg); fails++; } \
                              else printf("ok: %s\n", msg); } while (0)

int main(void)
{
	uint8_t mac[6];

	/* parsing */
	CHECK(wol_parse_mac("00:11:22:33:44:55", mac) == 0, "parse colon MAC");
	CHECK(mac[0] == 0x00 && mac[5] == 0x55, "parsed bytes correct");
	CHECK(wol_parse_mac("00-11-22-33-44-55", mac) == 0, "parse dash MAC");
	CHECK(wol_parse_mac("AA:BB:CC:DD:EE:FF", mac) == 0, "parse uppercase MAC");
	CHECK(mac[0] == 0xAA && mac[5] == 0xFF, "uppercase bytes correct");
	CHECK(wol_parse_mac("00:11:22:33:44", mac) != 0, "reject short MAC");
	CHECK(wol_parse_mac("zz:11:22:33:44:55", mac) != 0, "reject non-hex MAC");
	CHECK(wol_parse_mac("00:11:22:33:44:55:66", mac) != 0, "reject long MAC");

	/* build: structure */
	wol_parse_mac("de:ad:be:ef:12:34", mac);
	uint8_t pkt[WOL_PACKET_MAX];
	size_t len = wol_build(pkt, mac, NULL, 0);
	CHECK(len == 102, "packet length is 102");
	CHECK(pkt[0]==0xFF && pkt[1]==0xFF && pkt[2]==0xFF &&
	      pkt[3]==0xFF && pkt[4]==0xFF && pkt[5]==0xFF, "6-byte 0xFF sync");
	int mac_ok = 1;
	for (int rep = 0; rep < 16; rep++)
		if (memcmp(pkt + 6 + rep * 6, mac, 6) != 0) mac_ok = 0;
	CHECK(mac_ok, "MAC repeated 16 times");

	/* SecureOn */
	uint8_t pw[6];
	int n = wol_parse_secureon("11:22:33:44", pw);
	CHECK(n == 4, "SecureOn 4-byte parse");
	len = wol_build(pkt, mac, pw, n);
	CHECK(len == 106, "packet with 4-byte SecureOn is 106");
	n = wol_parse_secureon("11:22:33:44:55:66", pw);
	CHECK(n == 6, "SecureOn 6-byte parse");
	len = wol_build(pkt, mac, pw, n);
	CHECK(len == 108, "packet with 6-byte SecureOn is 108");

	printf(fails ? "\n%d FAILED\n" : "\nALL PASSED\n", fails);
	return fails ? 1 : 0;
}
