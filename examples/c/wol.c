/*
 * wol.c - command-line Wake-on-LAN sender (POSIX C).
 *
 * Usage: wol [-b BROADCAST] [-p PORT] [-s SECUREON] [-n] MAC
 *   -b  broadcast/destination IPv4   (default 255.255.255.255)
 *   -p  UDP port                     (default 9)
 *   -s  SecureOn password            (4 or 6 hex bytes, e.g. aa:bb:cc:dd)
 *   -n  dry run: build and hex-dump the packet, do not send
 *   MAC target MAC, e.g. 00:11:22:33:44:55
 *
 * Build: make    (or: cc -Wall -O2 -o wol wol.c magicpacket.c)
 */
#define _POSIX_C_SOURCE 200809L   /* getopt, optarg, optind under -std=c11 */
#include "magicpacket.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void hexdump(const uint8_t *p, size_t n)
{
	for (size_t i = 0; i < n; i++) {
		printf("%02x", p[i]);
		printf((i % 16 == 15) ? "\n" : (i + 1 == n ? "\n" : " "));
	}
}

int main(int argc, char **argv)
{
	const char *bcast = "255.255.255.255";
	uint16_t port = 9;
	const char *secureon = NULL;
	int dry = 0, opt;

	while ((opt = getopt(argc, argv, "b:p:s:nh")) != -1) {
		switch (opt) {
		case 'b': bcast = optarg; break;
		case 'p': port = (uint16_t)atoi(optarg); break;
		case 's': secureon = optarg; break;
		case 'n': dry = 1; break;
		default:
			fprintf(stderr, "usage: %s [-b bcast] [-p port] [-s secureon] [-n] MAC\n", argv[0]);
			return 2;
		}
	}
	if (optind >= argc) {
		fprintf(stderr, "error: missing target MAC\n");
		return 2;
	}

	uint8_t mac[WOL_MAC_LEN];
	if (wol_parse_mac(argv[optind], mac) != 0) {
		fprintf(stderr, "error: invalid MAC '%s'\n", argv[optind]);
		return 2;
	}

	uint8_t pw[6];
	int pw_len = 0;
	if (secureon) {
		pw_len = wol_parse_secureon(secureon, pw);
		if (pw_len < 0) {
			fprintf(stderr, "error: invalid SecureOn password (need 4 or 6 hex bytes)\n");
			return 2;
		}
	}

	uint8_t pkt[WOL_PACKET_MAX];
	size_t len = wol_build(pkt, mac, pw_len ? pw : NULL, pw_len);

	if (dry) {
		printf("# magic packet, %zu bytes, for %s -> %s:%u\n",
		       len, argv[optind], bcast, port);
		hexdump(pkt, len);
		return 0;
	}

	if (wol_send(pkt, len, bcast, port) != 0) {
		perror("wol_send");
		return 1;
	}
	printf("sent %zu-byte magic packet for %s to %s:%u\n",
	       len, argv[optind], bcast, port);
	return 0;
}
