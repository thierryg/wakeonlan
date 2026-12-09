# wol.s - Wake-on-LAN Magic Packet sender in x86-64 Linux assembly (GAS, Intel
# syntax), using raw system calls only (no libc). ILLUSTRATIVE: the target MAC
# is assembled in at `target_mac` below; edit those 6 bytes and rebuild.
#
# It builds the 102-byte Magic Packet (6x 0xFF + 16x MAC) in .bss at runtime,
# opens a UDP socket, enables SO_BROADCAST, and sends to 255.255.255.255:9.
#
# x86-64 Linux syscall ABI: number in rax; args in rdi, rsi, rdx, r10, r8, r9.
#   socket=41  setsockopt=54  sendto=44  exit=60
#
# Build: gcc -nostdlib -static -o wol wol.s     (or: as wol.s -o wol.o; ld ...)
# Run:   sudo ./wol            # broadcast usually needs privilege on some nets

.intel_syntax noprefix

.section .data
target_mac:  .byte 0xde, 0xad, 0xbe, 0xef, 0x12, 0x34   # <-- edit this MAC

# struct sockaddr_in: family(2) port(2, net order) addr(4) zero(8) = 16 bytes
dest_addr:
    .byte 2, 0                 # AF_INET = 2
    .byte 0x00, 0x09           # port 9, network byte order (0x0009)
    .byte 255, 255, 255, 255   # 255.255.255.255
    .quad 0                    # 8 zero bytes

one: .long 1                   # SO_BROADCAST value

.section .bss
.lcomm packet, 102             # the Magic Packet buffer

.section .text
.global _start
_start:
    # --- build the packet: 6 bytes of 0xFF ---
    lea     rdi, [rip + packet]
    mov     rcx, 6
    mov     al, 0xFF
1:  mov     [rdi], al
    inc     rdi
    dec     rcx
    jnz     1b

    # --- then the 6-byte MAC, 16 times (rdi already at packet+6) ---
    mov     r11, 16            # repetition counter
2:  lea     rsi, [rip + target_mac]
    mov     rcx, 6
3:  mov     al, [rsi]
    mov     [rdi], al
    inc     rsi
    inc     rdi
    dec     rcx
    jnz     3b
    dec     r11
    jnz     2b

    # --- socket(AF_INET=2, SOCK_DGRAM=2, 0) ---
    mov     rax, 41
    mov     rdi, 2
    mov     rsi, 2
    xor     rdx, rdx
    syscall
    test    rax, rax
    js      fail
    mov     r12, rax           # save fd in r12

    # --- setsockopt(fd, SOL_SOCKET=1, SO_BROADCAST=6, &one, 4) ---
    mov     rax, 54
    mov     rdi, r12
    mov     rsi, 1
    mov     rdx, 6
    lea     r10, [rip + one]
    mov     r8, 4
    syscall

    # --- sendto(fd, packet, 102, 0, &dest_addr, 16) ---
    mov     rax, 44
    mov     rdi, r12
    lea     rsi, [rip + packet]
    mov     rdx, 102
    xor     r10, r10
    lea     r8, [rip + dest_addr]
    mov     r9, 16
    syscall
    test    rax, rax
    js      fail

    # --- exit(0) ---
    mov     rax, 60
    xor     rdi, rdi
    syscall

fail:
    mov     rax, 60
    mov     rdi, 1
    syscall
