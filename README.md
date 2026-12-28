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

## Contents

Links open the matching section of [`docs/wol-technical-reference.md`](docs/wol-technical-reference.md).

- [About This Reference](docs/wol-technical-reference.md#about-this-reference)
  - [How claims are marked](docs/wol-technical-reference.md#how-claims-are-marked)
  - [Versions used](docs/wol-technical-reference.md#versions-used)
  - [Structure](docs/wol-technical-reference.md#structure)
- [Part 1 — History and Fundamentals of Remote Wake-Up](docs/wol-technical-reference.md#part-1--history-and-fundamentals-of-remote-wake-up)
  - [1.1 Why remote wake-up exists](docs/wol-technical-reference.md#11-why-remote-wake-up-exists)
  - [1.2 A timeline of remote power technologies](docs/wol-technical-reference.md#12-a-timeline-of-remote-power-technologies)
  - [1.3 A taxonomy of wake mechanisms](docs/wol-technical-reference.md#13-a-taxonomy-of-wake-mechanisms)
- [Part 2 — The Wake-on-LAN Protocol, in Depth](docs/wol-technical-reference.md#part-2--the-wake-on-lan-protocol-in-depth)
  - [2.1 The Magic Packet, byte by byte](docs/wol-technical-reference.md#21-the-magic-packet-byte-by-byte)
  - [2.2 Encapsulation: how the 102 bytes reach the wire](docs/wol-technical-reference.md#22-encapsulation-how-the-102-bytes-reach-the-wire)
  - [2.3 The end-to-end wake sequence](docs/wol-technical-reference.md#23-the-end-to-end-wake-sequence)
  - [2.4 Why WoL is neither authenticated nor encrypted](docs/wol-technical-reference.md#24-why-wol-is-neither-authenticated-nor-encrypted)
  - [2.5 SecureOn — and why it is not a security mechanism](docs/wol-technical-reference.md#25-secureon--and-why-it-is-not-a-security-mechanism)
  - [2.6 So is there a *secure* way to do remote power-on?](docs/wol-technical-reference.md#26-so-is-there-a-secure-way-to-do-remote-power-on)
  - [2.7 Related standards and where each claim comes from](docs/wol-technical-reference.md#27-related-standards-and-where-each-claim-comes-from)
- [Part 3 — Hardware Architecture and Power](docs/wol-technical-reference.md#part-3--hardware-architecture-and-power)
  - [3.1 Network interface controllers and their WoL capabilities](docs/wol-technical-reference.md#31-network-interface-controllers-and-their-wol-capabilities)
  - [3.2 Motherboards and platforms](docs/wol-technical-reference.md#32-motherboards-and-platforms)
  - [3.3 ATX power: how a powered-off PC still listens](docs/wol-technical-reference.md#33-atx-power-how-a-powered-off-pc-still-listens)
  - [3.4 ACPI power states and WoL availability](docs/wol-technical-reference.md#34-acpi-power-states-and-wol-availability)
  - [3.5 Wake-on-Wireless-LAN (WoWLAN)](docs/wol-technical-reference.md#35-wake-on-wireless-lan-wowlan)
- [Part 4 — Hardware Inventory and Reference Labs](docs/wol-technical-reference.md#part-4--hardware-inventory-and-reference-labs)
  - [4.1 How to read a compatibility claim](docs/wol-technical-reference.md#41-how-to-read-a-compatibility-claim)
  - [4.2 Compatibility matrix (representative)](docs/wol-technical-reference.md#42-compatibility-matrix-representative)
  - [4.3 Three reference laboratories](docs/wol-technical-reference.md#43-three-reference-laboratories)
- [Part 5 — Software Stack and Operating-System Integration](docs/wol-technical-reference.md#part-5--software-stack-and-operating-system-integration)
  - [5.1 The layers, from firmware to userspace](docs/wol-technical-reference.md#51-the-layers-from-firmware-to-userspace)
  - [5.2 The Linux kernel WoL model — LINUX](docs/wol-technical-reference.md#52-the-linux-kernel-wol-model--linux)
  - [5.3 Enabling WoL on the major distributions](docs/wol-technical-reference.md#53-enabling-wol-on-the-major-distributions)
  - [5.4 Diagnostic commands and what their output means](docs/wol-technical-reference.md#54-diagnostic-commands-and-what-their-output-means)
- [Part 6 — Implementations: the Client (Sender) and the Server (Receiver)](docs/wol-technical-reference.md#part-6--implementations-the-client-sender-and-the-server-receiver)
  - [Client side (§6.1–6.9)](docs/wol-technical-reference.md#client-side-6169)
  - [6.1 C (POSIX)](docs/wol-technical-reference.md#61-c-posix)
  - [6.2 C++ (C++17, RAII)](docs/wol-technical-reference.md#62-c-c17-raii)
  - [6.3 x86-64 assembly (Linux, no libc)](docs/wol-technical-reference.md#63-x86-64-assembly-linux-no-libc)
  - [6.4 Python 3](docs/wol-technical-reference.md#64-python-3)
  - [6.5 Go](docs/wol-technical-reference.md#65-go)
  - [6.6 Rust](docs/wol-technical-reference.md#66-rust)
  - [6.7 Bash](docs/wol-technical-reference.md#67-bash)
  - [6.8 Cross-language comparison](docs/wol-technical-reference.md#68-cross-language-comparison)
  - [6.9 A common test procedure](docs/wol-technical-reference.md#69-a-common-test-procedure)
  - [Server side (§6.10–6.12)](docs/wol-technical-reference.md#server-side-610612)
  - [6.10 Server: a Magic Packet listener/parser](docs/wol-technical-reference.md#610-server-a-magic-packet-listenerparser)
  - [6.11 Server: an authenticated WoL gateway](docs/wol-technical-reference.md#611-server-an-authenticated-wol-gateway)
  - [6.12 Client and server together](docs/wol-technical-reference.md#612-client-and-server-together)
- [Part 7 — Raspberry Pi, Arduino, ESP32 and DIY Projects](docs/wol-technical-reference.md#part-7--raspberry-pi-arduino-esp32-and-diy-projects)
  - [7.1 Raspberry Pi as a WoL controller and gateway](docs/wol-technical-reference.md#71-raspberry-pi-as-a-wol-controller-and-gateway)
  - [7.2 Arduino / ESP32 Magic Packet senders](docs/wol-technical-reference.md#72-arduino--esp32-magic-packet-senders)
  - [7.3 DIY physical power control](docs/wol-technical-reference.md#73-diy-physical-power-control)
  - [7.4 Building, flashing and documenting the embedded projects](docs/wol-technical-reference.md#74-building-flashing-and-documenting-the-embedded-projects)
  - [7.5 DIY option comparison](docs/wol-technical-reference.md#75-diy-option-comparison)
- [Part 8 — Network Architecture and Enterprise Deployment](docs/wol-technical-reference.md#part-8--network-architecture-and-enterprise-deployment)
  - [8.1 The core constraint: broadcast domains](docs/wol-technical-reference.md#81-the-core-constraint-broadcast-domains)
  - [8.2 Deployment patterns](docs/wol-technical-reference.md#82-deployment-patterns)
  - [8.3 Configuring the network safely](docs/wol-technical-reference.md#83-configuring-the-network-safely)
- [Part 9 — Automation, Monitoring and Infrastructure as Code](docs/wol-technical-reference.md#part-9--automation-monitoring-and-infrastructure-as-code)
  - [9.1 Waking one or many machines](docs/wol-technical-reference.md#91-waking-one-or-many-machines)
  - [9.2 Ansible](docs/wol-technical-reference.md#92-ansible)
  - [9.3 Scheduling and event-driven wake](docs/wol-technical-reference.md#93-scheduling-and-event-driven-wake)
  - [9.4 Monitoring and inventory](docs/wol-technical-reference.md#94-monitoring-and-inventory)
  - [9.5 An authenticated WoL API, end to end](docs/wol-technical-reference.md#95-an-authenticated-wol-api-end-to-end)
- [Part 10 — Cybersecurity: Threats, Capture, Detection and Hardening](docs/wol-technical-reference.md#part-10--cybersecurity-threats-capture-detection-and-hardening)
  - [10.1 Threat model](docs/wol-technical-reference.md#101-threat-model)
  - [10.2 Security weaknesses, intrinsic vs. deployment](docs/wol-technical-reference.md#102-security-weaknesses-intrinsic-vs-deployment)
  - [10.3 Capturing WoL frames with tcpdump and Wireshark](docs/wol-technical-reference.md#103-capturing-wol-frames-with-tcpdump-and-wireshark)
  - [10.4 Attack scenarios (defensive framing)](docs/wol-technical-reference.md#104-attack-scenarios-defensive-framing)
  - [10.5 Detection engineering](docs/wol-technical-reference.md#105-detection-engineering)
  - [10.6 Hardening baseline](docs/wol-technical-reference.md#106-hardening-baseline)
  - [10.7 Incident response](docs/wol-technical-reference.md#107-incident-response)
- [Part 11 — Alternatives and Complementary Technologies](docs/wol-technical-reference.md#part-11--alternatives-and-complementary-technologies)
- [Part 12 — Practical Laboratories](docs/wol-technical-reference.md#part-12--practical-laboratories)
- [Part 13 — Troubleshooting and Diagnostics](docs/wol-technical-reference.md#part-13--troubleshooting-and-diagnostics)
  - [13.1 WoL works from suspend (S3) but not from shutdown (S5)](docs/wol-technical-reference.md#131-wol-works-from-suspend-s3-but-not-from-shutdown-s5)
  - [13.2 WoL works on one NIC but not another](docs/wol-technical-reference.md#132-wol-works-on-one-nic-but-not-another)
  - [13.3 WoL works only after enabling a BIOS setting](docs/wol-technical-reference.md#133-wol-works-only-after-enabling-a-bios-setting)
  - [13.4 WoL setting is lost after reboot, or NetworkManager resets it](docs/wol-technical-reference.md#134-wol-setting-is-lost-after-reboot-or-networkmanager-resets-it)
  - [13.5 WoL stops working after a kernel or distribution upgrade](docs/wol-technical-reference.md#135-wol-stops-working-after-a-kernel-or-distribution-upgrade)
  - [13.6 Magic Packet reaches the network but not the target](docs/wol-technical-reference.md#136-magic-packet-reaches-the-network-but-not-the-target)
  - [13.7 VLAN or Wi-Fi restrictions](docs/wol-technical-reference.md#137-vlan-or-wi-fi-restrictions)
  - [13.8 USB Ethernet adapter won't wake](docs/wol-technical-reference.md#138-usb-ethernet-adapter-wont-wake)
  - [13.9 Embedded controller issues](docs/wol-technical-reference.md#139-embedded-controller-issues)
  - [13.10 A general WoL diagnostic sequence](docs/wol-technical-reference.md#1310-a-general-wol-diagnostic-sequence)
- [Part 14 — Technical Reference and Appendices](docs/wol-technical-reference.md#part-14--technical-reference-and-appendices)
  - [Appendix A — Command reference](docs/wol-technical-reference.md#appendix-a--command-reference)
  - [Appendix B — Packet reference](docs/wol-technical-reference.md#appendix-b--packet-reference)
  - [Appendix C — Hardware reference](docs/wol-technical-reference.md#appendix-c--hardware-reference)
  - [Appendix D — Software source code](docs/wol-technical-reference.md#appendix-d--software-source-code)
  - [Appendix E — Glossary](docs/wol-technical-reference.md#appendix-e--glossary)
  - [Appendix F — Bibliography (primary sources)](docs/wol-technical-reference.md#appendix-f--bibliography-primary-sources)
  - [Appendix G — Index (by theme)](docs/wol-technical-reference.md#appendix-g--index-by-theme)

### Companion documents

- Embedded builds: [Arduino](examples/arduino/README.md) · [ESP32 / ESP8266](examples/esp32/README.md) · [Raspberry Pi](examples/raspberry-pi/README.md)
- Hardware: [compatibility matrix](hardware/compatibility-matrix.md) · [bills of materials](hardware/bills-of-materials.md) · [pinouts](hardware/pinouts/pinouts.md)
- Security: [threat model](security/threat-model.md) · [capture and display filters](security/detection-rules/filters.md) · [hardening checklist](security/hardening-checklists/checklist.md) · [incident-response runbook](security/incident-response/runbook.md)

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
