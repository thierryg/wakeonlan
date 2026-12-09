---
title: "Wake-on-LAN and Remote Power Management on GNU/Linux"
subtitle: "A complete technical reference: the Magic Packet protocol, Ethernet and ACPI hardware, NIC and motherboard compatibility, the Linux kernel and ethtool, senders in C, C++, x86-64 assembly, Python, Go, Rust and Bash, Raspberry Pi / Arduino / ESP32 projects, enterprise deployment, automation, and cybersecurity"
author: "Thierry GAYET"
date: "December 2026 edition (Linux 6.12/7.x, ethtool netlink, ACPI 6.5)"
lang: en-US
---

# About This Reference

Wake-on-LAN (WoL) is deceptively simple. A single unauthenticated UDP
broadcast — six bytes of `0xFF` followed by a MAC address repeated sixteen
times — can bring a powered-down computer to life from across a switch. Behind
that one packet sits a surprising depth of engineering: a network interface
controller (NIC) kept alive by a standby power rail while the rest of the
machine is off, a chain of ACPI and PCI Express power-management signals, BIOS
and firmware settings that silently enable or disable the whole mechanism, and
a security model that is essentially *"whoever can reach the wire can wake the
host."*

This book treats WoL as a complete system, from the electrons on the 5 V
standby rail to an authenticated, audited wake-up gateway in an enterprise
network. It is written for Linux system administrators, network and embedded
engineers, hardware and electronics builders, and cybersecurity practitioners.

Every code example in this book is real and was **compiled and run** on an
x86-64 GNU/Linux host while writing it. The six Magic Packet senders (C, C++,
x86-64 assembly, Python 3, Go and Bash — plus a Rust implementation) build
cleanly and emit byte-identical 102-byte packets; the packet captures shown in
Chapter 10 come from a real `pcap` dissected by `tshark`.

## How claims are marked

Throughout the book, important statements carry one of these tags:

- **STANDARD** — behavior defined by a published standard (IEEE 802.3, ACPI,
  PCI/PCIe, UEFI).
- **LINUX** — a Linux-specific implementation detail (kernel, `ethtool`,
  NetworkManager).
- **VENDOR-SPECIFIC** — behavior that depends on a particular NIC, chipset or
  motherboard vendor; never assume it generalizes.
- **EXPERIMENTAL** — behavior that works in practice but is not guaranteed and
  should be validated on your hardware.
- **SECURITY WARNING** — a security-relevant concern.
- **ELECTRICAL SAFETY** — an electrical hazard; read before building.

## Versions used

| Component | Version | Notes |
|---|---|---|
| Linux kernel | 6.12 LTS / 7.x | `ethtool` netlink WoL API since 5.x |
| ethtool | 6.x | `wol`/`wolopts` via `struct ethtool_wolinfo` |
| ACPI | 6.5 | S-states, `GPE`, `_PRW`/`_PSW` wake methods |
| PCI Express Base | 5.0+ | PME, `D3cold`, auxiliary power |
| Example toolchains | GCC 14+, Clang 18+, Rust 1.75+, Go 1.22+, Python 3.10+ | see Part 6 |
| Embedded | Raspberry Pi OS (Bookworm), Arduino 2.x, ESP-IDF 5.x / Arduino-ESP32 3.x | see Part 7 |

## Structure

The book follows a layered path: fundamentals and history (Part 1), the
protocol itself (Part 2), the hardware and power architecture (Parts 3–4), the
software and operating-system stack (Part 5), multi-language implementations
(Part 6), DIY and embedded projects (Part 7), network and enterprise
deployment (Part 8), automation (Part 9), cybersecurity (Part 10),
alternatives (Part 11), hands-on laboratories (Part 12), troubleshooting
(Part 13), and a full technical reference with a glossary, bibliography and
index (Part 14).

\newpage

# Part 1 — History and Fundamentals of Remote Wake-Up

## 1.1 Why remote wake-up exists

A computer that is switched off consumes (almost) no energy and is immune to
most network attacks — but it is also useless to anyone who needs it. For
decades, the tension between *saving power by turning machines off* and
*keeping machines reachable* has driven a family of technologies that let an
otherwise-dormant computer be powered on, resumed or reset from a distance.

Remote wake-up matters in three broad settings:

- **Office and campus IT.** Desktops sleep or shut down overnight to save
  energy, yet must be patched, backed up or reached by a returning user. WoL
  turns them on for a maintenance window, then lets them sleep again.
- **Homelab and self-hosting.** A NAS, media server or build machine can stay
  off until a phone, script or home-automation rule wakes it on demand,
  trading a few seconds of latency for large energy savings.
- **Data center and edge.** Large fleets use out-of-band controllers (a
  baseboard management controller, BMC) for guaranteed power control, but WoL
  remains a cheap in-band fallback and a building block for automation.

## 1.2 A timeline of remote power technologies

![Figure 1.1: milestones in remote wake-up and power-management technologies](diagrams/ch01-timeline.svg)

**1995–1996 — Intel/IBM "Advanced Manageability Alliance" and Wake-on-LAN.**
The term *Wake-on-LAN* and the first widely deployed mechanism came out of a
mid-1990s Intel–IBM collaboration. Early implementations used a dedicated
three-pin **WOL header** cable (often labeled WOL or WAKEUP) running from the
NIC to the motherboard, carrying a "Power Management Event" pulse on a
sideband signal because the PCI bus of the era could not deliver wake
signaling while the system was off. **STANDARD/VENDOR-SPECIFIC**

**1997 — AMD Magic Packet.** AMD and Hewlett-Packard defined the **Magic
Packet** technology: instead of a proprietary sideband frame, the NIC watches
all incoming traffic for a specific byte pattern (six `0xFF` bytes followed by
the adapter's own MAC address sixteen times) and raises a wake event when it
sees it. The Magic Packet is the pattern that essentially all WoL
implementations use today. **STANDARD** (AMD publication 20213, *Magic Packet
Technology*, 1995/1997).

**1997–1999 — PCI Power Management.** The PCI Bus Power Management Interface
Specification (and later PCI Express) standardized the **PME#** ("Power
Management Event") signal and the notion of a device remaining partly powered
by **auxiliary power** (`Vaux`/`PME` enable), so the NIC could signal a wake
without a separate cable. This removed the need for the three-pin WOL header on
modern systems. **STANDARD**

**1999 — ACPI.** The Advanced Configuration and Power Interface unified
power-state management (the S-states S0–S5, the G-states, and the wake
machinery `_PRW`, `GPE`, `_PSW`) under operating-system control, replacing the
older APM model. ACPI is the layer that routes a NIC's PME into an actual
system wake. **STANDARD**

**2000s — Wake-on-Wireless-LAN (WoWLAN).** As laptops moved to Wi-Fi,
vendors added the ability to wake from the wireless NIC on a Magic Packet or a
pattern match, exposed on Linux through `iw`/`nl80211` `WoWLAN` triggers.
**STANDARD/VENDOR-SPECIFIC**

**2000s–2010s — BMC, IPMI and later Redfish.** Servers gained dedicated
always-on management processors (BMCs) reachable over a separate network,
offering authenticated power control (`chassis power on`) independent of the
host OS and NIC. IPMI (1998–2004) and the modern REST-based Redfish (2015+)
are the main interfaces. These are *out-of-band* alternatives to WoL, covered
in Part 11.

**2010s–2020s — Modern Standby (S0ix).** Newer laptops replaced classic S3
sleep with a low-power idle state (S0ix / "Modern Standby") in which the system
stays technically in S0. This changes — and sometimes complicates — how and
whether network wake works; see §3.4.

## 1.3 A taxonomy of wake mechanisms

WoL is one member of a family. The following all cause a machine to power on,
resume or reset, but differ in trigger, scope and trust:

| Mechanism | Trigger | Needs standby power to… | Authenticated? | Typical scope |
|---|---|---|---|---|
| **Wake-on-LAN** | Magic Packet on Ethernet | the wired NIC | No | LAN / broadcast domain |
| **Wake-on-Wireless-LAN** | Magic Packet / pattern on Wi-Fi | the Wi-Fi NIC + radio | No | associated WLAN |
| **Wake-on-PCIe (PME)** | any PCIe device PME | the device + root port | No | internal |
| **Wake-on-USB** | USB device activity (key press, etc.) | the USB controller | No | local |
| **RTC wake** | a real-time-clock alarm | the RTC domain | N/A | scheduled, local |
| **GPIO wake** | a logic level on a pin (embedded) | the SoC wake domain | N/A | local/embedded |
| **Serial / modem wake** | ring indicator / UART data | the UART / modem | No (legacy) | legacy |
| **ACPI power button** | physical or emulated button | the power-button GPE | N/A | local |
| **IPMI power-on** | `chassis power on` over LAN | the BMC (always on) | **Yes** | out-of-band |
| **Redfish power-on** | `ResetType: On` over HTTPS | the BMC (always on) | **Yes** | out-of-band |
| **Smart plug / PDU** | switch the AC feed, then BIOS "power on after AC loss" | nothing on the host | depends on plug | physical |

Two distinctions run through the whole book:

1. **In-band vs. out-of-band.** WoL is *in-band*: it rides the same network and
   NIC the host uses for normal traffic, and it is unauthenticated. A BMC is
   *out-of-band*: a separate, always-powered, authenticated controller. Choose
   out-of-band when you need guaranteed, access-controlled power management
   (Part 11).
2. **Wake vs. power-on vs. force-off.** Sending a Magic Packet *wakes* a NIC
   that is already in a WoL-capable state. It cannot power on a machine whose
   NIC has lost standby power, and it is not the same as *forcing* a machine
   off (a 4-second power-button hold) — a separate, more dangerous operation
   discussed in Part 7.

\newpage

# Part 2 — The Wake-on-LAN Protocol, in Depth

This part dissects the protocol down to the byte, traces a packet from the
sender's socket to the moment the target's power supply switches on, and
answers the question every security review eventually asks: *is there a secure
version of Wake-on-LAN?*

## 2.1 The Magic Packet, byte by byte

![Figure 2.1: the 102-byte Magic Packet — a 6-byte synchronization stream, the target MAC repeated 16 times, and an optional SecureOn password](diagrams/ill-magicpacket.svg)

A Magic Packet consists of two mandatory parts and one optional part:

1. **Synchronization stream — 6 bytes of `0xFF`.** `FF FF FF FF FF FF`. This
   fixed preamble lets the NIC's pattern matcher find the start of the magic
   sequence anywhere inside a frame, without parsing higher-layer headers.
2. **Target MAC, repeated 16 times — 96 bytes.** The six-byte hardware address
   of the NIC to wake, concatenated sixteen times. For a target
   `DE:AD:BE:EF:12:34` this is `DE AD BE EF 12 34` ×16.
3. **Optional SecureOn password — 4 or 6 bytes.** A cleartext password some
   NICs require immediately after the sixteenth MAC repetition (§2.5).

The mandatory portion is therefore **6 + 16 × 6 = 102 bytes**; with a 4-byte
SecureOn password it is 106 bytes, and with a 6-byte password 108 bytes.
**STANDARD** (AMD *Magic Packet Technology*).

A complete 102-byte example for `DE:AD:BE:EF:12:34`:

```
FF FF FF FF FF FF                                  sync stream (6x 0xFF)
DE AD BE EF 12 34  DE AD BE EF 12 34               MAC repetition  1,  2
DE AD BE EF 12 34  DE AD BE EF 12 34               MAC repetition  3,  4
DE AD BE EF 12 34  DE AD BE EF 12 34               MAC repetition  5,  6
DE AD BE EF 12 34  DE AD BE EF 12 34               MAC repetition  7,  8
DE AD BE EF 12 34  DE AD BE EF 12 34               MAC repetition  9, 10
DE AD BE EF 12 34  DE AD BE EF 12 34               MAC repetition 11, 12
DE AD BE EF 12 34  DE AD BE EF 12 34               MAC repetition 13, 14
DE AD BE EF 12 34  DE AD BE EF 12 34               MAC repetition 15, 16
```

Key properties, all consequences of this design:

- **No length, checksum, sequence number or timestamp.** The payload is pure
  pattern. There is nothing for a receiver to validate beyond the pattern
  itself, and nothing to prevent exact replay.
- **No source identity.** The packet carries the *target* MAC in its payload,
  not the sender's. Any host can emit it.
- **The pattern can appear anywhere.** Because the NIC scans for `0xFF`×6 +
  `MAC`×16 inside the frame payload, the Magic Packet can be carried by almost
  any framing — most commonly UDP, but the pattern would be recognized inside
  other payloads too. This is why Wireshark's WoL dissector is *heuristic*
  (§10.3).

## 2.2 Encapsulation: how the 102 bytes reach the wire

![Figure 2.2: the Magic Packet payload wrapped in UDP, IPv4 and a broadcast Ethernet frame](diagrams/ill-encapsulation.svg)

The AMD specification defines only the 102-byte *payload pattern*; it does not
mandate a transport. In practice there are two deployment styles:

**A. Over UDP/IPv4 (by far the most common).** The 102 bytes are the payload of
a UDP datagram, almost always to **port 9** (the "discard" port) or **port 7**
("echo"). The choice of 7/9 is pure convention — the NIC never inspects the UDP
port; it matches the payload pattern. The datagram is sent to a broadcast IP so
that every host in the segment receives it:

- `255.255.255.255` — the *limited broadcast*, never forwarded by routers.
- A *subnet-directed broadcast* such as `192.168.1.255` — can, if a router is
  explicitly configured to, be forwarded to a remote subnet and broadcast
  there (§8). Most routers drop directed broadcasts by default (RFC 2644).

At layer 2 the Ethernet destination is the broadcast address
`FF:FF:FF:FF:FF:FF`, so the switch floods the frame to every port in the
broadcast domain / VLAN.

**B. Raw over Ethernet (etherwake style).** Tools such as `etherwake` build an
Ethernet frame directly, with EtherType `0x0842` (the registered "Wake-on-LAN"
EtherType) or simply the broadcast destination, and no IP/UDP headers at all.
This cannot be routed but needs no IP configuration on the target and is handy
on a flat LAN. **STANDARD** (EtherType `0x0842` is IANA/IEEE-registered for
WoL.)

Because delivery is almost always broadcast, WoL is fundamentally a
**broadcast-domain-local** technology. Crossing subnets requires either a
relay/agent on the target segment or a router configured to forward directed
broadcasts — the central constraint of Part 8.

## 2.3 The end-to-end wake sequence

![Figure 2.3: from the sender's socket to the target's power supply](diagrams/seq-wol-delivery.svg)

Follow a single wake from end to end:

1. **Build.** The sender constructs the 102-byte payload (see the C, Python,
   Go, Rust, assembly and Bash implementations in Part 6).
2. **Transmit.** The sender's OS emits a UDP datagram to `255.255.255.255:9`
   with Ethernet destination `FF:FF:FF:FF:FF:FF`. Sending to the limited
   broadcast requires the `SO_BROADCAST` socket option (every implementation in
   Part 6 sets it).
3. **Flood.** The switch, seeing a broadcast destination, floods the frame to
   every active port in the broadcast domain / VLAN.
4. **Match.** The target NIC — kept alive by standby power even though the host
   CPU and OS are off — continuously scans incoming frames. Its WoL filter
   fires when it sees `0xFF`×6 immediately followed by its own MAC ×16.
5. **Signal.** The NIC asserts **PME#** (on PCIe, a Power Management Event
   message; on older designs, the WOL sideband pulse). **STANDARD**
