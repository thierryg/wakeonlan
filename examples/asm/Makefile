# Assemble the x86-64 Linux Wake-on-LAN sender (no libc).
.PHONY: all clean
all: wol
wol: wol.s
	gcc -nostdlib -static -o wol wol.s
clean:
	rm -f wol wol.o
