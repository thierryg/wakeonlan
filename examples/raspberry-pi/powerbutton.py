#!/usr/bin/env python3
"""powerbutton.py - pulse a motherboard PWR_SW via an optocoupler on a Pi GPIO.

Wiring (ELECTRICAL SAFETY): Pi GPIO -> [330 ohm] -> optocoupler LED -> GND; the
optocoupler's isolated output side goes across the motherboard PWR_SW header.
Never connect a GPIO pin directly to the motherboard. The GPIO only ever drives
the LED side; isolation protects both boards.

    sudo powerbutton.py --pin 17 --ms 300        # a normal press (power on / shutdown)

A ~300 ms pulse emulates a press. A multi-second hold forces power off and is
intentionally NOT exposed here (see Chapter 7.3).
"""
import argparse, sys, time

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pin", type=int, default=17, help="BCM pin driving the optocoupler")
    ap.add_argument("--ms", type=int, default=300, help="pulse width (120-500 ms typical)")
    args = ap.parse_args()
    if not 50 <= args.ms <= 1000:
        sys.exit("refusing a pulse outside 50-1000 ms (avoid accidental forced-off)")
    try:
        from gpiozero import LED          # gpiozero handles fail-safe cleanup
    except ImportError:
        sys.exit("install gpiozero: sudo apt install python3-gpiozero")
    btn = LED(args.pin)                    # starts LOW (released) by default
    btn.on(); time.sleep(args.ms / 1000.0); btn.off()
    print(f"pulsed PWR_SW via GPIO{args.pin} for {args.ms} ms")

if __name__ == "__main__":
    main()