6. **Wake the platform.** The chipset / Platform Controller Hub (PCH), in its
   standby power domain, receives the PME, drives the ATX **`PS_ON#`** signal
   active, and the power supply brings up the main rails (§3.3).
7. **Boot.** The host runs POST/firmware and boots the operating system.
8. **No acknowledgment.** Critically, *nothing is sent back to the sender.* The
   sender never learns whether the host woke. Confirmation is always
   out-of-band: ping the host, open an SSH connection, or check a service
   (every gateway in this book polls after sending; see §9 and §7.1).

**EXPERIMENTAL/VENDOR-SPECIFIC:** whether a given host completes this chain
depends on the sleep state it is in, BIOS settings, and whether the NIC keeps
standby power — the subject of Parts 3 and 13.

## 2.4 Why WoL is neither authenticated nor encrypted

The Magic Packet has **no authentication and no encryption** by design, for a
reason rooted in *when* it must work: the pattern is matched by NIC firmware (or
even hardware) while the host CPU, OS and TCP/IP stack are completely powered
down. At that moment there is:

- no CPU to run a cryptographic handshake,
- no OS key store to hold a secret,
- no session state to bind a nonce or sequence number to,
- and only a tiny, fixed-function matcher in the NIC to inspect the frame.

Anything requiring negotiation, a clock, or asymmetric cryptography is
therefore out of reach of the mechanism itself. The security consequences are
immediate and are the subject of Part 10:

- **Anyone on the broadcast domain can wake any host** whose MAC they know (and
  MACs are easy to learn — they are in every frame the host ever sends, in ARP
  tables, and in switch MAC tables). **SECURITY WARNING**
- **Magic Packets are trivially replayable and spoofable.** There is no
  freshness and no source binding.
- **The only real control is the network.** WoL security is network-segment
  security: who can put a broadcast frame on the target's segment. This is why
  Part 10's defenses are about VLANs, ACLs, authenticated gateways and
  detection — not about "securing the packet," which is not possible.

## 2.5 SecureOn — and why it is not a security mechanism

Some NICs (historically several Realtek and a few other consumer PHYs) support
**SecureOn**: a 4-byte (occasionally 6-byte) password appended to the Magic
Packet, right after the sixteenth MAC repetition. The NIC only wakes if the
password matches a value stored in its non-volatile configuration. On Linux,
NICs that support it expose the `s` (SecureOn) flag in `ethtool` (see §5.2).

SecureOn is genuinely useful against *accidental* wakes and casual abuse, but
it is **not** a security control in any modern sense: **SECURITY WARNING**

- The password is sent **in cleartext** in every Magic Packet. Anyone who can
  capture one packet (a passive sniffer on the segment, a span port, a
  compromised host) learns the password permanently.
- There is **no replay protection**: a captured SecureOn packet can be resent
  verbatim forever.
- It is **vendor-specific and sparsely supported**; you cannot rely on it
  across a fleet.
- A 4-byte space is small, and some implementations have weak or no rate
  limiting.

Treat SecureOn as a convenience flag, never as authentication. Section 10.6
expands on why *"SecureOn is not a substitute for a management VLAN and an
authenticated gateway."*

## 2.6 So is there a *secure* way to do remote power-on?

Yes — but not by making the Magic Packet secure. There are three practical
routes, in increasing order of assurance:

1. **Keep WoL, secure the path to it.** Leave the Magic Packet as-is but put an
   **authenticated gateway** in front of it: operators authenticate (token or
   mutual TLS) to a service that is the *only* thing allowed to emit Magic
   Packets, on a dedicated management VLAN, with an allowlist, rate limiting
   and an audit log (Figure 8.2, and §7.1 / §9). The wire-level packet is still
   unauthenticated, but the only device that can place it on the target segment
   is a controlled, logged one. This is the standard way to "secure WoL."
2. **Protect the transport cryptographically.** Carry the operator→gateway
   request over TLS/HTTPS or an SSH tunnel, and/or run the whole management
   plane inside an IPsec or WireGuard tunnel / MACsec-protected segment. Again,
   this secures *access to* the sender, not the broadcast itself.
3. **Use an out-of-band controller instead.** For machines where you need
   authenticated, encrypted, access-controlled power management with
   confirmation, do not use WoL at all — use a **BMC** via **IPMI** (with
   `RAKP`/cipher suites, though IPMI has its own well-known weaknesses) or,
   preferably, **Redfish over HTTPS**, or **Intel AMT/vPro**. These provide
   real authentication, TLS, and a power *result*, at the cost of dedicated
   hardware and a management network (Part 11).

The honest summary, stated once and referenced throughout: **the Magic Packet
itself cannot be secured; you secure the environment that emits it, or you
choose an out-of-band technology that was designed to be secure.**

## 2.7 Related standards and where each claim comes from

