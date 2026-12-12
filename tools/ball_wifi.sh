#!/usr/bin/env bash
# Keep the laptop's Wi-Fi on the ESP's access point while internet stays on LAN.
# Re-joins automatically whenever the ESP reboots. Ctrl+C to stop.
#   tools/ball_wifi.sh [SSID]      (default: BallMotorTest)
set -u

SSID="${1:-BallMotorTest}"
IFACE="${IFACE:-$(nmcli -t -f DEVICE,TYPE dev | awk -F: '$2=="wifi"{print $1; exit}')}"

# Route only 192.168.4.x over Wi-Fi; ignore the ESP's DHCP router/DNS.
nmcli con modify "$SSID" ipv4.never-default yes ipv4.ignore-auto-dns yes ipv6.method disabled \
  connection.autoconnect-priority 10 >/dev/null 2>&1

echo "keeping $IFACE on \"$SSID\" (Ctrl+C to stop)"
while true; do
  current=$(nmcli -t -f DEVICE,CONNECTION dev | awk -F: -v i="$IFACE" '$1==i{print $2}')
  if [[ "$current" != "$SSID" ]]; then
    nmcli dev wifi rescan ifname "$IFACE" >/dev/null 2>&1
    if nmcli -t -f SSID dev wifi list ifname "$IFACE" | grep -qx "$SSID"; then
      if nmcli con up "$SSID" ifname "$IFACE" >/dev/null 2>&1; then
        echo "$(date +%T) connected to $SSID — open http://192.168.4.1"
      fi
    fi
  fi
  sleep 3
done
