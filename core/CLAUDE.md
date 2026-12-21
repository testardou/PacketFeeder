# Core

The hexagon: pure Python/Scapy engine (read, inspect, rewrite, merge, replay PCAPs) used by
two adapters, `cli/` and `backend/`. Adapters depend on core, never the reverse.

## Rules
- Never import `flask`, `backend/` or `cli/`.
- No presentation: no `print`, `rich` or `tqdm`. Return data; log with
  `logging.getLogger(__name__)`. Progress and stop requests come in as parameters
  (callbacks) supplied by the adapter.
- Errors: raise exceptions from `core/exceptions.py` (base `CoreError`), never print and
  carry on. Adapters translate them (domain exception, HTTP code, CLI message).
- Packet logic (Scapy) lives here: adapters call a core function instead of importing Scapy.
- Data paths: `utils/get_project_root.py`, `get_tactic_dir.py`, `get_technique_dir.py`;
  no paths relative to the current directory.
- The faster mode (speed=1) sends one packet at a time on purpose, for a real-time trace:
  don't change that without asking.

## Current state (being refactored)
`display/`, `pcap/pcap_infos_table.py` and the prints in `replay/`, `pcap/` and `mitre/`
break the rules above; `core/exceptions.py` doesn't exist yet; `cli/` and `backend/` still
import Scapy and duplicate core logic (replay loop, packet filter). Don't extend these patterns.
