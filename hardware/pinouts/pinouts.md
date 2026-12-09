# Pinouts

## ATX 24-pin (power-relevant signals)
- Pin 8  PWR_OK (gray)
- Pin 9  +5VSB  (purple)  — always on when AC present
- Pin 16 PS_ON# (green)   — pull to GND to turn the supply on
- Pin 15/17/... GND (black)

## Front-panel PWR_SW
A momentary, low-voltage contact pair. Shorting them = a button press. Pulse
~200–500 ms = press; 4 s+ hold = forced power-off (avoid).

## W5500 ↔ Arduino Uno (SPI)
MOSI→D11, MISO→D12, SCLK→D13, SCS→D10, RST→RESET, VCC→3.3V, GND→GND.
(Mega: 51/50/52, CS 53.)

## ENC28J60 ↔ Arduino (SPI)
Same SPI pins as W5500; library = UIPEthernet. Heavier RAM/CPU use.

## Optocoupler power-button (PC817)
MCU GPIO →[330Ω]→ LED anode (pin 1); LED cathode (pin 2) → MCU GND.
Transistor collector (pin 4)/emitter (pin 3) → across PWR_SW (observe polarity).
Never connect a GPIO directly to the motherboard header.
