# ESP32 / ESP8266 Wake-on-LAN projects — build, flash and wiring

Sketches:
- `wol_wifi/wol_wifi.ino` — Wi-Fi Magic Packet sender with a token-protected
  `GET /wake` HTTP endpoint.
- `powerbutton/powerbutton.ino` — isolated motherboard power-button controller
  (`GET /press`) driving an optocoupler.

## Toolchain A — arduino-cli with the ESP32 core (simplest)

```bash
arduino-cli config init
arduino-cli config add board_manager.additional_urls \
  https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
arduino-cli core update-index
arduino-cli core install esp32:esp32           # Arduino-ESP32 3.x

# compile + flash the Wi-Fi sender (pick your board's FQBN; esp32:esp32:esp32 is generic)
arduino-cli compile --fqbn esp32:esp32:esp32 wol_wifi
arduino-cli upload -p /dev/ttyUSB0 --fqbn esp32:esp32:esp32 wol_wifi
arduino-cli monitor -p /dev/ttyUSB0 -c baudrate=115200
```

For ESP8266 use the core URL
`https://arduino.esp8266.com/stable/package_esp8266com_index.json`, core
`esp8266:esp8266`, and FQBN `esp8266:esp8266:nodemcuv2`; replace `WiFi.h`/
`WebServer.h` with `ESP8266WiFi.h`/`ESP8266WebServer.h`.

## Toolchain B — ESP-IDF (for TLS / OTA / production)

The sketches are Arduino-framework; to build them under ESP-IDF 5.x use the
`arduino-esp32` component or PlatformIO (`platformio.ini` with
`framework = arduino`, `platform = espressif32`). ESP-IDF is the route when you
need mutual TLS, signed OTA, secure boot and flash encryption.

## Configuration before flashing

Edit the top of each sketch:
- `SSID` / `PASSWORD` — a **management** SSID only.
- `TOKEN` — a long random string. Note it is sent in cleartext over HTTP; put
  the device behind a TLS reverse proxy, or prefer the Raspberry Pi gateway
  (Chapter 6.11) for anything exposed.
- `wol_wifi`: `TARGET_MAC`. `powerbutton`: `OPTO_PIN`, `PULSE_MS`, `MIN_GAP_MS`.

## Power-button wiring (powerbutton.ino) — ELECTRICAL SAFETY

```
ESP32 GPIO23 ---[330 ohm]---|>|--- optocoupler LED anode
                              optocoupler LED cathode --- ESP32 GND
optocoupler transistor (isolated) --- across motherboard PWR_SW header
```

Never wire a GPIO directly to the motherboard. The optocoupler (e.g. PC817)
isolates the two sides; the GPIO only drives the LED. A ~300 ms pulse = a
press; the firmware refuses presses closer than `MIN_GAP_MS` and starts LOW on
boot (fail-safe). A 4 s+ hold would force power off — intentionally not exposed.

## OTA and recovery

Use the Arduino-ESP32 `ArduinoOTA`/`Update` libraries with an OTA password and,
for production, signed images over TLS. Always keep a physical recovery path
(USB-UART reflash) and a factory-reset procedure.

## Troubleshooting

- **Wi-Fi never connects** → check SSID/PASSWORD and 2.4 GHz availability; the
  serial monitor prints dots until associated.
- **`/wake` returns 401** → token mismatch.
- **Upload fails** → hold BOOT/IO0 while uploading on some boards; verify the
  USB-UART port and that no monitor holds it open.
