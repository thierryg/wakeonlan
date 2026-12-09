# NIC and platform WoL compatibility matrix

> Starting points to **verify**, never guarantees. Confirm every row with
> `ethtool $IF` (look for `g` in `Supports Wake-on` and `Wake-on`). Capability
> depends on the specific board wiring, firmware and BIOS settings — see §3.1,
> §3.2, §4.1.

## Wired NICs
| Controller | Driver | Magic (`g`) | Notes |
|---|---|---|---|
| Intel I210/I211 | igb | yes | reliable; servers/workstations |
| Intel I217/I218/I219 | e1000e | yes | common business desktops |
| Intel I225/I226 (2.5G) | igc | yes | check firmware; early I225 errata |
| Intel 82574/82579 | e1000e | yes | classic |
| Intel X5xx/X7xx (10G) | ixgbe/i40e | often, port 0 | server; per-port limits |
| Realtek RTL8111/8168 | r8169 | yes | needs BIOS WoL + ErP off |
| Realtek RTL8125 (2.5G) | r8169/r8125 | yes | verify driver variant |
| Broadcom BCM57xx | tg3/bnxt_en | yes | enterprise |
| Aquantia AQC107/113 (10G) | atlantic | varies | verify per board |
| USB (AX88179, RTL8153) | ax88179_178a/r8152 | often no | rarely wakes from S5 |

## Wi-Fi (WoWLAN, via iw/nl80211)
| Family | Driver | WoWLAN magic | Notes |
|---|---|---|---|
| Intel AX2xx/AX4xx | iwlwifi | sometimes | firmware-dependent, fragile |
| Atheros ath9k/ath10k/ath11k | ath* | varies | often radio off in S3+ |
| MediaTek MT76xx | mt76 | varies | verify per device |

## Platforms (where to look in BIOS/UEFI)
| Vendor | Setting(s) | Watch out for |
|---|---|---|
| ASUS/ASRock/MSI/Gigabyte | "Power On By PCI-E", "WOL", "ErP Ready" | ErP cuts NIC standby power |
| Dell | "Wake on LAN" = LAN / LAN w/ PXE | explicit S4/S5 option |
| HP | "S4/S5 Wake on LAN", "Deep Sleep" | Deep Sleep off for S5 |
| Lenovo | "Wake on LAN" = Primary/Automatic | "Enhanced power saving" |
| Intel NUC | "Wake on LAN from S4/S5" | small PSU standby current |
| Supermicro/Dell/HPE servers | WoL present; prefer BMC | use IPMI/Redfish |
