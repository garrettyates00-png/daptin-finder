# 🐾 Daptin Finder

Searching rescue listings for **Daptin C's** (MAS-A-61195), a leopard-merle girl who left Memphis Animal Services for a rescue in late Nov 2026.

**Site:** https://garrettyates00-png.github.io/daptin-finder/

## How it works
- `.github/workflows/finder.yml` checks hourly; `finder/gate.py` scans once per 6 AM / 12 PM / 5 PM Memphis slot and catches up if GitHub drops a run.
- Sources: Adopt-a-Pet shelter pages near Memphis, RescueGroups API, Petfinder API (if keys), and direct rescue-site photo scans (`finder/config.py`).
- Each new dog is scored against `reference/` photos: perceptual hash (reposted MAS photos), CLIP similarity (new photos of a look-alike), and text (her name, ID, coat words).
- Results land in `docs/data/results.json`; the site reads them. Scores >= 70 push to your phone via ntfy.

## Secrets (Settings > Secrets and variables > Actions)
| Name | Needed for |
|---|---|
| `NTFY_TOPIC` | phone alerts (subscribe to the same topic in the ntfy app) |
| `RESCUEGROUPS_KEY` | RescueGroups source |
| `PETFINDER_KEY`, `PETFINDER_SECRET` | Petfinder source, if their API still works |
| `RSS_FEEDS` | Google Alerts RSS feed URLs, one per line |

Run a scan anytime: Actions > Daptin Finder scan > Run workflow.