| Topic | Primary source |
|---|---|
| Magic Packet payload (6×`0xFF` + MAC×16, SecureOn) | AMD, *Magic Packet Technology*, pub. 20213 |
| Ethernet framing, broadcast address, EtherType `0x0842` | IEEE 802.3; IANA EtherType registry |
| UDP datagram, ports 7/9 | RFC 768 (UDP); RFC 862/863 (echo/discard) |
| Directed-broadcast default (don't forward) | RFC 2644 (BCP 34) |
| PME#, auxiliary power, `D3cold` | PCI-SIG PCI Express Base Specification |
| S-states, GPE, `_PRW`/`_PSW`, wake methods | ACPI Specification 6.x (UEFI Forum) |
| Linux WoL configuration API | kernel `ethtool` netlink; `ethtool(8)` man page |
| WoWLAN triggers | kernel `nl80211`/`cfg80211`; `iw(8)` |

\newpage
# Part 3 — Hardware Architecture and Power

Wake-on-LAN works only when a specific chain of hardware stays partly alive
while the computer is "off." This part explains that chain: the NIC, the
chipset standby domain, the ACPI power states, and the ATX standby rail that
powers it all.

## 3.1 Network interface controllers and their WoL capabilities

A NIC supports WoL only if it can (a) remain powered by auxiliary/standby power
in the target sleep state, (b) keep its PHY and a minimal pattern-matcher
running, and (c) signal a Power Management Event to the platform. **STANDARD**

The following families are common on Linux systems. Capabilities are
**VENDOR-SPECIFIC** and vary by board wiring and firmware — always verify with
`ethtool` (§5.4), never assume from the family name.

| Controller family | Linux driver | Magic Packet | Notes |
|---|---|---|---|
| Intel I210/I211/I217/I218/I219 | `igb` / `e1000e` | yes (`g`) | widely used on desktops/workstations; reliable WoL |
| Intel I225/I226 (2.5 GbE) | `igc` | yes (`g`) | check firmware revision; early I225 had errata |
| Intel 82574/82579 | `e1000e` | yes (`g`) | classic server/desktop PHYs |
| Intel X540/X550/X7xx (10 GbE) | `ixgbe`/`i40e` | often `g` | server adapters; WoL often limited to port 0 |
| Realtek RTL8111/8168 | `r8169` | yes (`g`) | ubiquitous consumer GbE; WoL often needs BIOS + ErP off |
| Realtek RTL8125 (2.5 GbE) | `r8169`/`r8125` | yes (`g`) | verify driver; vendor `r8125` sometimes needed |
| Broadcom NetXtreme BCM57xx | `tg3`/`bnxt_en` | yes (`g`) | common on enterprise desktops/servers |
| Marvell/Aquantia AQC107/113 (10 GbE) | `atlantic` | varies | verify per board |
| Mellanox/NVIDIA ConnectX | `mlx5_core` | rarely used for WoL | servers use BMC instead |
| USB Ethernet (ASIX AX88179, RTL8153) | `ax88179_178a`/`r8152` | often **no** | USB wake is separate; many adapters cannot WoL from S5 |
| Wi-Fi (Intel AX2xx, Atheros, MediaTek) | `iwlwifi`/`ath`/`mt76` | WoWLAN (`iw`) | see §3.5 |

For each adapter you care about, document: exact model, supported wake events,
Magic Packet support, PME signaling, supported power states, required auxiliary
power, driver, `ethtool` capabilities, and a verification procedure. Part 4
gives a procurement matrix; §5.4 gives the verification commands.

**VENDOR-SPECIFIC pitfall:** USB Ethernet dongles frequently advertise no WoL
support at all, or support it only from suspend (S3) and not from shutdown
(S5), because USB auxiliary power and the dongle's own controller are not kept
alive in deep off. Treat "WoL over USB Ethernet" as something to prove, not
assume.

## 3.2 Motherboards and platforms

Even with a WoL-capable NIC, the *motherboard* must route and honor the wake
signal, and its firmware must enable it. Behavior is **VENDOR-SPECIFIC**:

| Platform class | Typical BIOS/UEFI settings | Notes |
|---|---|---|
| ASUS / ASRock / MSI / Gigabyte desktops | "Power On By PCI-E/PCI", "WOL", "ErP Ready" | **disable ErP/EuP** or deep-off cuts NIC standby power |
| Dell OptiPlex / Latitude | "Wake on LAN" = *LAN* or *LAN with PXE* | Dell exposes WoL from S4/S5 explicitly |
| HP EliteDesk / ProDesk | "S4/S5 Wake on LAN", "Deep Sleep" control | set Deep Sleep off for S5 WoL |
| Lenovo ThinkCentre | "Wake on LAN" = Primary/Automatic | ErP/"Enhanced power saving" interacts |
| Intel NUC / mini-PC | "Wake on LAN from S4/S5" | small PSUs; verify standby current |
| Supermicro / Dell PowerEdge / HPE ProLiant servers | prefer **BMC/IPMI/Redfish** | WoL present but out-of-band is the norm |
| NAS (Synology/QNAP/TrueNAS) | WoL toggle in OS/UI | often per-NIC; verify after firmware updates |

The recurring theme: **BIOS/UEFI holds a master switch** (often buried under a
power-management or APM menu), and **ErP/EuP** energy-saving modes frequently
*disable* WoL from shutdown by cutting standby power to the NIC. §13 is a
troubleshooting guide for exactly these interactions.

## 3.3 ATX power: how a powered-off PC still listens

![Figure 3.1: the 5 V standby rail keeps the NIC's PHY and pattern-matcher alive while the main rails are off](diagrams/ill-power.svg)

An ATX power supply provides, whenever AC is present and the rear switch is on,
a **+5 V standby rail (5VSB)** — even when the computer is "off." This rail
powers a small standby domain on the motherboard: part of the chipset/PCH, the
real-time clock, the power-button logic, and — crucially for WoL — **auxiliary
power to the NIC**.

The sequence that turns "a packet arrived" into "the machine powers on":

1. 5VSB powers the NIC's auxiliary domain; the PHY stays linked (often at
   reduced speed) and the pattern-matcher runs.
2. On a Magic Packet match, the NIC asserts **PME#**.
3. The chipset standby logic latches the PME and drives the ATX **`PS_ON#`**
   signal low (active).
4. The PSU turns on the **main rails** (+12 V, +5 V, +3.3 V).
5. `PWR_OK` rises; the system begins POST.

**ELECTRICAL/STANDARD note:** `PS_ON#` is the green wire (pin 16) on the ATX
24-pin connector; pulling it to ground (through the PSU's own logic) turns the
supply on. 5VSB is the purple wire (pin 9). Part 7's ATX-controller project
uses exactly these signals, with isolation and protection.

**Why WoL fails in "deep off":** if ErP/EuP (or a laptop's deep-sleep policy)
cuts 5VSB to the NIC in the G3-like deep-off state, the PHY is unpowered, the
pattern-matcher is dead, and no packet can ever wake the machine. This is the
single most common cause of "WoL works from sleep but not from shutdown"
(§13.1).

## 3.4 ACPI power states and WoL availability

![Figure 3.2: ACPI states and whether WoL is typically available in each](diagrams/ill-acpi.svg)

ACPI defines global states (G0–G3) and sleep states (S0–S5). WoL availability
by state, with the usual caveats: **STANDARD** for the state definitions,
**VENDOR-SPECIFIC** for whether wake actually works.

| State | Meaning | Main rails | NIC powered? | WoL |
|---|---|---|---|---|
| **S0** | working | on | yes | N/A (already on) |
| **S0ix** | Modern Standby (low-power idle, still S0) | on (gated) | usually | often works, but see below |
| **S3** | suspend to RAM (classic sleep) | off except RAM/standby | yes (5VSB) | usually works |
| **S4** | suspend to disk (hibernate) | off | yes if enabled | often works |
| **S5** | soft off (normal shutdown) | off | **only if BIOS + NIC keep it** | works if explicitly enabled |
| **G3** | mechanical off (+ ErP deep off) | off, often incl. 5VSB to NIC | typically **no** | typically fails |

**Modern Standby (S0ix) caveat — EXPERIMENTAL:** because S0ix keeps the system
nominally in S0, "wake" is really "resume from low-power idle." Some platforms
handle network wake well in S0ix; others wake, process nothing, and drop back
to idle, or never classic-sleep at all, which changes energy math and WoL
behavior. Test on the specific laptop.

**Linux wake configuration — LINUX:** the ACPI side is visible in
`/proc/acpi/wakeup` (devices enabled for wake) and in the kernel's PCI PME
handling. A device can be WoL-capable at the NIC level yet disabled at the ACPI
level (`_PRW`/GPE not armed), and vice versa; §5 covers both.

## 3.5 Wake-on-Wireless-LAN (WoWLAN)

Wireless wake is structurally similar but lives in a different subsystem. The
Wi-Fi NIC must stay associated (or re-associate) and keep its radio and
matcher powered, which costs more standby energy than wired WoL and is more
fragile. On Linux, WoWLAN triggers are configured via `nl80211`/`iw`, not
`ethtool`:

```bash
iw phy0 wowlan show                       # supported triggers
sudo iw phy0 wowlan enable magic-packet   # wake on Magic Packet
sudo iw phy0 wowlan disable
```

**VENDOR-SPECIFIC/EXPERIMENTAL:** WoWLAN support is highly driver- and
firmware-dependent (`iwlwifi`, `ath10k/ath11k`, `mt76` differ widely), and many
laptops do not keep the Wi-Fi radio powered in S3+ at all. Wired WoL is far
more dependable; prefer it when the choice exists.

\newpage

# Part 4 — Hardware Inventory and Reference Labs

## 4.1 How to read a compatibility claim

The single most important rule (Part 15 restates it): **never invent or assume
WoL capability.** A controller family supporting WoL does not mean a specific
board does, and a board supporting it does not mean it is enabled or that the
NIC keeps standby power in your chosen sleep state. Every row in a matrix below
is a *starting point to verify with* `ethtool` (§5.4), not a guarantee.

## 4.2 Compatibility matrix (representative)

See `hardware/compatibility-matrix.md` for the maintained table. A condensed
view, with the verification command that confirms each:

| Class | Example | NIC / driver | Verify |
|---|---|---|---|
| Desktop | business desktop w/ Intel I219 | `e1000e` | `ethtool enp0s31f6` → `Supports Wake-on: g`, `Wake-on: g` |
| Desktop | consumer board w/ RTL8111 | `r8169` | same; also disable ErP in BIOS |
| Mini-PC | Intel NUC | `igc`/`e1000e` | enable "WoL from S4/S5" in BIOS |
| Server | Supermicro/Dell/HPE | `tg3`/`bnxt_en` | prefer BMC; `ipmitool chassis power status` |
| NAS | TrueNAS box w/ Intel NIC | `igb` | OS WoL toggle + `ethtool` |
| Controller | Raspberry Pi 4/5 | n/a (it is the *sender*) | runs the gateway, §7.1 |

## 4.3 Three reference laboratories

**A. Low-cost WoL lab (~ one evening, minimal cost).**

- One Linux PC with a WoL-capable wired NIC (the *target*).
- One more device able to send Magic Packets (a second PC, or a Raspberry Pi).
- One unmanaged Ethernet switch.
- Learning goals: enable WoL with `ethtool`, make it persistent, send a packet,
  capture it with `tcpdump`, wake from S3 and S5. Labs 1–10 (§12).

**B. Advanced development lab.**

- Several PCs, a VLAN-capable managed switch, a router/firewall.
- A Raspberry Pi (gateway) and an ESP32 or Arduino + W5500 (embedded sender).
- A USB-UART adapter, a logic analyzer, a multimeter, and a packet-capture
  host (SPAN port).
- Learning goals: cross-VLAN relay, a REST gateway, embedded senders, an
  isolated power-button controller, detection with Zeek/Suricata. Labs 17–24.

**C. Professional infrastructure lab.**

- Managed switches with multiple VLANs, an enterprise firewall, a
  BMC-equipped server, a dedicated management network, a monitoring server
  (Prometheus/Grafana), and an automation host (Ansible).
- Learning goals: a secured, authenticated, audited WoL service alongside
  out-of-band BMC power control; detection engineering and incident response
  (Part 10). Lab 25.

Bills of materials and wiring notes are in `hardware/bills-of-materials.md`.

\newpage
# Part 5 — Software Stack and Operating-System Integration

## 5.1 The layers, from firmware to userspace

A working WoL deployment depends on four cooperating layers; a break in any one
disables wake:

1. **Firmware / NIC NVM.** The NIC's own non-volatile configuration can enable
   or disable WoL independently of the OS. Some vendors ship WoL off in the
   NVM.
2. **BIOS/UEFI + ACPI.** The platform master switch and the ACPI wake methods
   (`_PRW`, GPE) that route PME into a system wake (§3.4).
3. **Kernel + driver.** The Linux network driver must expose and apply the WoL
   setting to the hardware, and PCI PME handling must be armed.
4. **Userspace persistence.** `ethtool`, a systemd unit, NetworkManager or
   `udev` must re-apply the setting on every boot, because it is not always
   retained across power cycles.

## 5.2 The Linux kernel WoL model — LINUX

Inside the kernel, a NIC's WoL capability is expressed through the driver's
`ethtool_ops`:

- `get_wol(struct net_device *, struct ethtool_wolinfo *)` fills in
  `supported` (which wake modes the hardware can do) and `wolopts` (which are
  currently enabled).
- `set_wol(struct net_device *, struct ethtool_wolinfo *)` programs the
  hardware to the requested `wolopts`.

`struct ethtool_wolinfo` carries a bitmask of modes, the ones relevant here:

| Flag | Letter (ethtool) | Meaning |
|---|---|---|
| `WAKE_PHY` | `p` | wake on any PHY activity (link change) |
| `WAKE_UCAST` | `u` | wake on a unicast frame to this MAC |
| `WAKE_MCAST` | `m` | wake on a multicast frame |
| `WAKE_BCAST` | `b` | wake on any broadcast frame |
| `WAKE_ARP` | `a` | wake on an ARP request |
| `WAKE_MAGIC` | `g` | **wake on a Magic Packet** (the WoL mode) |
| `WAKE_MAGICSECURE` | `s` | Magic Packet + SecureOn password |

The mode you want for Wake-on-LAN is **`g`** (Magic Packet). Driver code
typically also calls `device_set_wakeup_enable()` so the PCI/ACPI layer arms
the device for wake, and PCI PME handling (`pci_enable_wake()`,
`pci_pme_capable()`) connects the NIC's PME to the platform. A NIC can thus be
"capable" (`supported` has `WAKE_MAGIC`) but "not armed" if `wolopts` is 0 or
if the PCI/ACPI wake was not enabled — which is exactly the state after many
reboots, and why persistence (§5.3) matters.

Driver examples: `e1000e` (`e1000_set_wol`), `igb`, `igc`, `r8169`
(`rtl8169_get_wol`/`set_wol`), `tg3` — all implement `get_wol`/`set_wol` over
their vendor registers. The *userspace-visible* behavior is uniform through
`ethtool`, which is the point of the abstraction.

## 5.3 Enabling WoL on the major distributions

The capability is identical across distributions; only the **persistence**
mechanism differs. The one-time command everywhere is:

```bash
sudo ethtool -s <iface> wol g      # arm Magic Packet wake now
```

This does **not** survive a reboot on its own. Pick one persistence method per
host:

**systemd service (works everywhere systemd runs — Debian, Ubuntu, Mint,
Fedora, RHEL/Rocky/Alma, Arch).** Create `/etc/systemd/system/wol@.service`:

```ini
[Unit]
Description=Enable Wake-on-LAN (Magic Packet) on %i
After=network-pre.target
Wants=network-pre.target

[Service]
Type=oneshot
ExecStart=/usr/sbin/ethtool -s %i wol g

[Install]
WantedBy=multi-user.target
```

Then `sudo systemctl enable --now wol@enp3s0.service` (substitute your
interface). The template `@%i` form lets one unit serve any interface.

**NetworkManager (Fedora/RHEL default, and many desktops).** NetworkManager can
own the setting so it is re-applied with the connection:

```bash
nmcli connection modify "Wired connection 1" 802-3-ethernet.wake-on-lan magic
nmcli connection up "Wired connection 1"
```

**systemd-networkd (servers, minimal installs).** In the `.link` or `.network`:

```ini
# /etc/systemd/network/10-wired.link
[Match]
MACAddress=aa:bb:cc:dd:ee:ff

[Link]
WakeOnLan=magic
```

**udev rule (driver-level, distro-agnostic).** Re-apply on device add:

```
# /etc/udev/rules.d/70-wol.rules
ACTION=="add", SUBSYSTEM=="net", NAME=="enp3s0", RUN+="/usr/sbin/ethtool -s enp3s0 wol g"
```

**Distribution notes:**

- **Debian 12+/Ubuntu LTS/Mint:** `apt install ethtool`; predictable interface
  names (`enp3s0`); the systemd template above is the cleanest.
- **Fedora/RHEL/Rocky/Alma:** `dnf install ethtool`; NetworkManager owns most
  connections — prefer the `nmcli` method, or it may reset `ethtool` changes.
- **Arch:** `pacman -S ethtool`; systemd-networkd `.link` or the service.

**LINUX pitfall:** NetworkManager (or a DHCP client renewal) can *reset* a
manual `ethtool` change. If `wol g` keeps reverting, let the connection manager
own the setting (the `nmcli`/`.link` methods) instead of fighting it with a
one-shot — see §13.4.

## 5.4 Diagnostic commands and what their output means

The core discovery workflow. First identify the interface and driver:

```bash
ip link                       # list interfaces and state
ip -br addr                   # brief addresses
ethtool -i enp3s0             # driver, firmware, bus-info
```

Then query WoL capability and current setting:

```bash
$ sudo ethtool enp3s0
Settings for enp3s0:
        ...
        Supports Wake-on: pumbg      <- hardware CAN do these modes
        Wake-on: g                   <- currently armed: Magic Packet
        ...
```

Read it as: **`Supports Wake-on`** is the hardware capability bitmask (letters
from §5.2); **`Wake-on`** is what is armed right now. You want `g` (or `d` =
disabled) in the second line. If `Supports Wake-on` lacks `g`, the NIC/driver
cannot do Magic Packet wake at all.

Arm or disarm it:

```bash
sudo ethtool -s enp3s0 wol g      # arm Magic Packet
sudo ethtool -s enp3s0 wol d      # disable all wake
sudo ethtool -s enp3s0 wol s sopass 00:11:22:33   # Magic + SecureOn (if 's' supported)
```

Confirm the PCI device and that PME is wired:

```bash
lspci -nnk | grep -iA3 ethernet     # device, kernel driver in use
sudo lspci -vv -s 03:00.0 | grep -iA1 'Power Management'   # PME_Support, PME-Enable
cat /proc/acpi/wakeup                # ACPI wake-enabled devices (LINUX)
```

Check kernel messages if wake misbehaves:

```bash
journalctl -k -b | grep -iE 'wol|wake|pme|e1000e|r8169|igc'
dmesg | grep -i wake
```

After a wake, the resume is visible in `journalctl -k` (the kernel logs the
transition out of the sleep state). Note the asymmetry flagged in §10.5: if the
NIC woke the host from S5, there is a full boot but no "a Magic Packet woke me"
record — the host simply powered on.

\newpage
# Part 6 — Implementations: the Client (Sender) and the Server (Receiver)

Wake-on-LAN has two sides, and this part details both:

- **The client side** (§6.1–6.9) — the *sender* that constructs and transmits a
  Magic Packet. Presented in seven languages (C, C++, x86-64 assembly, Python,
  Go, Rust, Bash).
- **The server side** (§6.10–6.12) — the *receiver* that listens for and acts on
  Magic Packets. In plain WoL the receiver is the NIC's firmware and there is no
  software to write, but a *software* receiver is exactly what a relay, a
  detector/IDS, or an authenticated gateway needs. Presented as a UDP
  listener/parser (Python and Go) and a full authenticated HTTP gateway server
  (Python). Every server program here was run against the clients above while
  writing the book.

## Client side (§6.1–6.9)

This half presents a complete, tested Magic Packet sender in seven languages.
All build the same 102-byte packet and were compiled and run while writing this
book. Each shares the same CLI shape — `wol [-b broadcast] [-p port]
[-s secureon] [-n dry-run] MAC` — so the common test procedure in §6.9
validates every one against the same target.

Every implementation:

- constructs the 102-byte packet (`0xFF`×6 + MAC×16), with optional SecureOn;
- validates the MAC address and rejects malformed input;
- sets `SO_BROADCAST` (or the language's equivalent) and sends a UDP datagram;
- supports a configurable destination (broadcast IP) and UDP port;
- offers a `-n`/dry-run mode that prints the packet without sending; and
- comes with unit tests or a reproducible run.

## 6.1 C (POSIX)

A modular implementation: a header, a library (`magicpacket.c`), a CLI
(`wol.c`), and a unit test. It uses `socket()`, `setsockopt(SO_BROADCAST)`,
`inet_pton()` and `sendto()`, and parses the MAC by hand. Build with
`make` (GCC or Clang; `CC=clang make` works). The `_POSIX_C_SOURCE` macro
exposes `getopt` under `-std=c11`.

The builder/parser library:

<!-- include-code: c ../examples/c/magicpacket.c -->

The command-line front end:

<!-- include-code: c ../examples/c/wol.c -->

Unit tests (all pass — `make test`):

<!-- include-code: c ../examples/c/test_magicpacket.c -->

Run:

```
$ ./wol -n de:ad:be:ef:12:34 | head -1
# magic packet, 102 bytes, for de:ad:be:ef:12:34 -> 255.255.255.255:9
$ ./wol -b 192.168.1.255 00:11:22:33:44:55
sent 102-byte magic packet for 00:11:22:33:44:55 to 192.168.1.255:9
```

## 6.2 C++ (C++17, RAII)

Modern C++ wrapping the socket in an RAII type (`UdpBroadcaster`, non-copyable,
closes in its destructor), using `std::array`/`std::vector` for the packet and
exceptions at the boundary. Build with `make` (`g++ -std=c++17`).

<!-- include-code: cpp ../examples/cpp/wol.cpp -->

## 6.3 x86-64 assembly (Linux, no libc)

An educational sender using raw system calls only (`socket`=41,
`setsockopt`=54, `sendto`=44, `exit`=60), in GNU-assembler Intel syntax. It
builds the 102-byte packet in `.bss` at runtime, enables `SO_BROADCAST`, and
sends to `255.255.255.255:9`. The target MAC is assembled in (edit the
`target_mac` bytes). Build with `gcc -nostdlib -static -o wol wol.s`. A
`strace` of the running binary confirms exactly three syscalls and a 102-byte
`sendto` whose buffer begins `ff ff ff ff ff ff de ad be ef 12 34 …`.
**LINUX/EXPERIMENTAL** (architecture-specific).

<!-- include-code: asm ../examples/asm/wol.s -->

The x86-64 Linux syscall ABI used above: the call number goes in `rax`, and
arguments in `rdi, rsi, rdx, r10, r8, r9` (note `r10`, not `rcx`, for the
fourth argument — `syscall` clobbers `rcx`). The same program on ARM64 would
use `svc #0` with the number in `x8` and arguments in `x0–x5`; the socket
constants (`AF_INET`, `SOCK_DGRAM`) and the packet logic are identical.

## 6.4 Python 3

A full CLI using `socket`, `argparse`, `ipaddress`, `logging` and `re`, with
batch wake-up from a file, interface selection, SecureOn, and `unittest` tests
(5 tests, all pass). This is the most convenient implementation for scripting
and automation (Part 9 builds on it).

<!-- include-code: python ../examples/python/wol.py -->

Tests:

<!-- include-code: python ../examples/python/test_wol.py -->

## 6.5 Go

Idiomatic Go using `net.ParseMAC`, `net.DialUDP` and `flag`, with the
packet-building logic in an `internal/magic` package that has its own tests
(`go test ./...` passes). Cross-compile trivially:

```bash
GOOS=linux GOARCH=arm64 go build ./cmd/wol    # for a Raspberry Pi
GOOS=linux GOARCH=amd64 go build ./cmd/wol
```

The command:

<!-- include-code: go ../examples/go/cmd/wol/main.go -->

The reusable packet package:

<!-- include-code: go ../examples/go/internal/magic/magic.go -->

## 6.6 Rust

Safe Rust using `std::net::UdpSocket`, `clap` (derive) for the CLI, and
`std::process::ExitCode`, with `#[cfg(test)]` unit tests (`cargo test` passes).
Packet construction is a plain `Vec<u8>` built from slices — no `unsafe`.
Cross-compile with `rustup target add aarch64-unknown-linux-gnu` then
`cargo build --release --target aarch64-unknown-linux-gnu`.

<!-- include-code: rust ../examples/rust/src/bin/wol.rs -->

## 6.7 Bash

A pure-shell sender using Bash's `/dev/udp` pseudo-device, with graceful
fallback to `wakeonlan` or `etherwake` when present (they open proper broadcast
sockets, which `/dev/udp` cannot). It validates and normalizes the MAC and
builds the hex payload. `shellcheck`-clean.

<!-- include-code: bash ../examples/bash/wol.sh -->

**Limitations of shell packet generation:** `/dev/udp` cannot set
`SO_BROADCAST`, so `255.255.255.255` needs `wakeonlan`/`etherwake`; it also
cannot easily emit raw layer-2 frames. For a flat LAN with a specific
subnet-broadcast the `/dev/udp` path works; otherwise install a dedicated tool.
`wakeonlan` (Perl) and `etherwake` (C, layer-2) are the two standards:

```bash
wakeonlan -i 192.168.1.255 -p 9 00:11:22:33:44:55   # UDP broadcast
sudo etherwake -i eth0 00:11:22:33:44:55            # raw Ethernet, needs root
```

## 6.8 Cross-language comparison

| Language | Lines | Deps | Privilege | Testability | Best for |
|---|---|---|---|---|---|
| C | ~230 (3 files) | libc only | none (broadcast UDP) | unit tests | embedding, minimal footprint |
| C++ | ~160 | libstdc++ | none | boundary tests | apps wanting RAII/structured errors |
| asm | ~110 | none (static) | none | strace/run | teaching the syscall ABI |
| Python | ~140 | stdlib | none | `unittest` | automation, batch, prototyping |
| Go | ~160 | stdlib | none | `go test` | single static binary, cross-compile |
| Rust | ~150 | `clap` | none | `cargo test` | safety + a polished CLI |
| Bash | ~60 | `wakeonlan`/`etherwake` opt. | none (root for etherwake) | run | glue, cron, one-liners |

None require elevated privileges for ordinary UDP broadcast (unlike raw-socket
layer-2 injection). Choose by context: Python/Bash for automation, Go/Rust for
distributable binaries, C/C++ for embedding, assembly for understanding.

## 6.9 A common test procedure

Validate any implementation against one target, using the same steps:

1. **Structure (offline).** Run the sender's dry-run and confirm 102 bytes
   starting `ff ff ff ff ff ff` then the MAC ×16:
   `./wol -n de:ad:be:ef:12:34`.
2. **On the wire.** On the target's segment, capture while sending:
   `sudo tcpdump -i <iface> -XX 'udp port 9'` then run the sender from another
   host. Confirm the `ffff ffff ffff` + MAC pattern (see §10.3 for the full
   capture/analysis walkthrough and a ready-made `tshark` recipe).
3. **End to end.** Put the target to sleep (`systemctl suspend`) or shut it
   down, send the packet, and confirm it powers on (ping / SSH). Remember there
   is no acknowledgment — you verify by reaching the host, not by the sender's
   output.

Because all seven senders emit byte-identical packets, a target that wakes for
one wakes for all; differences are only in ergonomics, dependencies and
deployment.

## Server side (§6.10–6.12)

The client half ends here; the following sections implement the *receiving*
end. There are two kinds of server, and the book implements both:

1. A **Magic Packet listener** — a UDP server that binds port 7/9, receives
   datagrams, and parses the `0xFF`×6 + MAC×16 pattern (anywhere in the
   payload, since the pattern is position-independent). This is the building
   block for a relay, a software target, or a detector.
2. An **authenticated gateway server** — an HTTP service that *receives wake
   commands* from clients (not raw broadcasts), authenticates and authorizes
   them, and only then emits the Magic Packet on the target segment. This is how
   you actually "secure WoL" (§2.6).

## 6.10 Server: a Magic Packet listener/parser

The listener binds a UDP socket, receives each datagram, and runs a parser that
scans for the sync stream and verifies the following 96 bytes are one 6-byte
MAC repeated sixteen times — returning the target MAC and any SecureOn
password. Because the pattern can appear *anywhere* in a payload, the parser
searches rather than assuming offset 0 (the same reason Wireshark's dissector
is heuristic). It applies an optional MAC allowlist and invokes a callback on a
match (log by default; a Raspberry Pi target could instead fire an isolated
power-button pulse, §7.3).

**Python listener** (round-trip verified against every client in §6.1–6.7; it
correctly reported `MAGIC PACKET for de:ad:be:ef:12:34` and decoded a 4-byte
SecureOn):

<!-- include-code: python ../examples/python/wol_listen.py -->

**Go listener** (`go build ./cmd/wol-listen`; same round-trip verified):

<!-- include-code: go ../examples/go/cmd/wol-listen/main.go -->

A live round-trip, listener on the left, any client on the right:

```
$ ./wol_listen.py -p 9999 -v &
listening for Magic Packets on 0.0.0.0:9999
$ ./wol.py -b 127.0.0.1 -p 9999 -s 11:22:33:44 aa:bb:cc:dd:ee:ff
... MAGIC PACKET for aa:bb:cc:dd:ee:ff from 127.0.0.1:38789 secureon=11:22:33:44
```

**Where this server runs:** on port 7/9 it needs root (privileged port). As a
*detector* it usually reads from a SPAN/mirror port or an `AF_PACKET` capture
instead of binding 9, so it sees wake traffic destined for other hosts — see
§10.5, which reuses exactly this parser.

## 6.11 Server: an authenticated WoL gateway

The gateway is the server that *receives wake commands* over an API and is the
only component permitted to emit Magic Packets. It is the practical answer to
"is there a secure way to do this?" (§2.6): the wire packet stays
unauthenticated, but reaching the sender requires authentication, the target
must be in an inventory/allowlist, requests are rate-limited, and every attempt
is written to an audit log.

The implementation is stdlib-only (`http.server`), reuses the tested
`wol.build_packet`/`wol.send` from §6.4, compares the bearer token in constant
time (`hmac.compare_digest`), and refuses any MAC not in its inventory — even
when the client supplies the MAC explicitly:

<!-- include-code: python ../examples/python/wol_gateway.py -->

An example inventory (`devices.json`):

```json
{
  "nas":     {"mac": "de:ad:be:ef:12:34", "broadcast": "192.168.1.255"},
  "builder": {"mac": "aa:bb:cc:dd:ee:ff", "broadcast": "192.168.2.255"}
}
```

Exercising the server (real responses captured while writing this book):

```
$ WOL_TOKEN=s3cret ./wol_gateway.py --inventory devices.json -p 8080 &
$ curl -s localhost:8080/healthz
{"status": "ok"}
$ curl -s -o /dev/null -w '%{http_code}\n' -d '{"device":"nas"}' localhost:8080/wake
401                                        # no token -> rejected
$ curl -s -H 'Authorization: Bearer s3cret' -d '{"device":"nas"}' localhost:8080/wake
{"status": "accepted", "mac": "de:ad:be:ef:12:34", "broadcast": "192.168.1.255"}
$ curl -s -H 'Authorization: Bearer s3cret' -d '{"mac":"00:00:00:00:00:01"}' localhost:8080/wake
{"error": "mac not in inventory"}          # 403: arbitrary wakes refused
```

and the server's audit log for those requests:

```
WARNING audit DENY auth client=127.0.0.1
INFO    audit WAKE client=127.0.0.1 mac=de:ad:be:ef:12:34 broadcast=192.168.1.255
WARNING audit DENY mac-not-in-inventory client=127.0.0.1 mac=00:00:00:00:00:01
```

**Hardening the server (summary; full baseline in §10.6).** Put TLS in front
(a reverse proxy, or `ssl.SSLContext` for mutual TLS so clients present
certificates); bind it to the management VLAN only; run it unprivileged (it
needs no root — UDP broadcast does not require privilege); keep the token in a
secrets manager, not on the command line; and ship the audit log to your SIEM.
The Raspberry Pi build in §7.1 packages this gateway as a hardened systemd
service, and §9 drives it from Ansible, Home Assistant and CI.

## 6.12 Client and server together

The two halves compose into the reference architecture used throughout the rest
of the book (Figure 8.2): clients authenticate to the **gateway server**, which
authorizes, logs, and emits the Magic Packet; a **listener/detector server**
on a mirror port independently records all wake traffic for the SIEM. No client
ever broadcasts directly across the network, and nothing a client sends is
trusted without passing the gateway's checks.

\newpage
# Part 7 — Raspberry Pi, Arduino, ESP32 and DIY Projects

This part turns the protocol into hardware: an always-on Raspberry Pi gateway, a
tiny Arduino/ESP32 sender, and — carefully — controllers that physically press a
power button or switch a load, for the cases where WoL alone cannot start a
machine.

## 7.1 Raspberry Pi as a WoL controller and gateway

![Figure 7.2: a Raspberry Pi WoL gateway on the target VLAN — authenticated API, device inventory, audit log, and a UDP broadcast sender](diagrams/ch14-rpi-gateway.svg)

A Raspberry Pi (3, 4, 5, or Zero 2 W) is the ideal WoL gateway: it sips power,
stays on continuously, has a real wired NIC (3/4/5) or Wi-Fi (Zero 2 W / 3/4/5),
and runs the full Python gateway from §6.11 unmodified. Placed *on the target
VLAN*, it solves the broadcast-crossing problem of Part 8 while adding
authentication, inventory, rate limiting and audit.

The gateway service, inventory, token handling and a **hardened systemd unit**
are in `examples/raspberry-pi/` (`wol-gateway.service` applies `DynamicUser`,
`ProtectSystem=strict`, `NoNewPrivileges`, an empty `CapabilityBoundingSet`, and
a restricted address family). Installation is a dozen commands
(`examples/raspberry-pi/README.md`), ending in:

```bash
sudo systemctl enable --now wol-gateway
```

**Ethernet vs. Wi-Fi:** prefer the wired NIC for the gateway itself — it is more
reliable and lets the Pi sit directly on the target broadcast domain. The Zero
2 W (Wi-Fi only) works for a small homelab but shares the fragilities of §3.5.

**Extending it:** add an MQTT subscriber (Part 9) so Home Assistant can wake
devices; add a small web UI; store the inventory in NetBox (Part 9) rather than
a flat JSON file. The security baseline for all of these is §10.6.

## 7.2 Arduino / ESP32 Magic Packet senders

For a self-contained sender with no general-purpose OS, a microcontroller with
an Ethernet or Wi-Fi interface emits the same 102-byte packet.

**Module choices — VENDOR-SPECIFIC/EXPERIMENTAL:**

| Module | Interface | Stack | Notes |
|---|---|---|---|
| Arduino Uno/Nano + W5100/W5500 | SPI Ethernet | hardware TCP/IP in the chip | tiny RAM is fine; W5500 preferred |
| Arduino + ENC28J60 | SPI Ethernet | software stack (UIPEthernet) | cheaper, heavier on RAM/CPU |
| ESP8266 | Wi-Fi | lwIP | low cost; one core |
| ESP32 | Wi-Fi (+ Ethernet on some) | lwIP | dual core, BLE, enough RAM for TLS |

The Arduino + W5500 sender (`examples/arduino/wol_w5500/wol_w5500.ino`) builds
the packet identically to the C version and sends it with the `EthernetUDP`
library. The ESP32 Wi-Fi sender (`examples/esp32/wol_wifi/wol_wifi.ino`) adds a
minimal token-protected `GET /wake` endpoint so a phone or script can trigger
it — but note the token travels in cleartext over HTTP, so keep the ESP32 on a
trusted management SSID and treat the Raspberry Pi gateway (§6.11) as the real,
TLS-capable option.

These sketches are **EXPERIMENTAL** here: they were syntax-reviewed but not
compiled (no Arduino/ESP-IDF toolchain on the book's build host). The packet
construction mirrors the tested C/Go senders byte for byte.

## 7.3 DIY physical power control

When WoL cannot start a machine — the NIC loses standby power in deep off, or
the OS is hung — you may need to *physically* act on the hardware. These
projects are more invasive and carry real risk; read the safety notes.

Distinguish five very different operations, in increasing order of risk:

1. **Send a WoL packet** to a NIC that is already in a WoL-capable state (all of
   Part 6). No electrical risk.
2. **Emulate a power-button press** — close the motherboard PWR_SW contact
   briefly (§7.3.1). Low voltage, but needs isolation.
3. **Control an ATX PSU** via `PS_ON#` (§7.3.3). Low voltage, but inside a PC.
4. **Switch an external DC load** with a relay/MOSFET (§7.3.4).
5. **Switch mains-voltage equipment** — only with certified, enclosed, properly
   rated switching gear (§7.3.4). This book gives architecture only, never
   exposed-mains wiring.

### 7.3.1 Project A — Raspberry Pi isolated power-button controller

![Figure 7.1: an isolated power-button controller — the GPIO drives only the optocoupler LED; the isolated output closes the motherboard PWR_SW contact](diagrams/ch16-powerbutton.svg)

**ELECTRICAL SAFETY — read first.** Never wire a Raspberry Pi or ESP32 GPIO pin
directly to a motherboard's front-panel header. Use an **optocoupler** (e.g.
PC817) for galvanic isolation: the GPIO drives the optocoupler's LED through a
current-limiting resistor (~330 Ω), and the optocoupler's isolated
phototransistor is wired across the two PWR_SW pins. The GPIO side and the
motherboard side share no ground. A momentary contact of ~200–500 ms emulates a
press; **holding the contact for 4+ seconds forces a hard power-off** and risks
data loss — so the firmware here exposes only a short pulse and refuses rapid
repeats.

- Front-panel **PWR_SW** is a momentary, low-voltage (typically 3.3 V pulled up)
  contact pair; pressing shorts them.
- GPIO logic is 3.3 V on the Pi/ESP32; drive the optocoupler LED, not the
  header.
- Add a fail-safe: the pin must be LOW (released) at boot — both the Pi
  (`gpiozero.LED` starts off) and the ESP32 firmware (`digitalWrite(LOW)` in
  `setup()`) do this.

`examples/raspberry-pi/powerbutton.py` pulses the GPIO through `gpiozero`,
clamps the pulse to 50–1000 ms, and prints what it did. It compiles cleanly.

### 7.3.2 Project B — ESP32 Wi-Fi power-button controller

`examples/esp32/powerbutton/powerbutton.ino` is the wireless equivalent: a
token-protected `GET /press` endpoint drives the optocoupler, with a minimum
gap between presses (`MIN_GAP_MS`) and a fail-safe LOW on boot. Keep it on a
trusted SSID, isolate it at the network level, and prefer OTA updates signed and
delivered over TLS (the Arduino-ESP32 OTA libraries support authenticated
updates). Provide a physical reset/recovery path.

### 7.3.3 Project C — ATX power-supply controller

The ATX **`PS_ON#`** signal (green wire, pin 16 of the 24-pin connector) turns
the supply on when pulled to ground; **`+5VSB`** (purple, pin 9) is always
present when AC is applied. To control a PSU safely from a microcontroller,
switch `PS_ON#` to ground through an optocoupler or a small
ground-referenced transistor — never apply external voltage to it. Protect
against accidental activation (fail-safe released state, a minimum-gap timer).
This is how a bench PSU or a standalone power supply is driven; inside a PC the
motherboard already owns `PS_ON#`, so use Project A instead.

### 7.3.4 Project D — relay / MOSFET load controller

For a low-voltage DC device, switch it with a relay module or a logic-level
MOSFET. **ELECTRICAL SAFETY:** add a **flyback diode** across any inductive load
(relay coil, motor) to clamp the turn-off spike; respect the switch's current
and thermal ratings; and keep the control ground and load ground correct. For
**mains-voltage** equipment, use only a certified, fully enclosed, appropriately
rated relay or smart-plug module — this book provides the *architecture* (an
isolated low-voltage control line into a rated switching module) and
deliberately gives no exposed-mains wiring.

### 7.3.5 Project E — combined WoL + physical power control

The most useful real-world controller composes both halves:

1. Check whether the target is online (ping / TCP connect).
2. If not, send a Magic Packet (the §6 sender).
3. Wait a configurable interval.
4. Check again.
5. *Only if still down and explicitly authorized*, trigger a short isolated
   power-button pulse (Project A).
6. Record the result; report success or failure.

The logic is deliberately conservative: a power-button pulse must **not** be
used indiscriminately — it can interrupt a slow boot, and a forced-off is a
separate, dangerous action. The gateway in §6.11 plus `powerbutton.py` provides
the pieces; wire them with generous timeouts and clear audit logging.

## 7.4 Building, flashing and documenting the embedded projects

Each embedded target ships with its source **and** a full build/flash guide:
`examples/arduino/README.md`, `examples/esp32/README.md`, and
`examples/raspberry-pi/README.md`. The essentials:

**Arduino + W5500 (`examples/arduino/`).** Install the core and library, then
compile and upload headlessly with `arduino-cli`:

```bash
arduino-cli core install arduino:avr
arduino-cli lib install Ethernet
arduino-cli compile --fqbn arduino:avr:uno wol_w5500
arduino-cli upload -p /dev/ttyACM0 --fqbn arduino:avr:uno wol_w5500
```

Wiring (W5500↔Uno SPI): MOSI→D11, MISO→D12, SCLK→D13, CS→D10, 3.3 V, GND. The
module is 3.3 V logic; give it a clean supply or DHCP fails. Full pin table and
an ENC28J60 variant are in the README.

**ESP32 / ESP8266 (`examples/esp32/`).** Add the board-manager URL, install the
core, then build and flash:

```bash
arduino-cli config add board_manager.additional_urls \
  https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
arduino-cli core install esp32:esp32
arduino-cli compile --fqbn esp32:esp32:esp32 wol_wifi
arduino-cli upload -p /dev/ttyUSB0 --fqbn esp32:esp32:esp32 wol_wifi
```

Before flashing, set `SSID`/`PASSWORD` (a management SSID), a long random
`TOKEN`, and `TARGET_MAC`. For TLS, signed OTA, secure boot and flash
encryption, build under **ESP-IDF 5.x** (or PlatformIO with
`framework = arduino`) instead of `arduino-cli` — the README covers both routes
and the power-button wiring.

**Raspberry Pi (`examples/raspberry-pi/`).** No cross-compilation — it runs the
Python gateway (§6.11) natively. Install, provision a token and inventory, and
enable the hardened unit:

```bash
sudo install -d /opt/wol-gateway /etc/wol-gateway /var/log/wol-gateway
sudo install ../python/wol.py ../python/wol_gateway.py /opt/wol-gateway/
printf 'WOL_TOKEN=%s\n' "$(openssl rand -hex 24)" | sudo install -m 600 /dev/stdin /etc/wol-gateway/token.env
sudo install -m 644 wol-gateway.service /etc/systemd/system/
sudo systemctl enable --now wol-gateway
```

For the isolated power-button pulse install `python3-gpiozero` and run
`powerbutton.py --pin 17 --ms 300` (read §7.3.1's safety notes first).

## 7.5 DIY option comparison

| Option | Cost | Reliability | Security | Idle power | Interfaces | Complexity |
|---|---|---|---|---|---|---|
| Raspberry Pi gateway | \$\$ | high | good (TLS, auth, audit) | ~2–5 W | Eth/Wi-Fi | medium |
| Arduino + W5500 | \$ | high (wired) | weak (no TLS) | low | Eth | low |
| ESP8266 | \$ | medium | weak | very low | Wi-Fi | low |
| ESP32 | \$ | medium–high | medium (TLS possible) | low | Wi-Fi/Eth/BLE | medium |
| Ethernet relay module | \$ | high | depends | low | Eth | low |
| Commercial smart plug | \$\$ | high | varies (cloud risk) | low | Wi-Fi | low |
| BMC-equipped server | \$\$\$\$ | very high | strong (out-of-band) | n/a | dedicated | low to use |

For a homelab, a Raspberry Pi gateway hits the best balance. For a single always-
on sender, an Arduino + W5500 is bulletproof and cheap. For guaranteed,
authenticated power control, nothing DIY matches a real BMC (Part 11).

\newpage
# Part 8 — Network Architecture and Enterprise Deployment

## 8.1 The core constraint: broadcast domains

WoL is delivered by broadcast, and broadcasts do not cross routers. Everything
about deploying WoL at scale follows from that single fact.

![Figure 8.1: three delivery architectures — flat LAN, per-segment relay, and out-of-band BMC](diagrams/ch17-topologies.svg)

- **Flat LAN.** Sender and target share a broadcast domain; a Magic Packet to
  `255.255.255.255` or the subnet broadcast reaches the target directly. Simple,
  and the only case that "just works."
- **Multiple VLANs / routed network.** The sender is on a different segment. The
  limited broadcast `255.255.255.255` is never forwarded; a subnet-directed
  broadcast (`192.168.20.255`) is forwarded only if a router is explicitly
  configured to (and most are not, per RFC 2644, for good security reasons —
  §8.3). You therefore need a relay or agent on the target segment.
- **Out-of-band.** A BMC on a management network sidesteps broadcast entirely
  (Part 11).

## 8.2 Deployment patterns

| Pattern | How it crosses segments | Trust / security | Best for |
|---|---|---|---|
| **Relay per VLAN** | a small agent (Raspberry Pi, container, switch helper) on each segment re-emits the broadcast locally | agent is authenticated; no router broadcast forwarding | campus with many VLANs |
| **Centralized gateway** | one authenticated service holds the inventory and reaches each segment via per-VLAN interfaces or relays | single control/audit point | most enterprises |
| **Regional Pi agents** | §7.1 gateways in each site, called over a VPN/management network | per-site audit | distributed / remote offices |
| **VPN-connected admin host** | admin joins the target's L2 (or a relay) over a VPN that bridges/relays broadcast | VPN auth | remote maintenance |
| **Router directed-broadcast (discouraged)** | enable `ip directed-broadcast` toward one subnet | **risky**; re-opens smurf-style abuse | avoid; prefer a relay |
| **Out-of-band BMC** | not WoL; IPMI/Redfish over the management net | strong, authenticated | servers |

![Figure 8.2: the authenticated gateway flow — clients authenticate, the gateway authorizes against an inventory, logs, emits the Magic Packet on the target VLAN only, and polls for status](diagrams/seq-wol-gateway.svg)

**Recommendation:** a **centralized authenticated gateway with per-VLAN relays**
(the §6.11 server, replicated as §7.1 Pi agents) is the standard enterprise
design. It never requires routers to forward broadcasts, gives one audit trail,
and scales by adding relays.

## 8.3 Configuring the network safely

- **Do not** globally enable directed broadcasts on routers. If you must, scope
  it to exactly one ingress source and one destination subnet with ACLs, and
  prefer a relay instead. Unrestricted directed broadcast is a classic
  amplification vector. **SECURITY WARNING**
- **Segment the management plane.** Put gateways/relays and any BMCs on a
  dedicated management VLAN with tight ACLs (§10.6).
- **Allow only the gateway to emit WoL** on each segment; block UDP/9 broadcast
  from general client subnets.
- **Wi-Fi:** most APs do not forward broadcast to power-saving/absent clients,
  and WoWLAN is fragile (§3.5). For wireless targets, prefer a wired relay in
  the same broadcast domain.
- **IPv6:** there is no IPv4-style broadcast; "WoL over IPv6" uses multicast
  (e.g. all-nodes `ff02::1`) and is sparsely supported. Treat IPv4 broadcast (or
  raw Ethernet) as the dependable path and verify any IPv6 approach on your
  hardware. **EXPERIMENTAL**

\newpage

# Part 9 — Automation, Monitoring and Infrastructure as Code

The §6.11 gateway is the integration point: everything here either calls its API
or emits Magic Packets the same way it does.

## 9.1 Waking one or many machines

Directly, from a script or cron, using the Python sender (batch mode reads a
file of `MAC[,broadcast]` lines):

```bash
wol.py -f /etc/wol/fleet.txt                      # wake a whole group
wol.py -b 192.168.20.255 00:11:22:33:44:55        # one host on another subnet's relay
```

Through the authenticated gateway (preferred):

```bash
curl -fsS -H "Authorization: Bearer $WOL_TOKEN" \
     -d '{"device":"nas"}' https://wol-gw.mgmt.example/wake
```

## 9.2 Ansible

A playbook to wake a group before a maintenance window, using the built-in
module (which sends the Magic Packet directly) or the gateway API:

```yaml
- name: Wake maintenance group
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Send Magic Packets (direct, on-segment)
      community.general.wakeonlan:
        mac: "{{ item.mac }}"
        broadcast: "{{ item.broadcast | default('255.255.255.255') }}"
        port: 9
      loop: "{{ wol_fleet }}"

    - name: Or wake via the authenticated gateway
      ansible.builtin.uri:
        url: "https://wol-gw.mgmt.example/wake"
        method: POST
        headers: { Authorization: "Bearer {{ wol_token }}" }
        body_format: json
        body: { device: "{{ item }}" }
        status_code: 202
      loop: [nas, builder]

    - name: Wait for hosts to come up
      ansible.builtin.wait_for:
        host: "{{ item }}"
        port: 22
        timeout: 120
      loop: "{{ groups['maintenance'] }}"
```

## 9.3 Scheduling and event-driven wake

- **systemd timer / cron** — wake a backup target at 02:00, run the backup, let
  it sleep again:

```ini
# /etc/systemd/system/wake-nas.timer
[Timer]
OnCalendar=*-*-* 02:00:00
[Install]
WantedBy=timers.target
```

```ini
# /etc/systemd/system/wake-nas.service
[Service]
Type=oneshot
ExecStart=/usr/local/bin/wol.py -b 192.168.1.255 de:ad:be:ef:12:34
ExecStartPost=/bin/sh -c 'until ping -c1 -W2 nas; do sleep 2; done'
```

- **MQTT / Home Assistant** — a Home Assistant `wake_on_lan` switch, or an MQTT
  topic the Pi gateway subscribes to, lets automations ("when I get home, wake
  the media server") trigger a wake. Secure the broker (TLS + auth; §10.6).
- **Node-RED** — an HTTP-in node → function building the packet → the gateway.
- **GitLab CI/CD** — a job wakes a self-hosted runner host before a pipeline:
  `curl` the gateway in a `before_script`, then `wait_for` SSH.

## 9.4 Monitoring and inventory

- **NetBox** as the source of truth for device → MAC/VLAN; the gateway can pull
  its inventory from NetBox instead of a flat file.
- **Prometheus/Grafana** — export per-wake metrics from the gateway (count,
  success/timeout, by device) via a `/metrics` endpoint; dashboard wake volume
  and failures. Alert on wakes outside maintenance windows (ties into detection,
  §10.5).
- **Zabbix / Nagios** — a check that confirms a host that *should* be awake
  after a wake request actually responds, and raises an alert if not.

## 9.5 An authenticated WoL API, end to end

The reference flow (Figure 8.2): client authenticates (token/mTLS) → gateway
authorizes against the inventory, rate-limits, and logs → gateway emits the
Magic Packet on the target segment → gateway polls and reports status. The
§6.11 server is the implementation; §7.1 packages it for a Raspberry Pi; §10.6
is its security baseline. This is the whole point of the book's architecture:
**automation talks to one authenticated, audited service, never to the
broadcast wire directly.**

\newpage
# Part 10 — Cybersecurity: Threats, Capture, Detection and Hardening

The goal of this part is defensive: understand the (small but real) attack
surface, capture and analyze WoL traffic, build detections, and harden
deployments. All active techniques assume an **isolated, authorized lab**. This
book does not provide recipes for compromising third-party systems, flooding
networks, or disrupting anything outside a lab you own.

## 10.1 Threat model

![Figure 10.1: WoL attack surface and the mitigations that close it](diagrams/ch19-threat-model.svg)

**Assets:** host availability and energy, the WoL gateway and its credentials,
embedded controllers (Pi/ESP32), the management network, and the power state of
machines (including any physical power-button controller).

**Threat actors:** an unprivileged host already on the LAN/VLAN; a malicious
insider; a compromised IoT device; someone with physical access to a controller.

**Trust boundaries:** the broadcast domain (anyone on it can emit a Magic
Packet), the gateway API (the only authenticated boundary), and the management
VLAN.

**STRIDE summary:**

| STRIDE | WoL-specific instance | Mitigation |
|---|---|---|
| **S**poofing | forged source IP/MAC on a Magic Packet; unauthenticated wake | can't fix the packet → segment + gateway auth (§10.6) |
| **T**ampering | altered gateway inventory; firmware tampering on a controller | signed firmware, file integrity, least privilege |
| **R**epudiation | "who woke this host?" with no record | gateway audit log + SIEM (§10.5) |
| **I**nformation disclosure | SecureOn password sniffable; MAC harvesting | don't rely on SecureOn; segment capture |
| **D**enial of service | repeated wakes (energy); flooding a gateway | rate limit; ACLs; monitoring |
| **E**levation of privilege | open WoL API / default creds → control power | mTLS, allowlist, secrets mgmt |

**Risk matrix (likelihood × impact):** unauthorized wake on a flat LAN is
*likely × low–medium* (energy, noise, possible cover for other activity); a
compromised gateway is *less likely × high* (controls power across the fleet);
an exposed power-button controller is *situational × high* (forced-off, data
loss). Prioritize gateway and controller hardening.

## 10.2 Security weaknesses, intrinsic vs. deployment

**Intrinsic to the protocol (cannot be fixed at the packet level, §2.4):**

- no authentication, no encryption, no replay protection;
- MAC addresses are exposed and spoofable;
- anyone on the broadcast domain can wake any host they can name.

**Deployment weaknesses (entirely avoidable):**

- WoL reachable from untrusted segments (no VLAN segmentation);
- an unauthenticated or default-credential gateway/relay;
- insecure embedded controllers (cleartext tokens, no OTA signing, MQTT without
  TLS/auth);
- physical access to a power-button controller;
- relying on SecureOn as if it were authentication (§2.5).

The security program is therefore about the *deployment*: segment the network,
authenticate the gateway, secure the controllers, and detect anomalies.

## 10.3 Capturing WoL frames with tcpdump and Wireshark

This section is a hands-on walkthrough: capture a Magic Packet, then dissect it
from a `pcap`. The outputs shown are **real**, produced from the sample capture
`tests/wol-sample.pcap` (regenerate it with
`python3 scripts/make-sample-pcap.py`).

### Capturing live

A Magic Packet is UDP broadcast to port 9 (or 7), or a raw Ethernet frame with
EtherType `0x0842`. Capture both forms and save to a file:

```bash
# On the target's segment (or a SPAN/mirror port):
sudo tcpdump -i eth0 -w wol.pcap 'udp port 9 or udp port 7 or ether proto 0x0842'
# Watch live with a hex dump of the payload:
sudo tcpdump -i eth0 -XX 'udp port 9'
```

Trigger a wake from another host (any §6 sender). In the hex dump you will see
the signature — six `0xFF` bytes followed by the target MAC repeated:

```
0x0020:  .... 0009 006e 0000 ffff ffff ffff dead   .....n..........
0x0030:  beef 1234 dead beef 1234 dead beef 1234   ...4...4...4
```

The ready-made capture/display filters are in
`security/detection-rules/filters.md`.

### Analyzing from a pcap with tshark

Wireshark ships a WoL dissector (`wol`), but it is **heuristic**: it recognizes
the payload pattern rather than a port, so (a) it finds Magic Packets regardless
of UDP port, and (b) another dissector registered on the same port can grab the
packet first. On the sample capture, the KNXnet/IP dissector (`kip`) claims UDP
9, so we disable it to let the WoL heuristic run.

One-line summary — note the dissector cleanly reports the target MAC:

```
$ tshark -r wol.pcap --disable-protocol kip
 1  0.000000 192.168.1.50 -> 192.168.1.255 WOL 144 MagicPacket for de:ad:be:ef:12:34
```

Full dissection and field extraction:

```bash
tshark -r wol.pcap -V --disable-protocol kip          # full tree
tshark -r wol.pcap --disable-protocol kip -T fields -e wol.mac        # target MAC(s)
# Who sent wakes, to which target (incident triage):
tshark -r wol.pcap --disable-protocol kip -T fields -e ip.src -e wol.mac -E separator=,
#   192.168.1.50,de:ad:be:ef:12:34,...   (the MAC appears per repetition)
```

Useful display filters (also in `filters.md`):

```
wol                             # any recognized Magic Packet
wol.mac == de:ad:be:ef:12:34    # wakes targeting one host
wol.password                    # Magic Packets carrying a SecureOn password
```

**Analyst takeaways:** `ip.src` is the only sender identity you get, and it is
spoofable; the payload tells you the *target*, not reliably the *attacker*.
Correlate with switch MAC-table / port data to locate the real source. If you
see `wol.password` set, a SecureOn password is traversing the network in
cleartext — flag it (§2.5).

## 10.4 Attack scenarios (defensive framing)

For each scenario: preconditions, affected assets, concept, observable
behavior, indicators, detection, mitigation, recovery. Summarized:

| # | Scenario | Observable / indicator | Detection | Mitigation |
|---|---|---|---|---|
| 1 | Unauthorized Magic Packet on-segment | UDP/9 bcast from a non-gateway source | §10.5 sender-not-in-allowlist | segment + gateway-only emit |
| 2 | Repeated wakes (energy/nuisance) | many Magic Packets for one target | rate rule (Suricata sid 4200003) | rate limit; ACL |
| 3 | Broadcast-domain abuse | unusual broadcast volume | baseline deviation | segment; storm control |
| 4 | Spoofed source address | wake from an impossible/unexpected IP | sender allowlist + anti-spoof | uRPF; segment |
| 5 | Unauthorized gateway API access | 401/403 spikes, odd clients | gateway audit log → SIEM | mTLS, allowlist, lockout |
| 6 | Compromised Pi gateway | config/inventory change, new egress | file integrity, EDR | least privilege; §10.7 |
| 7 | Compromised ESP32 controller | firmware change, new endpoints | OTA signing checks | signed OTA; isolation |
| 8 | Insecure MQTT wake topics | unexpected MQTT publishes | broker ACL logs | TLS + auth + ACLs |
| 9 | Tampered scheduled wake jobs | timer/cron edits | config management drift | IaC + review |
| 10 | Physical power-button abuse | unexpected power-state changes | out-of-band power logs | physical security; §10.7 |
| 11 | Exposed management interface | management port reachable externally | external scan alerts | firewall; VLAN |
| 12 | DoS against the gateway | request flood, 429s | rate-limit metrics | rate limit; upstream WAF |

Demonstrate any of these only in the isolated lab of §4.3-B/C. This book does
not include a high-volume traffic generator or a DoS recipe.

## 10.5 Detection engineering

![Figure 10.2: the WoL detection pipeline — capture on a span port or gateway, match the pattern with Zeek/Suricata/tcpdump, apply rules, and forward to a SIEM](diagrams/ch20-detection.svg)

The detector reuses the §6.10 parser (the pattern is the signature). Rules and
scripts are in `security/detection-rules/`:

- **tcpdump/Wireshark** — `filters.md` (capture + display filters, tshark
  recipes).
- **Zeek** — `wol.zeek`: matches `0xFF`×6 + MAC×16 on UDP 7/9 and raises a
  `WoL::MagicPacket` notice when the sender is not in `allowed_senders`.
- **Suricata/Snort** — `wol.rules`: an informational rule (any Magic Packet), an
  actionable rule (from an unapproved sender), and a repeated-wake rule.
- **nftables** — `nftables-wol.conf`: logs (`WOL-SEEN`) and optionally drops
  (`WOL-DENY`) WoL from non-approved sources on a relay/firewall.
- **Live detector** — `examples/python/wol_listen.py` with an allowlist, feeding
  journald → SIEM.

Detections to implement:

- **Sender not in the approved-gateway allowlist** (the highest-value rule).
- **Wake outside maintenance windows** — correlate gateway audit events / Zeek
  notices with your change calendar.
- **Repeated wakes** for one target (energy abuse / nuisance).
- **Unexpected power-state changes** — a host that powers on with no
  corresponding gateway audit entry is the strongest signal something bypassed
  the gateway.
- **Gateway API anomalies** — 401/403 spikes, new client IPs, rate-limit hits →
  Prometheus/Grafana + SIEM alerts.

**The fundamental detection limit — SECURITY WARNING.** The target NIC may
process a Magic Packet and wake the host *before any operating system or
application logging exists*. The host simply boots; there is no "a Magic Packet
woke me" event on the target itself. Reliable WoL detection therefore lives on
the **network** (span port, Zeek/Suricata, nftables logs) and at the
**gateway** (audit log), not on the woken host. Treat a power-on with no
matching gateway audit record as an anomaly worth investigating.

## 10.6 Hardening baseline

The full checklist is in `security/hardening-checklists/`. The baseline, in
priority order:

1. **Segment.** A dedicated management VLAN for gateways, relays and BMCs; block
   UDP/9 broadcast from general client subnets; no router directed-broadcast
   forwarding (§8.3).
2. **Gateway-only emission.** Only the authenticated gateway/relay may place a
   Magic Packet on a segment. Everything else is denied and logged (nftables
   `WOL-DENY`).
3. **Authenticate the gateway.** Bearer token at minimum; **mutual TLS**
   preferred (clients present certificates). Constant-time token comparison
   (the §6.11 server uses `hmac.compare_digest`).
4. **Authorize against an inventory.** Refuse any MAC not in the allowlist, even
   when supplied explicitly (the server does this).
5. **Rate limit** per client and per target; lock out on repeated auth
   failures.
6. **Audit everything** and ship it to a SIEM; alert on off-window and
   no-audit-record wakes.
7. **Secure the controllers.** Signed OTA over TLS; no default credentials;
   secrets in a manager, not on command lines or in firmware; MQTT with TLS +
   auth + topic ACLs; least-privilege systemd (the §7.1 unit).
8. **Physically protect** power-button controllers and their wiring.
9. **Do not treat SecureOn as security** (§2.5). It stops accidents, not
   attackers.

**TLS/mTLS note:** put the gateway behind a reverse proxy that terminates TLS,
or extend the server with `ssl.SSLContext` and `verify_mode=CERT_REQUIRED` to
require client certificates. The wire-level Magic Packet stays
unauthenticated — you are securing *access to the only thing allowed to send
it*, which is the entire defensible position for WoL (§2.6).

Provide the checklist at three tiers — home lab (segment + token + audit), SME
(VLAN + mTLS + SIEM + signed OTA), enterprise (all of the above + out-of-band
BMC for critical hosts + formal IR) — in
`security/hardening-checklists/checklist.md`.

## 10.7 Incident response

Procedures live in `security/incident-response/`. The shape for each incident
(unauthorized wake, compromised gateway, compromised controller, repeated
wakes, unauthorized power-button activation, suspicious management traffic):

1. **Contain** — isolate the segment or controller; disable the gateway token;
   block the offending source at the firewall.
2. **Collect evidence** — gateway audit log, Zeek/Suricata alerts, nftables
   logs, switch MAC-table/port data, any pcap (§10.3); for controllers, the
   firmware image and config.
3. **Eradicate** — rotate tokens/certs; reflash controllers from known-good,
   signed firmware; fix the misconfiguration that allowed it (e.g. a segment
   that should not have reached WoL).
4. **Recover** — restore the hardened baseline; verify only the gateway can emit
   WoL; confirm detections fire.
5. **Post-incident** — timeline, root cause, and a control improvement (usually
   a tightened ACL, an added detection, or a controller moved out-of-band).

\newpage
# Part 11 — Alternatives and Complementary Technologies

WoL is cheap and in-band; sometimes you need authenticated, guaranteed, or
out-of-band power control instead. This part compares the options.

| Technology | HW needed | Network | Auth | Encryption | Gives a result? | Best for |
|---|---|---|---|---|---|---|
| **Wake-on-LAN** | WoL NIC + standby power | broadcast domain | none | none | no (poll) | cheap in-band wake |
| **Wake-on-Wireless-LAN** | WoWLAN NIC/firmware | associated WLAN | none | none | no | laptops (fragile, §3.5) |
| **IPMI** | BMC | management net | yes (RAKP) | partial (cipher suites) | yes | legacy servers |
| **Redfish** | BMC | management net | yes | **TLS** | yes | modern servers |
| **Intel AMT / vPro** | AMT firmware | wired/wireless | yes | TLS | yes | managed fleets |
| **BMC power control (generic)** | BMC | management net | yes | usually TLS | yes | data centers |
| **Smart plug / PDU** | switched outlet + "power-on after AC loss" BIOS | IP or cloud | varies | varies | yes (power) | last resort / labs |
| **ATX / power-button controller** | isolated circuit (§7.3) | local/IP | your design | your design | yes (power) | hosts that can't WoL |
| **PCIe PME wake** | internal device | internal | n/a | n/a | n/a | internal resume |
| **RTC / UEFI scheduled power-on** | firmware support | none | n/a | n/a | yes (scheduled) | predictable schedules |

**When WoL is enough:** on-segment hosts you can poll for liveness, homelabs,
and maintenance windows — especially fronted by the authenticated gateway of
§6.11.

**When to prefer out-of-band:** any host where you need *authenticated*,
*encrypted*, *access-controlled* power management with a *confirmed result* —
servers and critical infrastructure. Use **Redfish over HTTPS** (modern) or
IPMI (legacy, with its known weaknesses), or Intel AMT/vPro for managed
desktops. A BMC also offers console redirection, sensor data and firmware
control that WoL cannot.

**When to add a physical controller:** hosts whose NIC loses standby power in
deep off, or that hang and need a real power cycle — the isolated power-button
or ATX controllers of §7.3, ideally combined with WoL in the Project-E logic.

\newpage

# Part 12 — Practical Laboratories

Each lab follows the same shape: objective, hardware, software, topology, steps,
expected result, validation, troubleshooting, security notes, cleanup. The three
reference lab setups are in §4.3. Here is the catalogue (25 labs) with the key
steps; the senders, servers, diagrams and rules referenced all live in this
repository.

1. **Discover WoL capability.** `ethtool -i $IF`; `ethtool $IF` → read
   `Supports Wake-on`/`Wake-on` (§5.4). *Validate:* `g` present. *Cleanup:* none.
2. **Enable WoL in BIOS/UEFI.** Find the power-management/APM menu; enable
   "Power On By PCI-E"/"WOL"; **disable ErP/EuP**. *Validate:* survives a cold
   wake from S5.
3. **Enable WoL on Debian/Ubuntu/Mint.** `ethtool -s $IF wol g` + the systemd
   template (§5.3). *Validate:* persists across reboot.
4. **Enable WoL on Fedora/RHEL/Rocky/Alma.** Prefer `nmcli ...
   802-3-ethernet.wake-on-lan magic`. *Validate:* NetworkManager keeps it.
5. **Enable WoL on Arch.** systemd-networkd `.link` `WakeOnLan=magic`.
6. **Send with `wakeonlan`.** `wakeonlan -i 192.168.1.255 $MAC`. *Validate:*
   capture confirms 102 bytes.
7. **Send with `etherwake`.** `sudo etherwake -i eth0 $MAC` (raw L2).
8. **Capture with tcpdump.** `sudo tcpdump -i $IF -XX 'udp port 9'` while
   sending; see `ffff ffff ffff` + MAC (§10.3).
9. **Analyze in Wireshark/tshark.** Open `wol.pcap`; `tshark -r wol.pcap
   --disable-protocol kip`; filter `wol` (§10.3).
10. **Build the C sender.** `make && make test` in `examples/c/` (§6.1).
11. **Build the C++ sender.** `make` in `examples/cpp/` (§6.2).
12. **Build the Python sender + tests.** `python3 -m unittest` in
    `examples/python/` (§6.4).
13. **Build the Go sender.** `go test ./... && go build ./cmd/wol` (§6.5).
14. **Build the Rust sender.** `cargo test && cargo build --release` (§6.6).
15. **Use the Bash sender.** `./wol.sh -n $MAC` then live (§6.7).
16. **Assemble the x86-64 sender.** `make` in `examples/asm/`; `strace` the run
    (§6.3).
17. **Run the listener (server).** `wol_listen.py -p 9999 -v`; send to it; see
    the parsed MAC (§6.10).
18. **Run the authenticated gateway (server).** `WOL_TOKEN=... wol_gateway.py
    --inventory devices.json`; exercise with `curl` (§6.11).
19. **Build the Raspberry Pi gateway.** Install the hardened systemd unit (§7.1).
20. **Arduino + W5500 sender.** Flash `wol_w5500.ino` (§7.2, `arduino/README.md`).
21. **ESP32 Wi-Fi sender.** Flash `wol_wifi.ino`; `curl` its `/wake` (§7.2).
22. **Isolated power-button controller.** Wire the optocoupler; `powerbutton.py`
    (§7.3.1) — read the safety notes.
23. **Cross-VLAN relay.** Place a Pi gateway on a second VLAN; wake across
    segments without router broadcast forwarding (§8).
24. **Detection with Zeek/Suricata/nftables.** Load `wol.zeek` / `wol.rules` /
    `nftables-wol.conf`; generate a benign wake; confirm the alert (§10.5).
25. **Secure, auditable WoL service.** Compose gateway + mTLS + allowlist +
    rate limit + audit → SIEM + detection; validate against the hardening
    checklist (§10.6). This is the capstone lab.

For labs 10–18 the repository includes a git structure, buildable examples with
tests, and the detection rules; wire them into CI to keep every sender and the
servers green.

\newpage

# Part 13 — Troubleshooting and Diagnostics

For each symptom: likely cause → diagnostic → fix → verification.

## 13.1 WoL works from suspend (S3) but not from shutdown (S5)
**Cause:** the NIC loses standby power in S5, usually because **ErP/EuP** deep-
off is enabled, or BIOS WoL is scoped to S3 only.
**Diagnose:** BIOS power menu; `ethtool $IF` still shows `Wake-on: g` after
boot? `cat /proc/acpi/wakeup`.
**Fix:** disable ErP/EuP; enable "Wake on LAN from S4/S5"/"Deep Sleep: off".
**Verify:** shut down, send a packet, host powers on.

## 13.2 WoL works on one NIC but not another
**Cause:** per-port WoL (many 2-port/10 GbE NICs only wake on port 0), or the
second NIC/driver lacks `WAKE_MAGIC`.
**Diagnose:** `ethtool $IF2` → is `g` in `Supports Wake-on`?
**Fix:** use the supported port, or a different NIC. **VENDOR-SPECIFIC.**

## 13.3 WoL works only after enabling a BIOS setting
Expected: BIOS holds the master switch (§3.2). Enable it and make the OS setting
persistent (§5.3).

## 13.4 WoL setting is lost after reboot, or NetworkManager resets it
**Cause:** `ethtool -s ... wol g` is not persistent, or NetworkManager/DHCP
re-applies the connection and clears it.
**Fix:** let the connection manager own it — `nmcli ...
802-3-ethernet.wake-on-lan magic`, or a systemd `.link`/service (§5.3). Don't
fight it with a one-shot.
**Verify:** `ethtool $IF` after reboot shows `Wake-on: g`.

## 13.5 WoL stops working after a kernel or distribution upgrade
**Cause:** driver default changed, interface renamed, or NetworkManager version
changed behavior.
**Diagnose:** `journalctl -k -b | grep -iE 'wol|wake|$DRIVER'`; `ip link` for a
renamed interface.
**Fix:** update the persistence unit for the new interface name; re-assert
`wol g`.

## 13.6 Magic Packet reaches the network but not the target
**Cause:** it is on the wrong broadcast domain, or a router isn't forwarding a
directed broadcast (by design).
**Diagnose:** `tcpdump` on the target's own segment — does the packet arrive
there?
**Fix:** use a relay/gateway on the target segment (§8.2). Don't enable global
directed broadcast.

## 13.7 VLAN or Wi-Fi restrictions
VLANs scope broadcast; APs often don't forward broadcast to sleeping clients,
and WoWLAN is fragile (§3.5). **Fix:** a wired relay in the target broadcast
domain.

## 13.8 USB Ethernet adapter won't wake
Many USB NICs don't keep auxiliary power / can't WoL from S5 (§3.1).
**Diagnose:** `ethtool $IF` → no `g` in `Supports Wake-on`. **Fix:** use an
onboard/PCIe NIC, or a BMC.

## 13.9 Embedded controller issues
- **Pi/ESP32 power-button does nothing:** check optocoupler polarity, the
  series resistor, and PWR_SW wiring; confirm the GPIO pulses (`powerbutton.py`
  prints what it did); verify fail-safe LOW at boot.
- **ESP32 drops Wi-Fi:** weak 2.4 GHz signal or brown-out; add a decoupling cap,
  improve the supply, check SSID.
- **Relay behaves erratically:** missing flyback diode on an inductive load, or
  exceeding current/thermal ratings (§7.3.4).

## 13.10 A general WoL diagnostic sequence
1. `ethtool $IF` → is `g` supported and armed?
2. BIOS → WoL enabled, ErP off, correct sleep states?
3. Persistence → does `g` survive reboot (§5.3)?
4. On the wire → `tcpdump` on the target's segment shows the 102-byte packet?
5. Broadcast domain → sender and target share one, or a relay bridges them?
6. Still failing from S5 → standby power / USB NIC / deep-off → consider a BMC
   or physical controller.

\newpage
# Part 14 — Technical Reference and Appendices

## Appendix A — Command reference

**ethtool (WoL)**

| Command | Purpose |
|---|---|
| `ethtool -i $IF` | driver, firmware, bus-info |
| `ethtool $IF` | `Supports Wake-on` / `Wake-on` lines |
| `ethtool -s $IF wol g` | arm Magic Packet wake |
| `ethtool -s $IF wol d` | disable all wake |
| `ethtool -s $IF wol s sopass aa:bb:cc:dd` | Magic + SecureOn (if `s` supported) |

**Senders**

| Command | Purpose |
|---|---|
| `wakeonlan -i $BCAST -p 9 $MAC` | UDP broadcast Magic Packet (Perl) |
| `etherwake -i $IF $MAC` | raw Ethernet Magic Packet (needs root) |
| `wol.py [-b $BCAST] [-p 9] [-s $PW] [-n] $MAC` | this book's Python sender |

**iproute2 / rfkill / iw**

| Command | Purpose |
|---|---|
| `ip link` / `ip -br addr` | interfaces, addresses |
| `ip neigh` | ARP/neighbor table (learn MACs) |
| `iw phy0 wowlan show` / `iw phy0 wowlan enable magic-packet` | WoWLAN |

**Capture / analyze**

| Command | Purpose |
|---|---|
| `tcpdump -i $IF -XX 'udp port 9'` | live hex capture |
| `tcpdump -i $IF -w wol.pcap 'udp port 9 or ether proto 0x0842'` | to pcap |
| `tshark -r wol.pcap --disable-protocol kip` | dissect Magic Packets |
| `tshark -r wol.pcap --disable-protocol kip -T fields -e ip.src -e wol.mac` | triage |

**PCI / ACPI / logs**

| Command | Purpose |
|---|---|
| `lspci -nnk \| grep -iA3 ethernet` | NIC + driver |
| `lspci -vv -s $BDF \| grep -iA1 'Power Management'` | PME_Support / PME-Enable |
| `cat /proc/acpi/wakeup` | ACPI wake-enabled devices |
| `journalctl -k -b \| grep -iE 'wol\|wake\|pme'` | kernel wake messages |

## Appendix B — Packet reference

- **Magic Packet:** `0xFF`×6 (sync) + target MAC×16 = **102 bytes**; + SecureOn
  (4 or 6 bytes) = 106 or 108.
- **UDP:** usually dst port **9** (discard) or **7** (echo); the NIC ignores the
  port and matches the payload.
- **IPv4:** dst = `255.255.255.255` (limited broadcast, never routed) or a
  subnet-directed broadcast (e.g. `192.168.1.255`).
- **Ethernet:** dst = `FF:FF:FF:FF:FF:FF`; for raw WoL, EtherType **`0x0842`**.
- **MAC formatting:** colon- or dash-separated hex pairs, case-insensitive.

## Appendix C — Hardware reference

- **NIC/driver matrix:** see `hardware/compatibility-matrix.md` and §3.1.
- **Motherboard WoL/ErP settings:** §3.2.
- **ATX connector:** `PS_ON#` = pin 16 (green), `+5VSB` = pin 9 (purple),
  `PWR_OK` = pin 8 (gray). Pulling `PS_ON#` to ground turns the supply on.
- **Front-panel header:** `PWR_SW` is a momentary low-voltage contact pair.
- **Raspberry Pi / ESP32 GPIO:** drive only an optocoupler LED through a
  current-limiting resistor; never the motherboard header directly (§7.3).
- **W5500/ENC28J60 SPI pinouts:** `examples/arduino/README.md`,
  `hardware/pinouts/`.

## Appendix D — Software source code

All code lives in `examples/` (senders: `c/`, `cpp/`, `asm/`, `python/`, `go/`,
`rust/`, `bash/`; servers: `python/wol_listen.py`, `python/wol_gateway.py`,
`go/cmd/wol-listen/`; embedded: `arduino/`, `esp32/`, `raspberry-pi/`),
detection in `security/`, and the sample-pcap generator in `scripts/`. Senders
in C, C++, assembly, Python, Go, Rust and Bash and both servers were compiled
and run while writing this book; the embedded sketches are syntax-reviewed.

## Appendix E — Glossary

**ACPI** — Advanced Configuration and Power Interface; defines S-states and wake
methods. **ARP** — Address Resolution Protocol. **BMC** — Baseboard Management
Controller; always-on out-of-band manager. **Broadcast domain** — the set of
hosts a broadcast frame reaches. **Directed broadcast** — a broadcast to a
specific subnet (e.g. `192.168.1.255`). **ErP/EuP** — EU energy-saving modes
that can cut NIC standby power in deep off. **EtherType 0x0842** — the
registered EtherType for raw-Ethernet WoL. **GPE** — ACPI General-Purpose Event
(routes wake). **IPMI** — Intelligent Platform Management Interface. **Magic
Packet** — `0xFF`×6 + MAC×16. **mTLS** — mutual TLS (both ends present certs).
**NIC** — Network Interface Controller. **PME#** — PCI(e) Power Management Event
signal. **PS_ON#** — ATX power-supply enable signal. **Redfish** — REST/HTTPS
server-management standard. **S0–S5** — ACPI sleep states (working → soft off).
**S0ix** — Modern Standby low-power idle. **SecureOn** — optional cleartext WoL
password; not real authentication. **5VSB** — the +5 V standby rail. **WoL** —
Wake-on-LAN. **WoWLAN** — Wake-on-Wireless-LAN.

## Appendix F — Bibliography (primary sources)

- AMD, *Magic Packet Technology*, publication 20213.
- IEEE Std 802.3, *Ethernet*; IANA/IEEE EtherType registry (`0x0842`).
- IETF RFC 768 (UDP); RFC 862/863 (echo/discard); RFC 2644 / BCP 34 (directed
  broadcast defaults).
- UEFI Forum, *ACPI Specification* 6.x.
- PCI-SIG, *PCI Express Base Specification* (PME, auxiliary power, `D3cold`).
- Linux kernel documentation: `ethtool` netlink; `Documentation/networking/`;
  driver sources (`e1000e`, `igb`, `igc`, `r8169`, `tg3`).
- Linux man pages: `ethtool(8)`, `ip(8)`, `tcpdump(8)`, `nft(8)`, `iw(8)`,
  `systemd.link(5)`, `nmcli(1)`.
- DMTF, *Redfish Specification*; Intel, *IPMI Specification v2.0*.
- Raspberry Pi, Arduino, and Espressif (ESP32) official documentation.
- Wireshark (WoL dissector), Zeek, and Suricata documentation.
- NIST SP 800-series (segmentation, logging, incident response) for the security
  baseline.

Each major claim in the text is tagged (STANDARD/LINUX/VENDOR-SPECIFIC/
EXPERIMENTAL) and, where a specific document supports it, pointed at the source
above (see especially §2.7).

## Appendix G — Index (by theme)

- **Protocol:** Magic Packet §2.1; encapsulation §2.2; delivery sequence §2.3;
  SecureOn §2.5, §2.6; secure alternatives §2.6, Part 11; standards §2.7.
- **Hardware:** NIC families §3.1; motherboards/ErP §3.2; ATX/5VSB/PS_ON# §3.3,
  App. C; ACPI S-states §3.4; WoWLAN §3.5; compatibility Part 4.
- **Linux:** kernel `ethtool_ops`/WoL flags §5.2; distributions/persistence
  §5.3; diagnostics §5.4, App. A.
- **Senders (client):** C §6.1; C++ §6.2; asm §6.3; Python §6.4; Go §6.5; Rust
  §6.6; Bash §6.7; comparison §6.8.
- **Servers (receiver):** listener/parser §6.10; authenticated gateway §6.11;
  together §6.12.
- **Embedded:** Raspberry Pi §7.1; Arduino/ESP32 §7.2; build/flash §7.4;
  power-button/ATX/relay §7.3.
- **Network:** broadcast domains §8.1; patterns/relays §8.2; safe config §8.3.
- **Automation:** Ansible/timers/MQTT/NetBox/Prometheus Part 9.
- **Security:** threat model §10.1; capture & tshark analysis §10.3; attacks
  §10.4; detection §10.5; hardening §10.6; incident response §10.7.
- **Alternatives:** IPMI/Redfish/AMT/BMC/smart-plug Part 11.
- **Labs:** Part 12. **Troubleshooting:** Part 13.

---

*End of the Wake-on-LAN and Remote Power Management technical reference. All
senders and both servers in this book were compiled and run on an x86-64
GNU/Linux host; the packet captures were produced and dissected with `tshark`.
The repository is the living source — build the PDF with `make` and keep the
examples green in CI.*
