# WoL capture and display filters

## tcpdump capture (BPF)
```bash
# UDP ports 7/9 broadcast (the common WoL transport)
sudo tcpdump -i eth0 -XX 'udp port 9 or udp port 7'
# raw-Ethernet WoL (etherwake), EtherType 0x0842
sudo tcpdump -i eth0 'ether proto 0x0842'
# broadcast frames only
sudo tcpdump -i eth0 'ether dst ff:ff:ff:ff:ff:ff'
# write to a pcap for later analysis
sudo tcpdump -i eth0 -w wol.pcap 'udp port 9 or ether proto 0x0842'
```

## Wireshark / tshark display filters
```
wol                       # any frame the WoL dissector recognized
wol.mac == de:ad:be:ef:12:34   # wakes targeting a specific host
wol.password              # Magic Packets carrying a SecureOn password
udp.port == 9 && data[0:6] == ff:ff:ff:ff:ff:ff   # heuristic fallback
eth.dst == ff:ff:ff:ff:ff:ff && udp.port == 9
```

## Reading a pcap with tshark
```bash
# One-line summary (force the WoL dissector if another port-9 dissector grabs it)
tshark -r wol.pcap --disable-protocol kip
# Full dissection
tshark -r wol.pcap -V --disable-protocol kip
# Extract just the target MAC(s)
tshark -r wol.pcap --disable-protocol kip -T fields -e wol.mac
# Who is sending wakes, and to which target
tshark -r wol.pcap --disable-protocol kip -T fields -e ip.src -e wol.mac -E separator=,
```
