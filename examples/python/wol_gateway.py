#!/usr/bin/env python3
"""wol_gateway.py - the SERVER side: an authenticated Wake-on-LAN gateway.

This is how you "secure WoL" (see Chapter 2.6): the gateway is the ONLY thing
allowed to emit Magic Packets, it runs on the target segment / management VLAN,
and every wake is authenticated, authorized against an inventory, rate-limited
and logged. Clients never broadcast directly; they call this API.

Endpoints (JSON over HTTP; put TLS in front via a reverse proxy, or extend with
ssl.SSLContext for mutual TLS):

    GET  /healthz                      -> {"status":"ok"}
    GET  /devices        (auth)        -> the inventory (names -> MAC)
    POST /wake           (auth)        -> {"device":"nas"} or {"mac":"..."}

Authentication: a bearer token in the Authorization header, compared in constant
time. Authorization: the target must be in the inventory (allowlist). Every
attempt is written to an audit log.

    WOL_TOKEN=s3cret ./wol_gateway.py --inventory devices.json -p 8080
    curl -H "Authorization: Bearer s3cret" -d '{"device":"nas"}' localhost:8080/wake

Stdlib only; depends on wol.py (same directory) for packet construction.
"""
import argparse
import hmac
import json
import logging
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import wol  # reuse the tested builder/sender

log = logging.getLogger("wol-gateway")
audit = logging.getLogger("wol-gateway.audit")

# --- configuration populated in main() ---
CONFIG = {
    "token": "",
    "inventory": {},          # name -> {"mac":..., "broadcast":...}
    "broadcast": "255.255.255.255",
    "port_wol": 9,
    "rate": {},               # client-ip -> [timestamps] (simple window limiter)
    "rate_max": 10,           # max wakes per window
    "rate_window": 60.0,      # seconds
}


def authorized(headers) -> bool:
    got = headers.get("Authorization", "")
    prefix = "Bearer "
    if not got.startswith(prefix):
        return False
    # constant-time comparison to avoid timing leaks
    return hmac.compare_digest(got[len(prefix):], CONFIG["token"])


def rate_ok(client_ip: str) -> bool:
    now = time.monotonic()
    hist = [t for t in CONFIG["rate"].get(client_ip, []) if now - t < CONFIG["rate_window"]]
    if len(hist) >= CONFIG["rate_max"]:
        CONFIG["rate"][client_ip] = hist
        return False
    hist.append(now)
    CONFIG["rate"][client_ip] = hist
    return True


class Handler(BaseHTTPRequestHandler):
    server_version = "wol-gateway/1.0"

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # route http.server logs through logging
        log.debug("%s - %s", self.address_string(), fmt % args)

    def do_GET(self):
        if self.path == "/healthz":
            return self._json(200, {"status": "ok"})
        if self.path == "/devices":
            if not authorized(self.headers):
                return self._json(401, {"error": "unauthorized"})
            return self._json(200, {"devices": {k: v["mac"] for k, v in CONFIG["inventory"].items()}})
        return self._json(404, {"error": "not found"})

    def do_POST(self):
        client = self.client_address[0]
        if self.path != "/wake":
            return self._json(404, {"error": "not found"})
        if not authorized(self.headers):
            audit.warning("DENY auth client=%s", client)
            return self._json(401, {"error": "unauthorized"})
        if not rate_ok(client):
            audit.warning("DENY rate client=%s", client)
            return self._json(429, {"error": "rate limited"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._json(400, {"error": "bad json"})

        # Resolve the target: a named device (allowlist) or an explicit MAC.
        if "device" in req:
            dev = CONFIG["inventory"].get(req["device"])
            if not dev:
                audit.warning("DENY unknown-device client=%s device=%s", client, req["device"])
                return self._json(404, {"error": "unknown device"})
            mac, bcast = dev["mac"], dev.get("broadcast", CONFIG["broadcast"])
        elif "mac" in req:
            mac, bcast = req["mac"], req.get("broadcast", CONFIG["broadcast"])
            # Even an explicit MAC must be in the inventory (no arbitrary wakes).
            if mac.lower() not in {d["mac"].lower() for d in CONFIG["inventory"].values()}:
                audit.warning("DENY mac-not-in-inventory client=%s mac=%s", client, mac)
                return self._json(403, {"error": "mac not in inventory"})
        else:
            return self._json(400, {"error": "give 'device' or 'mac'"})

        try:
            pkt = wol.build_packet(wol.parse_mac(mac))
            wol.send(pkt, bcast, CONFIG["port_wol"])
        except (ValueError, OSError) as e:
            audit.error("FAIL client=%s mac=%s err=%s", client, mac, e)
            return self._json(500, {"error": str(e)})

        audit.info("WAKE client=%s mac=%s broadcast=%s", client, mac, bcast)
        return self._json(202, {"status": "accepted", "mac": mac, "broadcast": bcast})


def main():
    ap = argparse.ArgumentParser(description="Authenticated Wake-on-LAN gateway.")
    ap.add_argument("-b", "--bind", default="0.0.0.0")
    ap.add_argument("-p", "--port", type=int, default=8080)
    ap.add_argument("--inventory", help="JSON file: {name: {mac, broadcast?}}")
    ap.add_argument("--broadcast", default="255.255.255.255")
    ap.add_argument("--audit-log", default="-", help="audit log file ('-' = stderr)")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    if args.audit_log != "-":
        h = logging.FileHandler(args.audit_log)
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        audit.addHandler(h)
        audit.propagate = False

    CONFIG["token"] = os.environ.get("WOL_TOKEN", "")
    if not CONFIG["token"]:
        raise SystemExit("set WOL_TOKEN in the environment (the bearer token)")
    CONFIG["broadcast"] = args.broadcast
    if args.inventory:
        with open(args.inventory, encoding="utf-8") as f:
            CONFIG["inventory"] = json.load(f)
    log.info("gateway on %s:%d, %d device(s) in inventory", args.bind, args.port, len(CONFIG["inventory"]))

    ThreadingHTTPServer((args.bind, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
