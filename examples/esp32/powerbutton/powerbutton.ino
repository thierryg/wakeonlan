// powerbutton.ino - ESP32 isolated motherboard power-button controller.
//
// Drives an OPTOCOUPLER (e.g. PC817) whose output is wired across the
// motherboard's front-panel PWR_SW header. A short pulse = a button "press"
// (power on, or graceful shutdown). A long hold = a forced power-off; this
// firmware deliberately exposes only a short pulse to avoid accidental
// hard-offs (see Chapter 7.3).
//
// ELECTRICAL SAFETY: never wire an ESP32 GPIO directly to the motherboard.
// The optocoupler provides galvanic isolation; a series resistor limits the
// LED current. PWR_SW is a low-voltage momentary contact, but isolation
// protects both boards from ground loops and mistakes.
//
// GPIO -> [330 ohm] -> optocoupler LED anode; LED cathode -> GND.
// Optocoupler transistor -> across PWR_SW pins (observe polarity).
#include <WiFi.h>
#include <WebServer.h>

const char *SSID = "mgmt-ssid", *PASSWORD = "change-me", *TOKEN = "change-this";
const int   OPTO_PIN   = 23;     // GPIO driving the optocoupler LED
const int   PULSE_MS   = 300;    // ~300 ms = a normal button press
const int   MIN_GAP_MS = 5000;   // refuse presses faster than this (debounce/safety)

WebServer server(80);
unsigned long lastPress = 0;

void pressButton(int ms) {
  digitalWrite(OPTO_PIN, HIGH);   // energize optocoupler LED -> closes contact
  delay(ms);
  digitalWrite(OPTO_PIN, LOW);    // release
}

void handlePress() {
  if (!server.hasArg("token") || server.arg("token") != TOKEN) {
    server.send(401, "text/plain", "unauthorized\n"); return;
  }
  if (millis() - lastPress < MIN_GAP_MS) {
    server.send(429, "text/plain", "too soon\n"); return;
  }
  lastPress = millis();
  pressButton(PULSE_MS);
  server.send(202, "text/plain", "pressed\n");
}

void setup() {
  pinMode(OPTO_PIN, OUTPUT);
  digitalWrite(OPTO_PIN, LOW);     // fail-safe: never assert on boot
  WiFi.mode(WIFI_STA); WiFi.begin(SSID, PASSWORD);
  while (WiFi.status() != WL_CONNECTED) delay(300);
  server.on("/press", handlePress);
  server.begin();
}

void loop() { server.handleClient(); }
