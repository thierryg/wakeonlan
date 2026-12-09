#!/usr/bin/env python3
"""mkillust.py - generate the Wake-on-LAN illustrations as SVG files.

  ill-magicpacket.svg   the 102-byte Magic Packet to scale (sync + 16x MAC + SecureOn)
  ill-encapsulation.svg Ethernet / IPv4 / UDP encapsulation of the payload
  ill-acpi.svg          ACPI global/sleep states S0..S5/G3 and WoL availability
  ill-power.svg         ATX power: 5VSB keeps the NIC alive while the host is off

Usage: mkillust.py OUTPUT_DIR   (standard library only)
"""
import os
import sys

FONT = "DejaVu Sans, Liberation Sans, Arial, sans-serif"
BLUE, DARK, GREEN, ORANGE, RED, GRAY, PURPLE = (
    "#4a6fa5", "#2c4a75", "#4a8a4a", "#b5852b", "#a54a4a", "#8a96a8", "#7a5aa5")


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}"><title>{title}</title>\n' + "\n".join(body) + "\n</svg>\n")


def text(x, y, s, size=10, anchor="start", color="#1d1d1f", weight="normal", italic=False):
    st = ' font-style="italic"' if italic else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{color}" '
            f'font-weight="{weight}"{st}>{s}</text>')


def rect(x, y, w, h, fill, stroke=None, op=1.0, rx=2):
    s = f' stroke="{stroke}" stroke-width="1.1"' if stroke else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" fill-opacity="{op}"{s}/>'


def magicpacket():
    w, h = 980, 300
    b = [text(w / 2, 24, "The Magic Packet: 102 bytes (6x 0xFF + target MAC x16), + optional SecureOn",
              13, "middle", DARK, "bold")]
    x0, y0 = 40, 56
    cell = (w - 80) / 51.0            # draw 51 cells per row, 2 rows ~ 102 bytes
    # row 1: sync (6) + MAC reps 1..7.5
    # We draw the first 6 FF, then show MAC repeated; label groups.
    x = x0
    # 6x FF
    for _ in range(6):
        b.append(rect(x, y0, cell - 1, 26, RED, RED, 0.25))
        b.append(text(x + cell / 2, y0 + 17, "FF", 8, "middle", RED, "bold"))
        x += cell
    b.append(text(x0 + 3 * cell, y0 - 6, "synchronization: 6 x 0xFF", 9.5, "middle", RED))
    # 16 MAC repeats across the rest of row1 and row2
    reps_row1 = 7
    labelled = False
    for r in range(reps_row1):
        for k in range(6):
            col = BLUE if k % 2 == 0 else "#6a8cc0"
            b.append(rect(x, y0, cell - 1, 26, col, BLUE, 0.22))
            if not labelled:
                b.append(text(x + cell / 2, y0 + 17, "MAC", 7, "middle", BLUE, "bold"))
            x += cell
        labelled = True
    b.append(text(x0 + 9 * cell, y0 + 44, "target MAC (6 bytes) repeated 16 times", 9.5, "middle", BLUE))
    # row 2
    y1 = y0 + 70
    x = x0
    for r in range(9):          # remaining 9 reps
        for k in range(6):
            col = BLUE if k % 2 == 0 else "#6a8cc0"
            b.append(rect(x, y1, cell - 1, 26, col, BLUE, 0.22))
            x += cell
    # SecureOn
    for _ in range(4):
        b.append(rect(x, y1, cell - 1, 26, PURPLE, PURPLE, 0.3))
        b.append(text(x + cell / 2, y1 + 17, "pw", 7, "middle", PURPLE, "bold"))
        x += cell
    b.append(text(x - 2 * cell, y1 + 44, "optional SecureOn password (4 or 6 bytes)", 9, "middle", PURPLE))
    b.append(text(w / 2, 240, "Total: 102 bytes (no SecureOn), 106 or 108 bytes with it. No checksum, no sequence, no auth.",
                  10, "middle", GRAY, italic=True))
    b.append(text(w / 2, 262, "Example: FF FF FF FF FF FF  DE AD BE EF 12 34  DE AD BE EF 12 34 ... (x16)",
                  9.5, "middle", DARK))
    return svg(w, h, b, "Magic Packet layout")


