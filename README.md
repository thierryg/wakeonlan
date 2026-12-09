# Wake-on-LAN and Remote Power Management on GNU/Linux

A complete, example-driven technical reference covering the Wake-on-LAN (WoL)
ecosystem end to end: the Magic Packet protocol, Ethernet and ACPI hardware, NIC
and motherboard compatibility, the Linux kernel and `ethtool`, **client (sender)
and server (receiver)** implementations in C, C++, x86-64 assembly, Python, Go,
Rust and Bash, Raspberry Pi / Arduino / ESP32 projects, enterprise deployment,
automation, and cybersecurity (capture, detection, hardening, incident
response).

The canonical source is `docs/wol-technical-reference.md`; the build produces a
single self-contained PDF.

## Highlights

- **Protocol in depth** — the 102-byte Magic Packet byte-by-byte, full
  encapsulation, an end-to-end delivery sequence diagram, and a clear answer to
  *"is there a secure version?"* (SecureOn and the real options).
- **Client and server** — seven-language senders *and* a Magic Packet
  listener/parser plus an authenticated HTTP gateway (token/allowlist/rate-limit/
  audit). All senders and both servers were compiled and run.
- **Capture & analysis** — capture with `tcpdump`, dissect from a `pcap` with
  `tshark` (real output; sample pcap included).
- **Embedded** — Arduino + W5500 and ESP32 Wi-Fi senders, an ESP32/Pi isolated
  power-button controller, with build/flash guides.
- **Security** — threat model, Zeek/Suricata/nftables rules, hardening
  checklist, incident-response runbook.

## Build the PDF

```bash
make            # -> output/wake-on-lan-complete-technical-reference.pdf
```

Requirements: `pandoc`, Graphviz (`dot`), Python 3, and Chrome/Chromium (or
WeasyPrint) for HTML→PDF. Diagrams (`docs/diagrams/*.dot`, `*.seq`) and the
illustrations (`docs/mkillust.py`) are rendered automatically;
`<!-- include-code -->` markers inline the example files.

## Validate the examples

```bash
make test       # C, C++, assembly, Python, Go, Bash senders + servers
make test-rust  # Rust (separate: longer compile)
```

## Layout

```
docs/      the book (Markdown), diagrams, illustrations, build pipeline
examples/  c cpp asm python go rust bash  (senders) + python/go servers
           arduino esp32 raspberry-pi     (embedded, with READMEs)
security/  threat model, detection rules, hardening checklist, IR runbook
hardware/  compatibility matrix, bills of materials, pinouts
scripts/   sample-pcap generator
tests/     wol-sample.pcap (for the tshark walkthrough)
```

## Scope and safety

Offensive material is framed for **authorized testing in an isolated lab**.
Electrical projects use galvanic isolation and give no exposed-mains wiring.
Build locally; this repository is not pushed anywhere by default.
