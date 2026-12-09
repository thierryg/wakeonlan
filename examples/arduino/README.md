# Arduino Wake-on-LAN sender — build, flash and wiring

Sketch: `wol_w5500/wol_w5500.ino` — sends a 102-byte Magic Packet over a
W5500/W5100 Ethernet shield or module.

## Hardware

| Part | Notes |
|---|---|
| Arduino Uno / Nano / Mega | any AVR board; Mega if you need more RAM |
| W5500 Ethernet module (or shield) | preferred; hardware TCP/IP, SPI |
| (alt) ENC28J60 | cheaper, needs `UIPEthernet`, more CPU/RAM |

### Wiring (W5500 ↔ Arduino Uno, SPI)

| W5500 pin | Arduino Uno pin |
|---|---|
| MOSI | D11 |
| MISO | D12 |
| SCLK | D13 |
| SCS (CS) | D10 |
| RST | RESET (or a GPIO) |
| VCC | 3.3 V (module is 3.3 V logic; shields handle level shifting) |
| GND | GND |

On a Mega the hardware SPI pins are D51/D50/D52 with CS on D53 (shields map
automatically). Give the module a clean 3.3 V supply; brown-outs cause DHCP
failures.

## Build and flash with the Arduino IDE

1. Install the Arduino IDE 2.x.
2. The `Ethernet` library is bundled; for some bare W5500 modules install
   `Ethernet2` or `Ethernet3` via **Tools → Manage Libraries**.
3. Edit `targetMac[]` (the host to wake) and `localMac[]` in the sketch.
4. **Tools → Board** = your Arduino; select the serial **Port**.
5. Click **Upload**. Open the Serial Monitor at 115200 baud to see
   `Magic packet sent`.

## Build and flash with arduino-cli (headless / CI)

```bash
# install the core and library once
arduino-cli core update-index
arduino-cli core install arduino:avr
arduino-cli lib install Ethernet

# compile and upload (adjust FQBN and port)
arduino-cli compile  --fqbn arduino:avr:uno wol_w5500
arduino-cli upload -p /dev/ttyACM0 --fqbn arduino:avr:uno wol_w5500
arduino-cli monitor -p /dev/ttyACM0 -c baudrate=115200
```

## Troubleshooting

- **DHCP fails** → the sketch falls back to a static IP; set one that fits your
  subnet, and check the 3.3 V supply and the CS pin.
- **No packet on the wire** → confirm with `tcpdump -i eth0 'udp port 9'` on
  another host; verify the broadcast address matches the target's subnet.
- **ENC28J60** → replace `#include <Ethernet.h>` with `#include <UIPEthernet.h>`
  (API-compatible); expect higher RAM use.
