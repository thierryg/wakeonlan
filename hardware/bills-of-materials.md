# Bills of materials (reference labs, §4.3)

Prices are rough ranges and vary by region/time; treat as orders of magnitude.

## A. Low-cost WoL lab
| Item | Qty | ~Cost |
|---|---|---|
| Linux PC with a WoL-capable wired NIC (target) | 1 | existing |
| Second device able to send (PC or Raspberry Pi) | 1 | $0–60 |
| Unmanaged Gigabit switch | 1 | $15–30 |
| Cat5e/6 cables | 2–3 | $10 |

## B. Advanced development lab (adds)
| Item | Qty | ~Cost |
|---|---|---|
| VLAN-capable managed switch | 1 | $60–200 |
| Router/firewall (or a small box running nftables) | 1 | $0–150 |
| Raspberry Pi 4/5 + PSU + SD | 1 | $60–100 |
| ESP32 dev board | 1–2 | $6–12 each |
| Arduino Uno/Nano + W5500 module | 1 | $15–30 |
| USB-UART adapter | 1 | $8 |
| Optocouplers (PC817), resistors, breadboard, jumpers | kit | $10 |
| Logic analyzer (8-ch) + multimeter | 1 each | $15 + $20 |

## C. Professional infrastructure lab (adds)
| Item | Qty | ~Cost |
|---|---|---|
| Managed L3 switch(es) with VLANs | 1–2 | $200–800 |
| Enterprise firewall | 1 | varies |
| BMC-equipped server (IPMI/Redfish) | 1 | existing/used |
| Monitoring server (Prometheus/Grafana) | 1 | VM |
| Automation host (Ansible) | 1 | VM |

## Embedded power-button controller (per host)
| Item | Qty | ~Cost |
|---|---|---|
| Optocoupler PC817 | 1 | $0.30 |
| 330 Ω resistor | 1 | $0.05 |
| Dupont leads to PWR_SW header | 2 | $0.50 |
