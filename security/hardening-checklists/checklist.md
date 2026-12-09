# WoL hardening checklist (three tiers)

## Home lab
- [ ] WoL senders/targets on their own subnet or VLAN where practical
- [ ] Wake only through the authenticated gateway (token), not raw broadcast
- [ ] Gateway audit log enabled
- [ ] No default credentials on any controller
- [ ] SecureOn (if used) understood as accident-prevention, not security

## SME
- [ ] Dedicated management VLAN for gateways/relays/BMCs
- [ ] Block UDP/9 broadcast from general client subnets (nftables/ACL)
- [ ] No router directed-broadcast forwarding (RFC 2644)
- [ ] Mutual TLS on the gateway API; constant-time token comparison
- [ ] Inventory allowlist enforced (refuse unknown MACs)
- [ ] Per-client and per-target rate limiting; auth-failure lockout
- [ ] Signed OTA over TLS for ESP32/embedded; least-privilege systemd for the Pi
- [ ] MQTT (if used) with TLS + auth + topic ACLs
- [ ] Audit log shipped to SIEM; alert on off-window and no-audit-record wakes
- [ ] Zeek/Suricata/nftables WoL detections deployed

## Enterprise
- [ ] All SME controls, plus:
- [ ] Out-of-band BMC (IPMI/Redfish) for critical hosts instead of WoL
- [ ] Secrets in a managed vault; short-lived gateway credentials
- [ ] Physical security for power-button controllers and wiring
- [ ] Formal incident-response runbook (see incident-response/)
- [ ] Periodic review: only the gateway can emit WoL on each segment
