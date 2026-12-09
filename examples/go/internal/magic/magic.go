// Package magic builds Wake-on-LAN Magic Packets.
package magic

import (
	"fmt"
	"regexp"
	"strconv"
	"strings"
)

// Build returns the Magic Packet: 6x 0xFF, then mac repeated 16 times, then
// an optional SecureOn password (4 or 6 bytes). mac must be 6 bytes.
func Build(mac, secureOn []byte) []byte {
	pkt := make([]byte, 0, 6+16*6+len(secureOn))
	for i := 0; i < 6; i++ {
		pkt = append(pkt, 0xFF)
	}
	for i := 0; i < 16; i++ {
		pkt = append(pkt, mac...)
	}
	if len(secureOn) == 4 || len(secureOn) == 6 {
		pkt = append(pkt, secureOn...)
	}
	return pkt
}

var hexByte = regexp.MustCompile(`^[0-9A-Fa-f]{2}$`)

// ParseSecureOn parses "aa:bb:cc:dd" (4 bytes) or 6 bytes.
func ParseSecureOn(s string) ([]byte, error) {
	parts := strings.FieldsFunc(s, func(r rune) bool { return r == ':' || r == '-' })
	if len(parts) != 4 && len(parts) != 6 {
		return nil, fmt.Errorf("SecureOn password must be 4 or 6 hex bytes")
	}
	out := make([]byte, len(parts))
	for i, p := range parts {
		if !hexByte.MatchString(p) {
			return nil, fmt.Errorf("invalid SecureOn byte %q", p)
		}
		v, _ := strconv.ParseUint(p, 16, 8)
		out[i] = byte(v)
	}
	return out, nil
}
