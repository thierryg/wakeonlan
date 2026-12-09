# Raspberry Pi WoL gateway

A Raspberry Pi (3/4/5 or Zero 2 W) placed on the target VLAN makes an ideal
always-on, low-power WoL gateway and regional relay.

## Install

```bash
sudo install -d /opt/wol-gateway /etc/wol-gateway /var/log/wol-gateway
sudo install ../python/wol.py ../python/wol_gateway.py /opt/wol-gateway/
sudo install -m 600 /dev/stdin /etc/wol-gateway/devices.json <<'JSON'
{ "nas": {"mac":"de:ad:be:ef:12:34","broadcast":"192.168.1.255"} }
JSON
printf 'WOL_TOKEN=%s\n' "$(openssl rand -hex 24)" | sudo install -m 600 /dev/stdin /etc/wol-gateway/token.env
sudo install -m 644 wol-gateway.service /etc/systemd/system/
sudo systemctl enable --now wol-gateway
```

Put TLS in front with a reverse proxy (Caddy/nginx) or extend the server with
`ssl.SSLContext` for mutual TLS. Restrict the firewall so only the management
network reaches port 8080. See Chapter 7.1 and 10.6.

## Optional: isolated power-button control

`powerbutton.py` pulses a motherboard PWR_SW header through an optocoupler for
hosts that cannot WoL from deep off. Read the electrical-safety notes in
Chapter 7.3 before wiring anything.
