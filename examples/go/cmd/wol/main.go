// wol - a Wake-on-LAN Magic Packet sender in Go.
//
// Builds a 102-byte Magic Packet (6x 0xFF + 16x the target MAC, + optional
// SecureOn) and sends it as a UDP broadcast datagram.
//
//	wol 00:11:22:33:44:55
//	wol -b 192.168.1.255 -p 7 00:11:22:33:44:55
//	wol -s aa:bb:cc:dd 00:11:22:33:44:55
//	wol -n 00:11:22:33:44:55        # dry run
//
// Cross-compile: GOOS=linux GOARCH=arm64 go build ./cmd/wol   (or amd64)
package main

import (
	"encoding/hex"
	"flag"
	"fmt"
	"net"
	"os"
	"strings"

	"example.org/wol/internal/magic"
)

func main() {
	bcast := flag.String("b", "255.255.255.255", "broadcast/destination IPv4")
	port := flag.Int("p", 9, "UDP port")
	secureon := flag.String("s", "", "SecureOn password (4 or 6 hex bytes)")
	dry := flag.Bool("n", false, "dry run: print the packet, do not send")
	flag.Parse()

	if flag.NArg() < 1 {
		fmt.Fprintln(os.Stderr, "usage: wol [-b bcast] [-p port] [-s secureon] [-n] MAC")
		os.Exit(2)
	}

	var pw []byte
	if *secureon != "" {
		var err error
		if pw, err = magic.ParseSecureOn(*secureon); err != nil {
			fmt.Fprintln(os.Stderr, "error:", err)
			os.Exit(2)
		}
	}

	rc := 0
	for _, macStr := range flag.Args() {
		mac, err := net.ParseMAC(macStr)
		if err != nil || len(mac) != 6 {
			fmt.Fprintf(os.Stderr, "error: invalid MAC %q\n", macStr)
			rc = 1
			continue
		}
		pkt := magic.Build(mac, pw)
		if *dry {
			fmt.Printf("# %d bytes for %s -> %s:%d\n", len(pkt), macStr, *bcast, *port)
			fmt.Println(hexSpaced(pkt))
			continue
		}
		if err := send(pkt, *bcast, *port); err != nil {
			fmt.Fprintf(os.Stderr, "error sending to %s: %v\n", macStr, err)
			rc = 1
			continue
		}
		fmt.Printf("sent %d-byte magic packet for %s to %s:%d\n", len(pkt), macStr, *bcast, *port)
	}
	os.Exit(rc)
}

func send(pkt []byte, bcast string, port int) error {
	addr := &net.UDPAddr{IP: net.ParseIP(bcast), Port: port}
	if addr.IP == nil {
		return fmt.Errorf("invalid broadcast address %q", bcast)
	}
	conn, err := net.DialUDP("udp", nil, addr)
	if err != nil {
		return err
	}
	defer conn.Close()
	_, err = conn.Write(pkt)
	return err
}

func hexSpaced(b []byte) string {
	s := hex.EncodeToString(b)
	var out strings.Builder
	for i := 0; i < len(s); i += 2 {
		if i > 0 {
			out.WriteByte(' ')
		}
		out.WriteString(s[i : i+2])
	}
	return out.String()
}
