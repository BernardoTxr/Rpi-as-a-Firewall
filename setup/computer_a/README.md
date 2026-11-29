# Computer A Setup Guide (Sender)

Computer A is the **sender** whose traffic is inspected. It connects to the
Raspberry Pi over WiFi and has no other path to Computer B — everything goes
through the RPi.

The Pi is the gateway at `192.168.4.1` on the `RPi-Guardian` network.

## 1. Connect to the firewall's WiFi

Join the WiFi network created by the Raspberry Pi:

- **SSID:** `RPi-Guardian`
- **Password:** `guardian123`

You should receive an IP in the `192.168.4.x` range via DHCP.

```bash
ping 192.168.4.1     # the Raspberry Pi (gateway)
ping 192.168.50.2    # Computer B, reachable through the RPi
```

## 2. Run the demo scripts

All scripts target Computer B (`192.168.50.2`). Override with `TARGET=...` if
needed. Run them from the repository root on Computer A:

| # | Script | Expected dashboard result |
|---|---|---|
| 1 | `bash setup/computer_a/demo_normal.sh` | 🟢 Allowed |
| 2 | `bash setup/computer_a/demo_blacklist.sh` | 🔴 Blocked - Blacklist |
| 3 | `bash setup/computer_a/demo_signature.sh` | 🔴 Blocked - Signature |
| 4 | `bash setup/computer_a/demo_beaconing.sh` | 🔴 Frequency response replaced (HTTP 403) |

Watch the dashboard on Computer B (`http://192.168.50.1:8501`) as each script
runs. Blacklist and signature matches are rejected before forwarding. The frequency
check runs after the upstream response, so those requests can appear in Computer B's
HTTP server log even when Computer A receives a 403.

## 3. How each demo triggers a stage

- **Blacklist** — sends `Host: blocked.demo`, an entry in
  [guardian/blacklist.txt](../../guardian/blacklist.txt).
- **Signature** — POSTs a body with `mining.subscribe` / `stratum+tcp`, matched
  by [guardian/signatures.txt](../../guardian/signatures.txt).
- **Frequency** — sends 15 requests in about 22 seconds; after more than 10
  requests within a 30-second window, the source IP is flagged (see `MAX_REQUESTS`
  in [guardian/detector.py](../../guardian/detector.py)). The code calls this
  “beaconing/C2”, but it is a rate heuristic rather than a malware classifier.

The counter is shared by requests from the same source IP. Wait at least 30 seconds
between demonstrations if you want the previous traffic to age out of the window.

> HTTP-only demo: use `http://` URLs. HTTPS is not intercepted in this setup.
