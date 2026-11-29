# Raspberry Pi Setup Guide (RPi Guardian)

The Raspberry Pi sits between Computer A and Computer B: Computer A joins
its WiFi access point, and Computer B connects over Ethernet. It redirects
**HTTP traffic on TCP/80** to the inspection proxy and hosts the dashboard.
Other forwarded traffic is not inspected by the Python detector.

| Interface | Connection | Address |
| --- | --- | --- |
| `wlan0` | WiFi access point for Computer A | `192.168.4.1/24` |
| `eth0` | Direct Ethernet link to Computer B | `192.168.50.1/24` |

## 1. Prerequisites

- Raspberry Pi 3B+ or newer with built-in WiFi, running Raspberry Pi OS Lite (64-bit).
- Ethernet cable from the RPi `eth0` directly to Computer B.
- This repository copied onto the RPi (e.g. in `~/Rpi-as-a-Firewall`).

## 2. One-time setup

From the repository root on the RPi:

```bash
(cd setup/rpi && sudo bash setup_rpi.sh)
```

This installs packages, assigns static IPs (`eth0` 192.168.50.1, `wlan0`
192.168.4.1), enables IP forwarding, deploys the `hostapd`, `dnsmasq` and
`nftables` configs, starts the WiFi access point + DHCP, and installs
`mitmproxy` (via pipx) and `streamlit`.

> The WiFi network is **SSID `RPi-Guardian`**, password **`guardian123`**
> (change these in [hostapd.conf](hostapd.conf)).

The script changes the Pi's network settings and replaces its nftables ruleset.
Use the dedicated lab setup described above. Static address persistence is configured
only when `/etc/dhcpcd.conf` is present; on an image managed by NetworkManager,
configure persistent addresses separately before rebooting.

## 3. Start the firewall + dashboard

From the repository root:

```bash
bash setup/rpi/start_guardian.sh
```

This launches:

- `mitmdump` (transparent mode) on port **8080**, running
  [guardian/detector.py](../../guardian/detector.py)
- the Streamlit dashboard on **http://192.168.50.1:8501**

Leave this running during the demo. Press `Ctrl+C` to stop both.

## 4. Validation

| Check | Command | Expected |
|---|---|---|
| eth0 → B | `ping 192.168.50.2` | reply from B |
| IP forwarding | `cat /proc/sys/net/ipv4/ip_forward` | `1` |
| NAT rules | `sudo nft list ruleset` | prerouting redirect + postrouting masquerade |
| Proxy listening | `ss -tlnp \| grep 8080` | mitmdump process |
| Dashboard listening | `ss -tlnp \| grep 8501` | streamlit process |

## 5. Detection tuning

- Blocked hosts: [guardian/blacklist.txt](../../guardian/blacklist.txt)
- Payload regexes: [guardian/signatures.txt](../../guardian/signatures.txt)
- Request-frequency thresholds: `MAX_REQUESTS` / `WINDOW_SECONDS` in
  [guardian/detector.py](../../guardian/detector.py)

Restart `start_guardian.sh` after editing these files. Blacklist and signature
matches return a 403 before forwarding. The frequency decision runs in the
**response hook**, so it can replace the response after the target has received
the request. Its “beaconing/C2” label is a request-count heuristic.

## Notes

- **HTTP-only demo.** Only TCP/80 is redirected into the proxy. HTTPS
  interception (SSL bump) would require installing the mitmproxy CA on
  Computer A and redirecting TCP/443; it is intentionally out of scope here.
- **No auto-start.** Services are started manually for the demo. To survive a
  reboot you would add systemd units, which is not covered here.
