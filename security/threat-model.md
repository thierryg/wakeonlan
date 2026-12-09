# Wake-on-LAN threat model

## Assets
Host availability and energy; the WoL gateway and its credentials; embedded
controllers (Raspberry Pi, ESP32) and their firmware; the management network;
the physical power state of machines (incl. any power-button controller).

## Actors
Unprivileged host already on the LAN/VLAN; malicious insider; compromised IoT
device; attacker with physical access to a controller.

## Trust boundaries
- The broadcast domain: anyone on it can emit a Magic Packet (unauthenticated).
- The gateway API: the only authenticated control boundary.
- The management VLAN: should contain gateways, relays and BMCs only.

## STRIDE
| STRIDE | Instance | Mitigation |
|---|---|---|
| Spoofing | forged/unauthenticated wake | segment + gateway auth |
| Tampering | inventory/firmware tampering | signed firmware, integrity, least priv |
| Repudiation | no record of who woke a host | gateway audit + SIEM |
| Info disclosure | SecureOn cleartext; MAC harvest | don't rely on SecureOn; segment capture |
| DoS | repeated wakes; gateway flood | rate limit; ACLs; monitoring |
| Elevation | open API / default creds | mTLS, allowlist, secrets mgmt |

## Key assumptions
- The Magic Packet cannot be authenticated or encrypted (protocol-intrinsic).
- Security is therefore network-segment security plus an authenticated gateway.
- Detection lives on the network and at the gateway, not on the woken host.