def encapsulation():
    w, h = 980, 240
    b = [text(w / 2, 24, "Encapsulation: the 102-byte payload inside UDP, IPv4 and an Ethernet broadcast frame",
              12.5, "middle", DARK, "bold")]
    layers = [
        ("Ethernet header", "dst = ff:ff:ff:ff:ff:ff (broadcast) | src | type 0x0800", RED, 0.12, 860),
        ("IPv4 header", "dst = 255.255.255.255 or subnet broadcast | proto 17 (UDP)", ORANGE, 0.12, 760),
        ("UDP header", "dst port 9 (or 7) | src port | length | checksum", GREEN, 0.14, 640),
        ("Magic Packet payload", "6x 0xFF + target MAC x16 (+ SecureOn)", BLUE, 0.2, 500),
    ]
    x0, y = 60, 52
    for name, detail, col, op, bw in layers:
        xc = x0 + (860 - bw) / 2
        b.append(rect(xc, y, bw, 38, col, col, op))
        b.append(text(xc + 10, y + 16, name, 10.5, "start", col, "bold"))
        b.append(text(xc + 10, y + 31, detail, 9, "start", DARK))
        y += 44
    b.append(text(w / 2, y + 6, "The NIC matches the 0xFF x6 + its own MAC x16 pattern anywhere in the frame payload.",
                  9.5, "middle", GRAY, italic=True))
    return svg(w, h, b, "Encapsulation")


def acpi():
    w, h = 980, 300
    b = [text(w / 2, 24, "ACPI states and Wake-on-LAN: WoL needs the NIC kept powered by 5VSB",
              12.5, "middle", DARK, "bold")]
    rows = [
        ("S0 / S0ix", "working / modern standby", "N/A (already on)", GREEN),
        ("S3", "suspend to RAM (sleep)", "usually works", GREEN),
        ("S4", "suspend to disk (hibernate)", "often works", ORANGE),
        ("S5", "soft off (shutdown)", "works IF enabled in BIOS + NIC", ORANGE),
        ("G3 + ErP/EuP on", "mechanical off / deep off", "typically FAILS (NIC loses 5VSB)", RED),
    ]
    x0, y = 60, 56
    b.append(rect(x0, y, 860, 24, GRAY, GRAY, 0.12))
    b.append(text(x0 + 10, y + 16, "state", 10, "start", DARK, "bold"))
    b.append(text(x0 + 180, y + 16, "meaning", 10, "start", DARK, "bold"))
    b.append(text(x0 + 500, y + 16, "WoL availability", 10, "start", DARK, "bold"))
    y += 30
    for st, mean, wol, col in rows:
        b.append(rect(x0, y, 860, 34, col, col, 0.12))
        b.append(text(x0 + 10, y + 21, st, 10.5, "start", col, "bold"))
        b.append(text(x0 + 180, y + 21, mean, 10, "start", DARK))
        b.append(text(x0 + 500, y + 21, wol, 10, "start", DARK))
        y += 40
    return svg(w, h, b, "ACPI states and WoL")


def power():
    w, h = 980, 320
    b = [text(w / 2, 24, "Why a powered-off PC can wake: the 5V standby rail (5VSB) keeps the NIC alive",
              12.5, "middle", DARK, "bold")]

    def box(x, y, bw, bh, label, col, op=0.14):
        out = [rect(x, y, bw, bh, col, col, op)]
        for i, ln in enumerate(label.split("\n")):
            out.append(text(x + bw / 2, y + 18 + 14 * i, ln, 9.5, "middle", col if i == 0 else DARK,
                            "bold" if i == 0 else "normal"))
        return out

    b += box(60, 70, 150, 70, "ATX PSU\n+5VSB always on\n(while AC present)", RED)
    b += box(60, 180, 150, 60, "Main rails\n(off in S5)", GRAY)
    b += box(300, 70, 160, 70, "Mainboard\nstandby domain\n(PCH/chipset)", ORANGE)
    b += box(540, 70, 160, 70, "NIC\naux power +\nPHY listening", BLUE)
    b += box(790, 70, 140, 70, "Magic Packet\narrives on the\nwire", GREEN)
    b += box(300, 180, 400, 60, "PME# asserted -> chipset wakes -> PSU PS_ON# -> main rails up -> boot", PURPLE)

    def arrow(x1, y1, x2, y2, lbl=""):
        out = [f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{DARK}" stroke-width="1.4" marker-end="url(#a)"/>']
        if lbl:
            out.append(text((x1 + x2) / 2, (y1 + y2) / 2 - 4, lbl, 8.5, "middle", DARK))
        return out

    b.insert(1, f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{DARK}"/></marker></defs>')
    b += arrow(210, 105, 300, 105, "5VSB")
    b += arrow(460, 105, 540, 105, "aux")
    b += arrow(790, 105, 700, 105)
    b += arrow(620, 140, 500, 180, "PME#")
    b += arrow(210, 210, 300, 210)
    b += arrow(500, 180, 135, 180, "PS_ON#")
    b.append(text(w / 2, 285, "If ErP/EuP cuts 5VSB in deep off, the NIC is unpowered and WoL cannot work.",
                  9.5, "middle", GRAY, italic=True))
    return svg(w, h, b, "ATX standby power and WoL")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    for name, fn in (("ill-magicpacket", magicpacket), ("ill-encapsulation", encapsulation),
                     ("ill-acpi", acpi), ("ill-power", power)):
        with open(os.path.join(outdir, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(fn())


if __name__ == "__main__":
    main()
