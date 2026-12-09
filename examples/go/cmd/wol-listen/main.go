// wol-listen - the SERVER side in Go: receive and parse WoL Magic Packets.
//
// Binds a UDP socket and logs every Magic Packet (6x 0xFF + MAC x16) it sees.
// Use it as a relay front-end, a detector/IDS, or a software target.
//
//	sudo wol-listen            # 0.0.0.0:9 (root for <1024)
//	wol-listen -p 9999         # unprivileged test port
package main

import (
	"bytes"
	"flag"
	"fmt"
	"log"
	"net"
)

// parseMagic returns the target MAC and optional SecureOn password if buf holds
// a valid 0xFF*6 + MAC*16 run anywhere in it.
func parseMagic(buf []byte) (net.HardwareAddr, []byte, bool) {
	sync := bytes.Repeat([]byte{0xFF}, 6)
	start := 0
	for {
		i := bytes.Index(buf[start:], sync)
		if i < 0 {
			return nil, nil, false
		}
		i += start
		if i+6+96 > len(buf) {
			return nil, nil, false
		}
		mac := buf[i+6 : i+12]
		if bytes.Equal(buf[i+6:i+6+96], bytes.Repeat(mac, 16)) {
			var pw []byte
			if tail := buf[i+102:]; len(tail) >= 6 {
				pw = tail[:6]
			} else if len(tail) >= 4 {
				pw = tail[:4]
			}
			out := make(net.HardwareAddr, 6)
			copy(out, mac)
			return out, pw, true
		}
		start = i + 1
	}
}

func main() {
	bind := flag.String("b", "0.0.0.0", "bind address")
	port := flag.Int("p", 9, "UDP port")
	flag.Parse()

	addr := &net.UDPAddr{IP: net.ParseIP(*bind), Port: *port}
	conn, err := net.ListenUDP("udp", addr)
	if err != nil {
		log.Fatalf("bind %s:%d: %v (root needed for <1024)", *bind, *port, err)
	}
	defer conn.Close()
	log.Printf("listening for Magic Packets on %s:%d", *bind, *port)

	buf := make([]byte, 2048)
	for {
		n, src, err := conn.ReadFromUDP(buf)
		if err != nil {
			log.Printf("read error: %v", err)
			continue
		}
		if mac, pw, ok := parseMagic(buf[:n]); ok {
			msg := fmt.Sprintf("MAGIC PACKET for %s from %s", mac, src)
			if pw != nil {
				msg += fmt.Sprintf(" secureon=%x", pw)
			}
			log.Print(msg)
		}
	}
}
