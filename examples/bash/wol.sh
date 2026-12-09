#!/usr/bin/env bash
# wol.sh - send a Wake-on-LAN Magic Packet from pure Bash, using /dev/udp.
#
# Bash's /dev/udp/HOST/PORT pseudo-device opens a UDP socket; we write the
# 102-byte Magic Packet (6x 0xFF + 16x MAC) to it. No external tool needed,
# though it cannot set SO_BROADCAST, so send to a *specific* broadcast address
# the kernel already routes as broadcast, or use the wakeonlan/etherwake
# wrappers below for proper broadcast sockets.
#
# Usage: wol.sh [-b BROADCAST] [-p PORT] [-n] MAC
#   -b broadcast/destination   (default 255.255.255.255)
#   -p UDP port                (default 9)
#   -n dry run: print the hex packet, do not send
set -euo pipefail

bcast=255.255.255.255; port=9; dry=0
while getopts "b:p:nh" o; do
  case $o in
    b) bcast=$OPTARG ;; p) port=$OPTARG ;; n) dry=1 ;;
    h) sed -n '2,12p' "$0"; exit 0 ;; *) exit 2 ;;
  esac
done
shift $((OPTIND - 1))
[ $# -ge 1 ] || { echo "usage: wol.sh [-b bcast] [-p port] [-n] MAC" >&2; exit 2; }
mac=$1

# Validate and normalize the MAC to 12 hex chars.
hex=$(printf '%s' "$mac" | tr -d ':-' | tr 'A-F' 'a-f')
[[ $hex =~ ^[0-9a-f]{12}$ ]] || { echo "error: invalid MAC '$mac'" >&2; exit 2; }

# Build the packet as a hex string: 6x ff, then the MAC 16 times.
payload="ffffffffffff"
for _ in $(seq 16); do payload+="$hex"; done

if [ "$dry" = 1 ]; then
  echo "# 102 bytes for $mac -> $bcast:$port"
  # shellcheck disable=SC2001  # sed is clearest for "space every 2 chars"
  echo "$payload" | sed 's/../& /g'
  exit 0
fi

# Prefer a proper broadcast-capable tool when present (handles SO_BROADCAST).
if command -v wakeonlan >/dev/null 2>&1; then
  exec wakeonlan -i "$bcast" -p "$port" "$mac"
elif command -v etherwake >/dev/null 2>&1; then
  exec etherwake "$mac"            # layer-2; needs root and an interface
fi

# Fallback: /dev/udp. Convert the hex payload to raw bytes and write it.
# (Works for directed broadcast addresses the kernel routes without
# SO_BROADCAST; for 255.255.255.255 install wakeonlan/etherwake.)
exec 3<>"/dev/udp/$bcast/$port" || {
  echo "error: cannot open /dev/udp/$bcast/$port (try installing wakeonlan)" >&2
  exit 1
}
printf '%b' "$(printf '%s' "$payload" | sed 's/../\\x&/g')" >&3
exec 3>&-
echo "sent 102-byte magic packet for $mac to $bcast:$port"
