// wol_wifi.ino - ESP32 Wi-Fi Wake-on-LAN sender with a tiny HTTP API.
//
// GET /wake?token=SECRET  -> sends a Magic Packet to TARGET_MAC (broadcast).
// Put this ESP32 on a trusted management SSID only. The token is a weak control
// (cleartext over HTTP); for anything real, terminate TLS upstream or use the
// hardened Raspberry Pi gateway (Chapter 7.1 / 6.11) instead.
//
// Board: ESP32 (Arduino-ESP32 core 3.x). EXPERIMENTAL; syntax-reviewed only.
#include <WiFi.h>
#include <WiFiUdp.h>
#include <WebServer.h>

const char *SSID     = "mgmt-ssid";
const char *PASSWORD = "change-me";
const char *TOKEN    = "change-this-token";
uint8_t TARGET_MAC[6] = { 0x00, 0x11, 0x22, 0x33, 0x44, 0x55 };
const uint16_t WOL_PORT = 9;

WiFiUDP udp;
WebServer server(80);

void sendMagicPacket(const uint8_t *mac) {
  uint8_t packet[102];
  memset(packet, 0xFF, 6);
  for (int rep = 0; rep < 16; rep++) memcpy(packet + 6 + rep * 6, mac, 6);
  IPAddress bcast(255, 255, 255, 255);
  udp.beginPacket(bcast, WOL_PORT);
  udp.write(packet, sizeof(packet));
  udp.endPacket();
}

void handleWake() {
  if (!server.hasArg("token") || server.arg("token") != TOKEN) {
    server.send(401, "text/plain", "unauthorized\n");
    return;
  }
  sendMagicPacket(TARGET_MAC);
  server.send(202, "text/plain", "accepted\n");
}

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  WiFi.begin(SSID, PASSWORD);
  while (WiFi.status() != WL_CONNECTED) { delay(300); Serial.print('.'); }
  Serial.print("\nIP: "); Serial.println(WiFi.localIP());
  udp.begin(WOL_PORT);
  server.on("/wake", handleWake);
  server.begin();
}

void loop() { server.handleClient(); }
