// wol_w5500.ino - Wake-on-LAN Magic Packet sender for Arduino + W5500/W5100.
//
// Hardware: Arduino Uno/Mega/Nano + an Ethernet shield or W5500 module on SPI
// (default CS on pin 10). Sends a 102-byte Magic Packet as a UDP broadcast.
//
// Libraries: Ethernet (built-in) or Ethernet2/Ethernet3 for some W5500 modules.
// EXPERIMENTAL on this book's test host (no Arduino toolchain); syntax-reviewed.
#include <SPI.h>
#include <Ethernet.h>
#include <EthernetUdp.h>

byte localMac[]  = { 0xDE, 0xAD, 0xBE, 0xEF, 0xFE, 0xED };   // this board's MAC
byte targetMac[] = { 0x00, 0x11, 0x22, 0x33, 0x44, 0x55 };   // host to wake
IPAddress broadcastIp(255, 255, 255, 255);
const uint16_t WOL_PORT = 9;

EthernetUDP udp;

void sendMagicPacket(const byte *mac) {
  byte packet[102];
  for (int i = 0; i < 6; i++) packet[i] = 0xFF;          // sync stream
  for (int rep = 0; rep < 16; rep++)                     // MAC x16
    memcpy(packet + 6 + rep * 6, mac, 6);
  udp.beginPacket(broadcastIp, WOL_PORT);
  udp.write(packet, sizeof(packet));
  udp.endPacket();
}

void setup() {
  Serial.begin(115200);
  if (Ethernet.begin(localMac) == 0) {                   // DHCP
    Serial.println("DHCP failed; set a static IP");
    Ethernet.begin(localMac, IPAddress(192, 168, 1, 77));
  }
  udp.begin(WOL_PORT);
  delay(500);
  sendMagicPacket(targetMac);
  Serial.println("Magic packet sent");
}

void loop() {
  // Example: re-send every 60 s, or trigger from a button / serial command.
  delay(60000);
  sendMagicPacket(targetMac);
}
