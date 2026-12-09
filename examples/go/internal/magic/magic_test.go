package magic

import (
	"bytes"
	"net"
	"testing"
)

func TestBuild(t *testing.T) {
	mac, _ := net.ParseMAC("de:ad:be:ef:12:34")
	pkt := Build(mac, nil)
	if len(pkt) != 102 {
		t.Fatalf("len = %d, want 102", len(pkt))
	}
	if !bytes.Equal(pkt[:6], []byte{0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF}) {
		t.Fatal("missing 6-byte 0xFF sync")
	}
	for rep := 0; rep < 16; rep++ {
		if !bytes.Equal(pkt[6+rep*6:12+rep*6], mac) {
			t.Fatalf("MAC repetition %d wrong", rep)
		}
	}
}

func TestSecureOn(t *testing.T) {
	mac, _ := net.ParseMAC("de:ad:be:ef:12:34")
	pw, err := ParseSecureOn("11:22:33:44")
	if err != nil || len(pw) != 4 {
		t.Fatalf("parse 4-byte: %v", err)
	}
	if len(Build(mac, pw)) != 106 {
		t.Fatal("4-byte SecureOn should give 106")
	}
	if _, err := ParseSecureOn("11:22:33"); err == nil {
		t.Fatal("3-byte SecureOn should be rejected")
	}
}
