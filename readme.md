# RPi Guardian — Raspberry Pi HTTP Firewall Lab

A small network-security lab built around a Raspberry Pi: inspect HTTP requests, apply simple detection rules, record events in SQLite, and follow them in a live Streamlit dashboard.

Developed by **Isabela Gregio and Bernardo A. Teixeira** for a **Digital Systems class at Escola Politécnica da Universidade de São Paulo (USP)**. The project brings together network configuration, Python services, traffic inspection, and a physical three-device setup.

[Technical report (Portuguese)](docs/relatorio.pdf) · [Detector](guardian/detector.py) · [Dashboard](guardian/dashboard.py)

## The lab

Computer A joins the Raspberry Pi's Wi-Fi network. The Pi routes traffic to Computer B over Ethernet and redirects HTTP/80 into a transparent mitmproxy process. A separate Streamlit interface reads the event log.

| Device | Role | Lab address |
| --- | --- | --- |
| Computer A | Generates normal and test traffic over Wi-Fi | Assigned by DHCP on `192.168.4.0/24` |
| Raspberry Pi | Access point, HTTP inspection proxy, SQLite logger, dashboard | `wlan0: 192.168.4.1`; `eth0: 192.168.50.1` |
| Computer B | Runs the destination HTTP server and displays the dashboard | `192.168.50.2` |

## What it demonstrates

| Check | Implementation | Current behavior |
| --- | --- | --- |
| Host blacklist | Matches the request host against [`blacklist.txt`](guardian/blacklist.txt) | Returns HTTP 403 before forwarding a matching request |
| Payload signatures | Searches URL, headers, and body using [`signatures.txt`](guardian/signatures.txt) | Returns HTTP 403 before forwarding a matching request |
| Request frequency | Counts requests per source IP in a sliding window | Flags excessive frequency and replaces the response with HTTP 403 |
| Event logging | Background SQLite writer | Records source, host, method, category, and action |
| Visualization | Streamlit dashboard | Displays allowed and flagged events |

The frequency decision currently runs in mitmproxy's **response hook**. The upstream server may therefore already have received that request. A red frequency event in the dashboard does not establish that the request was stopped before reaching Computer B. The code's “beaconing/C2” label describes a request-count heuristic, not a validated malware classifier.

## Reproduce the demonstration

Use a Raspberry Pi 3B+ or newer with Wi-Fi, Raspberry Pi OS Lite (64-bit), two computers, and an Ethernet cable. The setup script changes interface addresses, routing, DHCP, and firewall configuration; use the documented isolated lab topology.

Follow the device guides in order:

1. [Raspberry Pi setup](setup/rpi/README.md)
2. [Computer B: target server](setup/computer_b/README.md)
3. [Computer A: sender](setup/computer_a/README.md)

From the repository root **on the Raspberry Pi**:

```bash
(cd setup/rpi && sudo bash setup_rpi.sh)
bash setup/rpi/start_guardian.sh
```

On **Computer B**, from its repository copy:

```bash
sudo bash setup/computer_b/start_target.sh eth0
```

Replace `eth0` with the target computer's actual Ethernet interface. Open the dashboard at **http://192.168.50.1:8501**.

On **Computer A**, after joining the Pi's Wi-Fi network:

```bash
bash setup/computer_a/demo_normal.sh
bash setup/computer_a/demo_blacklist.sh
bash setup/computer_a/demo_signature.sh
bash setup/computer_a/demo_beaconing.sh
```

Compare the dashboard with Computer B's HTTP log. Blacklist and signature matches are rejected in the request hook; frequency events have the response-stage limitation described above. Press `Ctrl+C` in the Pi's launcher terminal to stop its proxy and dashboard.

## Check the detector without hardware

The bounded hook tests use only Python's standard library and fake flows:

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q guardian tests
```

They check request-stage rejections, response-stage frequency handling, expiry,
source isolation, event logging, and shutdown. They do not validate transparent
proxying or the physical network; use the three-device demonstration for that.

## Source map

| Path | Contents |
| --- | --- |
| [`guardian/detector.py`](guardian/detector.py) | Detection rules and mitmproxy hooks |
| [`guardian/db.py`](guardian/db.py) | Asynchronous SQLite event persistence |
| [`guardian/dashboard.py`](guardian/dashboard.py) | Streamlit event viewer |
| [`setup/rpi/`](setup/rpi/) | Access-point, DHCP, nftables, setup, and launcher files |
| [`setup/computer_a/`](setup/computer_a/) | Reproducible traffic demonstrations |
| [`setup/computer_b/`](setup/computer_b/) | Destination HTTP-server setup |
| [`docs/relatorio.pdf`](docs/relatorio.pdf) | Original course report |

## Scope

This is a course prototype for **HTTP on TCP/80**. HTTPS payload inspection is not enabled, the rules are deliberately simple, and services start manually. The lab is useful for understanding traffic flow and inspection decisions; it does not establish production-grade intrusion-detection coverage. The original report and setup guides document the project history; the behavior table above reflects the current detector implementation.
