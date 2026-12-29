# Packet Feeder

![Packet Feeder Logo](./assets/packetfeeder_logo_256.png)

Packet Feeder is a PCAP-based traffic replay platform designed for security research and IDS/NDR testing.

It combines a CLI and a web-based GUI to inspect, rewrite, and replay network traffic, supporting multiple replay modes, MITRE ATT&CK-based attack simulations, and realistic lab environments.

---

## Features

### 1. PCAP File Management & Inspection

- Browse, upload, and delete PCAP files
- Inspect packet metadata and payload-related data
- Generate and upload rewritten PCAP copies with modified network fields (IPs, MACs, ports, DNS)

### 2. PCAP Replay & Live Editing

- Select, upload, and delete PCAP files
- Global traffic overview (IPs, TCP/UDP ports, DNS)
- On-the-fly traffic rewriting (IPs, ports, DNS)
- Packet and payload inspection

Replay modes:

- **Real-time** (timestamps respected)
- **Faster** (no timestamps, live progress)
- **Fastest** (full injection, tcpreplay-like)
- **Step-by-step** (packet-by-packet)

### 3. MITRE ATT&CK Attack Simulation

- PCAP-based techniques aligned with the MITRE ATT&CK matrix
- Replay predefined attack patterns for security testing
- Designed to simulate simple and repeatable attack techniques

### 4. Live Network Interaction (Experimental)

- Real traffic exchange between multiple systems
- Advanced lab-oriented IDS/NDR testing

## Architecture Overview

Packet Feeder follows a modular client-server architecture designed to support both interactive and automated workflows.

- **Frontend (GUI)**  
  A web-based interface built with React, providing PCAP management, traffic inspection, replay control, and live status updates.

- **CLI**  
  A command-line interface for automation, scripting, and headless execution of replays and MITRE techniques.

- **Backend API**  
  A Python backend based on Flask, exposing REST endpoints for PCAP management and control operations.

- **Replay Engine**  
  A Scapy-based packet injection engine responsible for replaying and rewriting traffic on a real network interface.

- **Real-Time Communication**  
  WebSocket (Socket.IO) channels used to stream replay progress, status, and control events between the backend and the GUI.

  ## Installation

Packet Feeder is composed of a Python backend and CLI, and a web-based frontend.

### Prerequisites

