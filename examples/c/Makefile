# Build the C Wake-on-LAN sender and its tests.
CC     ?= gcc
CFLAGS ?= -Wall -Wextra -O2 -std=c11

.PHONY: all test clean
all: wol

wol: wol.c magicpacket.c magicpacket.h
	$(CC) $(CFLAGS) -o $@ wol.c magicpacket.c

test_magicpacket: test_magicpacket.c magicpacket.c magicpacket.h
	$(CC) $(CFLAGS) -o $@ test_magicpacket.c magicpacket.c

test: test_magicpacket
	./test_magicpacket

clean:
	rm -f wol test_magicpacket
