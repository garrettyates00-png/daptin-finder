"""Decide whether a scheduled run should proceed.

GitHub cron is UTC only, so the workflow fires at both the CST and CDT UTC hours
and this gate keeps the one that lands on 6 AM, 12 PM or 5 PM in Memphis.
Uses the cron expression's hour (not the clock) so GitHub's queue delays don't matter.
"""
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

TARGET_HOURS = {6, 12, 17}


def main():
    event = os.environ.get("EVENT_NAME", "")
    sched = os.environ.get("SCHEDULE", "")
    run = True
    if event == "schedule" and sched:
        utc_hour = int(sched.split()[1])
        today = datetime.now(timezone.utc).replace(hour=utc_hour, minute=0, second=0, microsecond=0)
        local = today.astimezone(ZoneInfo("America/Chicago"))
        run = local.hour in TARGET_HOURS
        print(f"cron '{sched}' -> {local:%H:%M %Z}; run={run}")
    with open(os.environ.get("GITHUB_OUTPUT", "/dev/stdout"), "a") as f:
        f.write(f"run={'true' if run else 'false'}\n")


if __name__ == "__main__":
    main()
