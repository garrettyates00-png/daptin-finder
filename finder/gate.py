"""Decide whether a scheduled run should scan.

The workflow fires hourly. GitHub cron is UTC-only and often delays or drops runs,
so instead of trusting the cron hour we catch up: scan if the most recent
6 AM / 12 PM / 5 PM Memphis slot has passed and no scan has happened since it.
Manual runs always scan.
"""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Chicago")
SLOTS = (6, 12, 17)
RESULTS = Path(__file__).resolve().parent.parent / "docs" / "data" / "results.json"


def last_slot(now):
    for back in range(0, 3):
        day = (now - timedelta(days=back)).date()
        for h in sorted(SLOTS, reverse=True):
            t = datetime(day.year, day.month, day.day, h, tzinfo=TZ)
            if t <= now:
                return t
    raise RuntimeError("unreachable")


def should_run(now, last_run_iso):
    slot = last_slot(now)
    if not last_run_iso:
        return True, slot
    last = datetime.fromisoformat(last_run_iso).astimezone(TZ)
    return last < slot, slot


def main():
    run = True
    if os.environ.get("EVENT_NAME") == "schedule":
        try:
            last = json.loads(RESULTS.read_text()).get("stats", {}).get("last_run")
        except Exception:  # noqa: BLE001
            last = None
        now = datetime.now(TZ)
        run, slot = should_run(now, last)
        print(f"now {now:%a %H:%M %Z}, last slot {slot:%a %H:%M}, last scan {last}; run={run}")
    with open(os.environ.get("GITHUB_OUTPUT", "/dev/stdout"), "a") as f:
        f.write(f"run={'true' if run else 'false'}\n")


if __name__ == "__main__":
    main()