- Linux: the setup relies on Linux file capabilities
- Python 3.13 and [uv](https://docs.astral.sh/uv/getting-started/installation/)
- `setcap`/`getcap` (Debian/Ubuntu package `libcap2-bin`)
- Node.js 24 (`frontend/.nvmrc`) and npm, for the frontend only
- Docker, for the database (backend only)

### Setup

```bash
sh scripts/setup.sh
```

The script creates `.venv`, installs the Python and frontend dependencies at their locked
versions and configures `git blame`. It then asks before giving the venv's interpreter the
network capabilities Scapy needs (`sudo setcap`), so that nothing has to run as root.

It can be run again at any time: it only does what is missing. Run it again after a pull
that changes `uv.lock` or `frontend/package-lock.json`, or after deleting `.venv`.

Options:
- `--cli-only`: skip the frontend dependencies (the CLI doesn't need them)
- `--no-caps`: skip the capabilities step; sending packets will then need root

Don't run the server or the CLI with `sudo`: the capabilities make it unnecessary, and the
files they create would belong to root.

### Running

These commands run the app rather than install it, so they stay manual. The setup prints
them at the end:

```bash
docker compose up -d db          # once: Postgres on 127.0.0.1:5433
uv run alembic upgrade head      # after cloning, then after each pull that brings a migration
uv run python -m backend         # backend on http://127.0.0.1:5000
cd frontend && npm run dev       # frontend on http://localhost:3000
uv run python packetFeeder.py    # CLI
```

Python commands run from the repo root, npm commands from `frontend/`.

## KVM/libvirt + Open vSwitch Lab (PacketFeeder)

### Goal

This lab generates/replays traffic on an isolated network (lab-ovs) and captures it via a dedicated broker (no IDS engine installed). Traffic is copied with a persistent OVS mirror from lab-ovs to ids-ovs (via patch ports), then duplicated to the broker and ClearNDR using OpenFlow fanout on ids-ovs, with anti-return drop rules to prevent reinjection into the lab.

### Host components

- Debian host: KVM/libvirt + Open vSwitch.
- Bridges:
  - `br0`: **MGMT/Internet** (home LAN `192.168.1.0/24`, gateway `192.168.1.254`)
  - `lab-ovs`: **LAB** network (attack traffic `10.10.10.0/24`)
  - `wan-ovs`: **EXTERNAL** network (simulated attacker subnet `172.16.10.0/24`)
  - `ids-ovs`: **IDS feed** network (mirrored lab traffic distribution to sensors/engines)

### VMs and NICs

- **pfSense**
  - WAN: `br0`
  - LAN: `lab-ovs` (`10.10.10.1/24`)
  - OPT1 (External): `wan-ovs` (`172.16.10.1/24`)
- **attacker-ext** (simulated external attacker)
  - MGMT: `br0`
  - EXTERNAL: `wan-ovs` (**DHCP reservation** `172.16.10.40/24`)
- **attacker**
  - MGMT: `br0`
  - LAB: `lab-ovs` (**DHCP reservation** `10.10.10.10`)
- **debian-ssh**
  - LAB: `lab-ovs` (**DHCP reservation** `10.10.10.20`)
- **debian-web**
  - LAB: `lab-ovs` (**DHCP reservation** `10.10.10.40`)
- **winsrv**
  - LAB: `lab-ovs` (Windows Server 2025 target host / Domain Controller / **DHCP reservation** `10.10.10.30`)
- **win11**
  - LAB: `lab-ovs` (Windows 11 target host / **DHCP reservation** `10.10.10.50`)
- **broker**
  - MGMT: `br0`
  - CAPTURE: `ids-ovs` (`tap-brk-ids`,UP + PROMISC, **no IP**) — PCAP capture interface (receives mirrored lab traffic via `patch-ids2lab` fan-out)
- **clearndr**
  - MGMT: `br0`
  - SENSOR: `ids-ovs` (`tap-clear-ids`, UP + PROMISC, **no IP**) — NDR engine (receives mirrored lab traffic via fan-out)
- **snort**
  - MGMT: `br0`
  - SENSOR: `ids-ovs` (`tap-snort-ids`, UP + PROMISC, **no IP**) — Snort 3 IDS engine (receives mirrored lab traffic via fan-out, 4875 rules loaded)

### DNS / Domain

- Lab domain: `packetfeeder.lab`
- DNS is provided by pfSense (Unbound) with DHCP lease registration.
  - Examples: `attacker.packetfeeder.lab` → `10.10.10.10`, `debian-ssh.packetfeeder.lab` → `10.10.10.20`

### Capture (lab-ovs -> ids-ovs)

- `lab-ovs` uses an **OVS Mirror** to copy lab traffic to the IDS bus:
  - Mirror name: `mir-lab-to-ids`
  - `select_all=true` (mirrors all traffic on `lab-ovs`)
  - `output-port`: the `lab-ovs` patch interface toward `ids-ovs` (e.g., `patch-lab2ids`)
- The copied stream crosses the patch pair:
  - `patch-lab2ids` (on `lab-ovs`) <=> `patch-ids2lab` (on `ids-ovs`)

### Distribution (ids-ovs -> sensors)

- `ids-ovs` does **explicit fan-out** using OpenFlow (no generic `FLOOD`):
  - `in_port=patch-ids2lab` -> `output:tap-bkr-ids,output:tap-clear-ids`
  - `in_port=tap-bkr-ids` -> `drop` (anti-injection)
  - `in_port=tap-clear-ids` -> `drop` (anti-injection)
  - default -> `drop` (fail-closed)

### Schema

```
┌───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                        MGMT / HOME LAN (192.168.1.0/24)   GW/Internet: 192.168.1.254                              │
└───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘


===================================================== br0  (MGMT bridge) =========================================================
                     |                          |                         |                            |
                     |                          |                         |                            |
        ┌────────────▼─────────────┐  ┌─────────▼─────────────┐  ┌────────▼────────────────┐  ┌────────▼─────────────────┐
        │        pfSense VM        │  │      attacker VM      │  │       broker VM         │  │     attacker-ext VM      │
        │--------------------------│  │-----------------------│  │-------------------------│  │--------------------------│
        │ WAN NIC (br0) : DHCP     │  │ MGMT NIC (br0) : DHCP │  │ MGMT NIC (br0) : DHCP   │  │ MGMT NIC (br0) : DHCP    │
        └──────────────────────────┘  └───────────────────────┘  └─────────────────────────┘  └──────────────────────────┘


==================================================== wan-ovs  (EXTERNAL bridge) ====================================================
                     |                          |
                     |                          |
        ┌────────────▼─────────────┐  ┌─────────▼────────────────┐
        │        pfSense VM        │  │     attacker-ext VM      │
        │--------------------------│  │--------------------------│
        │ OPT1 (wan-ovs):          │  │ EXTERNAL (wan-ovs):      │
        │ 172.16.10.1/24           │  │ 172.16.10.40/24          │
        └──────────────────────────┘  └──────────────────────────┘



======================================================================= lab-ovs  (LAB bridge) ==================================================================
                     |                          |                         |                            |                            |                       |
                     |                          |                         |                            |                            |                       |
        ┌────────────▼─────────────┐  ┌─────────▼─────────────┐  ┌────────▼────────────────┐  ┌────────▼────────────────┐  ┌────────▼───────────┐  ┌────────▼───────────┐
        │        pfSense VM        │  │      attacker VM      │  │     debian-ssh VM       │  │     debian-web VM       │  │   winsrv VM (DC)   │  │      win 11 VM     │
        │--------------------------│  │-----------------------│  │-------------------------│  │-------------------------│  │--------------------│  │--------------------│
        │ LAN NIC (lab-ovs):       │  │ LAB NIC (lab-ovs):    │  │ LAB NIC (lab-ovs):      │  │ LAB NIC (lab-ovs):      │  │ LAB NIC (lab-ovs): │  │ LAB NIC (lab-ovs): │
        │ 10.10.10.1/24            │  │ 10.10.10.10/24        │  │ 10.10.10.20/24          │  │ 10.10.10.40/24          │  │ 10.10.10.30/24     │  │ 10.10.10.50/24     │
        └──────────────────────────┘  └───────────────────────┘  └─────────────────────────┘  └─────────────────────────┘  └────────────────────┘  └────────────────────┘



==================================================== ids-ovs  (IDS FEED BUS) ========================================================
                     |                             |                            |
                     |                             |                            |
        ┌────────────▼─────────────┐  ┌────────────▼────────────┐  ┌────────────▼─────────────┐
        │       broker VM          │  │       ClearNDR VM       │  │           Snort          │
        │--------------------------│  │-------------------------│  │--------------------------│
        │ SENSOR NIC (ids-ovs):    │  │ SENSOR NIC (ids-ovs):   │  │ SENSOR NIC (ids-ovs):    │
        │ tap-bkr-ids              │  │ tap-clear-ids           │  │ tap-snort-ids            │
        │ NO IP / promisc / PCAP   │  │ NO IP / promisc         │  │ NO IP / promisc          │
        └──────────────────────────┘  └─────────────────────────┘  └──────────────────────────┘

```

## Roadmap

### Lab

- [x] KVM/libvirt + Open vSwitch host (bridges: `lab-ovs`, `ids-ovs`)
- [x] pfSense routing/NAT on `lab-ovs` (`10.10.10.1/24`)
- [x] DHCP/DNS on pfSense (`packetfeeder.lab`) with reservations
- [x] Broker VM up
- [x] Selective OVS mirroring on `lab-ovs` (attacker/victims → broker CAPTURE)
- [x] Add more victims/workloads and expand mirror selection
- [x] IDS engines on `ids-ovs`
  - [x] ClearNDR
  - [x] Snort
  - [ ] Zeek

### PCAP File Management

- [x] PCAP upload, listing, and deletion
- [x] PCAP inspection and metadata extraction
- [x] Generation of rewritten PCAP copies
- [x] Traffic field rewriting (IPs, MACs, ports, DNS)

### Replay Engine

- [x] PCAP replay through real network interfaces
- [x] Multiple replay modes:
  - [x] real-time (timestamps respected)
  - [x] accelerated replay (with progress)
  - [x] full-speed injection
  - [x] step-by-step execution
- [x] Replay progress tracking and status reporting

### MITRE ATT&CK Mode

- [x] PCAP-based technique definitions
- [x] Frontend MITRE mode
- [ ] MITRE ATT&CK–aligned attack techniques
  - [ ] Reconnaissance (TA0043)
    - [x] T1595 — Active Scanning (parent: external IP block scanning)
    - [ ] T1595.002 — Active Scanning: Vulnerability Scanning
    - [ ] T1595.003 — Active Scanning: Wordlist Scanning
  - [x] Discovery (TA0007)
    - [x] T1018 — Remote System Discovery
    - [x] T1046 — Network Service Discovery
    - [x] T1069.002 — Permission Groups Discovery: Domain Groups
    - [x] T1083 — File and Directory Discovery
    - [x] T1087.002 — Account Discovery: Domain Account
    - [x] T1135 — Network Share Discovery
    - [x] T1201 — Password Policy Discovery
  - [ ] Credential Access (TA0006)
    - [x] T1003 — OS Credential Dumping
    - [x] T1003.001 — OS Credential Dumping: LSASS Memory
    - [x] T1003.003 — OS Credential Dumping: NTDS
    - [x] T1110.001 — Brute Force: Password Guessing
    - [x] T1110.003 — Brute Force: Password Spraying
    - [x] T1110.004 — Brute Force: Credential Stuffing
    - [ ] T1187 — Forced Authentication
    - [ ] T1557.001 — Adversary-in-the-Middle: LLMNR/NBT-NS Poisoning
    - [ ] T1557.002 — Adversary-in-the-Middle: ARP Cache Poisoning
    - [x] T1558.003 — Steal or Forge Kerberos Tickets: Kerberoasting
    - [x] T1558.004 — Steal or Forge Kerberos Tickets: AS-REP Roasting
  - [x] Defense Evasion (TA0005)
    - [x] T1550.002 — Use Alternate Authentication Material: Pass the Hash
    - [x] T1550.003 — Use Alternate Authentication Material: Pass the Ticket
  - [x] Lateral Movement (TA0008)
    - [x] T1021.001 — Remote Services: Remote Desktop Protocol
    - [x] T1021.002 — Remote Services: SMB/Windows Admin Shares
    - [x] T1021.004 — Remote Services: SSH
    - [x] T1021.006 — Remote Services: Windows Remote Management
    - [x] T1210 — Exploitation of Remote Services
    - [x] T1021.003 — Remote Services: Distributed Component Object Model
  - [x] Collection (TA0009)
    - [x] T1039 — Data from Network Shared Drive
  - [x] Execution (TA0002)
    - [x] T1053.005 — Scheduled Task/Job: Scheduled Task
  - [ ] Persistence (TA0003)
    - [x] T1505.003 — Server Software Component: Web Shell
    - [x] T1136.002 — Create Account: Domain Account
  - [x] Exfiltration (TA0010)
    - [x] T1048.001 — Exfiltration Over Alternative Protocol: DNS
    - [x] T1048.003 — Exfiltration Over Alternative Protocol: HTTP
  - [ ] Command and Control (TA0011)
    - [x] T1071.001 — Application Layer Protocol: Web Protocols
    - [x] T1071.004 — Application Layer Protocol: DNS
    - [x] T1090.001 — Proxy: Internal Proxy
    - [x] T1095 — Non-Application Layer Protocol
    - [ ] T1102 — Web Service
    - [x] T1568.002 — Dynamic Resolution: Domain Generation Algorithms
    - [ ] T1572 — Protocol Tunneling

### Attack Builder

- [x] Compose attack scenarios from event PCAPs
- [x] Reorder / duplicate / remove steps
- [x] Basic pacing (delays between steps)
- [x] Build a single PCAP (merged timeline)
- [ ] Export scenario config
- [x] Simple builder UI (timeline / drag-and-drop)

### Live Network Interaction

- [ ] Real traffic exchange between multiple systems
- [ ] Hybrid replay and live traffic execution
- [ ] Advanced lab-oriented workflows
