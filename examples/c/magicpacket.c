/* magicpacket.c - Magic Packet build/send implementation. See magicpacket.h. */
#include "magicpacket.h"

#include <arpa/inet.h>
#include <netinet/in.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static int hexpair(const char *s, uint8_t *out)
{
	int hi = -1, lo = -1;
	for (int i = 0; i < 16; i++) {
		if ("0123456789abcdef"[i] == (s[0] | 0x20)) hi = i;
		if ("0123456789abcdef"[i] == (s[1] | 0x20)) lo = i;
	}
	if (hi < 0 || lo < 0) return -1;
	*out = (uint8_t)((hi << 4) | lo);
	return 0;
}

static int parse_bytes(const char *s, uint8_t *out, int want)
{
	int n = 0;
	while (*s && n < want) {
		if (hexpair(s, &out[n]) != 0) return -1;
		s += 2;
		n++;
		if (*s == ':' || *s == '-') s++;
		else if (*s != '\0') return -1;
	}
	return (*s == '\0' && n == want) ? 0 : -1;
}

int wol_parse_mac(const char *s, uint8_t mac[WOL_MAC_LEN])
{
	return parse_bytes(s, mac, WOL_MAC_LEN);
}

int wol_parse_secureon(const char *s, uint8_t pw[6])
{
	if (parse_bytes(s, pw, 6) == 0) return 6;
	if (parse_bytes(s, pw, 4) == 0) return 4;
	return -1;
}

size_t wol_build(uint8_t *buf, const uint8_t mac[WOL_MAC_LEN],
                 const uint8_t *pw, int pw_len)
{
	size_t off = 0;
	memset(buf, 0xFF, WOL_SYNC_LEN);           /* 6x 0xFF sync stream */
	off = WOL_SYNC_LEN;
	for (int i = 0; i < WOL_MAC_REPEAT; i++) {  /* 16x MAC */
		memcpy(buf + off, mac, WOL_MAC_LEN);
		off += WOL_MAC_LEN;
	}
	if (pw && (pw_len == 4 || pw_len == 6)) {   /* optional SecureOn */
		memcpy(buf + off, pw, (size_t)pw_len);
		off += (size_t)pw_len;
	}
	return off;
}

int wol_send(const uint8_t *pkt, size_t len, const char *bcast, uint16_t port)
{
	int fd = socket(AF_INET, SOCK_DGRAM, 0);
	if (fd < 0) return -1;

	int on = 1;
	if (setsockopt(fd, SOL_SOCKET, SO_BROADCAST, &on, sizeof on) < 0) {
		close(fd);
		return -1;
	}

	struct sockaddr_in dst;
	memset(&dst, 0, sizeof dst);
	dst.sin_family = AF_INET;
	dst.sin_port = htons(port);
	if (inet_pton(AF_INET, bcast, &dst.sin_addr) != 1) {
		close(fd);
		return -1;
	}

	ssize_t n = sendto(fd, pkt, len, 0, (struct sockaddr *)&dst, sizeof dst);
	int rc = (n == (ssize_t)len) ? 0 : -1;
	close(fd);
	return rc;
}
