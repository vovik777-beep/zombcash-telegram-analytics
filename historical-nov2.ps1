$ErrorActionPreference = "Stop"
# This queries posts dated Nov 2, 2026. It cannot recreate snapshots from that day.
& .\.venv\Scripts\python.exe .\collector.py --since "2026-11-02T00:00:00+02:00" --limit 500 --graphs
