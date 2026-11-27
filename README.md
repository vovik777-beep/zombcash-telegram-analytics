# ZombieCash Telegram Analytics

Read-only Telegram channel analytics collector for @ZOMBCASH. It records message counters over time in a local SQLite database and exposes a localhost-only JSON/CSV API.

## Requirements
- Windows 10/11
- Python 3.11 or 3.12 (recommended)
- A Telegram account and API credentials from https://my.telegram.org

## Install
1. Download this repository (Code → Download ZIP) and extract it.
2. Open PowerShell in the extracted folder.
3. Run `Set-ExecutionPolicy -Scope Process Bypass` if scripts are blocked.
4. Run `./install.ps1`.
5. Edit the generated `.env` and enter `TG_API_ID` and `TG_API_HASH`.
6. Run `./collect.ps1`. First login requests your phone number, Telegram code and optional 2FA password.

## Commands
- `./collect.ps1` — collect recent posts (default 80)
- `./historical-nov2.ps1` — query posts from 2026-11-02; historical counters cannot be recreated retroactively
- `./export.ps1` — export latest counters to CSV
- `./run-api.ps1` — start local API on 127.0.0.1:8767
- `./schedule-hourly.ps1` — create an hourly Windows scheduled task

API: `/health`, `/summary`, `/posts`, `/post/{message_id}/history`, `/export.csv`.

## Security
Never commit `.env`, Telegram session files, SQLite databases, CSV exports or logs. The collector is read-only: it does not send, edit, delete, or react to messages. The API binds to localhost only.

## Data limitations
Telegram only provides the counters/statistics currently available to the logged-in account. Snapshots begin when collection starts; the tool cannot reconstruct hourly history from before installation. Per-message graph access depends on channel permissions and Telegram availability.
