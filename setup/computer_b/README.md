# Computer B Setup Guide (Destination + Dashboard Viewer)

Computer B is the **destination** of Computer A's traffic and the machine you
use to **watch the dashboard**. It connects to the Raspberry Pi via a direct
Ethernet cable.

The direct Ethernet link uses `192.168.50.1` on the Pi and `192.168.50.2`
on Computer B.

## 1. Prerequisites

- Linux machine with Python 3 and an Ethernet port.
- Ethernet cable from the RPi `eth0` to this machine.
- A web browser (to open the dashboard).

## 2. Start the target server

From the repository root on Computer B:

```bash
sudo bash setup/computer_b/start_target.sh eth0
```

Replace `eth0` with your Ethernet interface name if different
(check with `ip link`). The script:

1. Assigns static IP **192.168.50.2/24**.
2. Pings the RPi (192.168.50.1) to confirm the link.
3. Stops a running `apache2` or `nginx` service to free port 80, without changing
   whether those services start at boot.
4. Serves the current directory over HTTP on **port 80** — this is what Computer A targets.

Use a dedicated lab machine; restart any stopped web service after the demonstration.

Keep this terminal open to compare its access log with the dashboard. Blacklist
and signature matches are rejected in the request hook and should not reach this
server. Frequency decisions run in the response hook: those requests may already
appear here before the proxy returns a 403 to Computer A.

## 3. Open the dashboard

In a browser on Computer B, go to:

```
http://192.168.50.1:8501
```

You'll see live events: green = allowed, red = a rule fired, with the category
and source IP. A red frequency event means the response was replaced; it does not
prove the request was prevented from reaching the target.

## 4. Validation

| Check | Command | Expected |
|---|---|---|
| Static IP set | `ip addr show eth0` | shows `192.168.50.2` |
| Link to RPi | `ping 192.168.50.1` | reply from the RPi |
| HTTP server up | `ss -tlnp \| grep :80` | python http.server |
| Dashboard reachable | open `http://192.168.50.1:8501` | dashboard loads |
