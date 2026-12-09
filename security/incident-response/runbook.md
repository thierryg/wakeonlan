# WoL incident-response runbook

Applies to: unauthorized wake; compromised gateway; compromised controller;
repeated unexpected wakes; unauthorized power-button activation; suspicious
management-network traffic.

## 1. Contain
- Isolate the affected segment or controller.
- Disable/rotate the gateway token or client certificates.
- Block the offending source IP/MAC at the firewall / switch port.

## 2. Collect evidence
- Gateway audit log; Zeek/Suricata alerts; nftables WOL-SEEN/WOL-DENY logs.
- Switch MAC-address-table and port data to locate the real source.
- Any pcap (tcpdump 'udp port 9 or ether proto 0x0842'); analyze per Chapter 10.3.
- For controllers: firmware image, configuration, OTA history.

## 3. Eradicate
- Rotate all tokens/certs; reflash controllers from known-good signed firmware.
- Fix the root cause (usually a segment that should not have reached WoL, or a
  weak/absent gateway auth).

## 4. Recover
- Restore the hardened baseline (security/hardening-checklists/checklist.md).
- Verify only the gateway can emit WoL on each segment.
- Confirm detections fire (replay a benign test wake in the lab).

## 5. Post-incident
- Timeline and root-cause analysis.
- One concrete control improvement (tightened ACL, added detection, host moved
  to out-of-band power control).
