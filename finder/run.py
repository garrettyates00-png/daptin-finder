"""Entry point: python -m finder.run"""
import json

import imagehash
import os
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from . import config
from .match import Matcher
from .mas_watch import check as mas_check
from .notify import notify, notify_text
from .sources import adoptapet, petfinder, rescuegroups, rss, sites

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data"
STATE = DATA / "state.json"
RESULTS = DATA / "results.json"

SOURCES = [("Adopt-a-Pet", adoptapet), ("RescueGroups", rescuegroups), ("Petfinder", petfinder), ("Rescue sites", sites), ("Google Alerts", rss)]


def _load(p, default):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return default


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    state = _load(STATE, {"seen": {}})
    state["now"] = now
    results = _load(RESULTS, {"candidates": [], "runs": [], "stats": {}})
    logs = []

    def log(msg):
        print(msg, flush=True)
        logs.append(msg)

    started = time.time()
    matcher = Matcher(log)
    seen = state["seen"]
    by_key = {c["key"]: c for c in results["candidates"]}
    source_status, new_hits, scored = [], [], 0

    for label, mod in SOURCES:
        t0 = time.time()
        try:
            cands = mod.fetch(state, log)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            source_status.append({"source": label, "ok": False, "found": 0, "note": str(e)[:160]})
            continue
        if cands is None:
            source_status.append({"source": label, "ok": None, "found": 0, "note": getattr(mod.fetch, "off_note", "not configured")})
            continue
        fresh = 0
        for c in cands:
            if c.key in seen:
                seen[c.key]["last_seen"] = now
                if c.key in by_key:
                    by_key[c.key]["last_seen"] = now
                continue
            if not c.images and not any(t in (c.text + " " + c.name).lower() for t in config.STRONG_TERMS):
                continue  # text-only items only matter if they name her
            score, det = matcher.score(c, log)
            scored += 1
            fresh += 1
            seen[c.key] = {"score": score, "first_seen": now, "last_seen": now}
            ph = det.get("phash")
            dup = ph and any(o.get("phash") and imagehash.hex_to_hash(o["phash"]) - imagehash.hex_to_hash(ph) <= 6
                             for o in by_key.values())
            if dup:
                log(f"  duplicate photo skipped: {c.name} | {c.url}")
            if score >= config.SHOW_THRESHOLD and not dup:
                rec = {"key": c.key, "source": c.source, "name": c.name, "url": c.url, "org": c.org,
                       "location": c.location, "sex": c.sex, "age": c.age, "breed": c.breed,
                       "image": det.get("best_image"), "images": c.images[:4], "score": score,
                       "reasons": det.get("reasons", []), "hash_bits": det.get("hash_bits"),
                       "clip": det.get("clip"), "phash": ph, "first_seen": now, "last_seen": now}
                by_key[c.key] = rec
                log(f"  CANDIDATE {score:>5} {c.name} | {c.org} | {c.url}")
                if score >= config.ALERT_THRESHOLD:
                    new_hits.append(rec)
        source_status.append({"source": label, "ok": True, "found": len(cands), "new": fresh,
                              "secs": round(time.time() - t0), "note": getattr(mod.fetch, "note", "")})

    # Candidates not seen in 21 days are probably adopted/removed: mark stale instead of deleting.
    for c in by_key.values():
        c["stale"] = c.get("last_seen", now) < _days_ago(21)
    cands = sorted(by_key.values(), key=lambda c: (-c["score"], c.get("first_seen", "")))[:120]

    mas = mas_check(log)
    prev = (results.get("mas_watch") or {}).get("status")
    mas_changed = bool(prev) and mas["ok"] and mas["status"] != prev
    if mas["ok"]:
        mas["since"] = now if (mas_changed or not prev) else (results.get("mas_watch") or {}).get("since", now)
        mas["checked"] = now
        results["mas_watch"] = mas
    run = {"at": now, "secs": round(time.time() - started), "scored": scored, "alerts": len(new_hits),
           "sources": source_status, "clip": bool(matcher.clip)}
    results["candidates"] = cands
    results["runs"] = ([run] + results.get("runs", []))[:40]
    st = results.setdefault("stats", {})
    st["total_runs"] = st.get("total_runs", 0) + 1
    st["dogs_checked"] = len(seen)
    st["last_run"] = now
    st.setdefault("started", now)
    results["dog"] = config.DOG
    RESULTS.write_text(json.dumps(results, indent=1))
    state.pop("now", None)
    STATE.write_text(json.dumps(state, separators=(",", ":")))

    for h in new_hits:
        notify(h)
    if mas_changed:
        notify_text("Daptin's MAS page changed", f"Now: {mas['status']}", mas["url"])
    log(f"done: scored {scored} new, {len(new_hits)} alerts, {run['secs']}s")
    return 0


def _days_ago(n):
    from datetime import timedelta
    return (datetime.now(timezone.utc) - timedelta(days=n)).isoformat(timespec="seconds")


if __name__ == "__main__":
    sys.exit(main())
