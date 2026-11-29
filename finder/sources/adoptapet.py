"""Adopt-a-Pet: walk each nearby shelter's available-pets pages, open only pets we haven't seen."""
import re
import time

from .. import config
from ..common import Candidate, get, meta, strip_tags

BASE = "https://www.adoptapet.com"
PET_RE = re.compile(r'(?:https://www\.adoptapet\.com)?/pet/(\d+)-([a-z0-9-]+)', re.I)
IMG_RE = re.compile(r'https://(?:pet-uploads|media)\.adoptapet\.com/[^"\'\s)]+?\.(?:jpe?g|png|webp)(?:\?[^"\'\s)]*)?', re.I)


def _pet_ids(shelter_id):
    ids = {}
    for page in range(1, config.ADOPTAPET_MAX_PAGES + 1):
        url = f"{BASE}/shelter/{shelter_id}/available-pets" + (f"?page={page}" if page > 1 else "")
        html = get(url).text
        if page == 1 and not PET_RE.search(html):
            t = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
            _pet_ids.debug = f"len={len(html)} title={(t.group(1).strip()[:80] if t else '?')}"
        found = {m.group(1): f"{BASE}/pet/{m.group(1)}-{m.group(2)}" for m in PET_RE.finditer(html)}
        new = {k: v for k, v in found.items() if k not in ids}
        if not new:
            break
        ids.update(new)
        time.sleep(0.6)
    return ids


def _pet(pet_id, url, org):
    page = get(url).text
    text = strip_tags(page)
    title = meta(page, "og:title") or ""
    desc = meta(page, "og:description") or ""
    imgs = []
    og = meta(page, "og:image")
    if og:
        imgs.append(og)
    for m in IMG_RE.finditer(page):
        u = m.group(0)
        if "Shelter-Page" in u or "logo" in u.lower():
            continue
        if u not in imgs:
            imgs.append(u)
    low = text.lower()
    sex = "Female" if re.search(r"\bfemale\b", low) else ("Male" if re.search(r"\bmale\b", low) else "")
    name = re.sub(r"\s*[|:-].*$", "", title).strip() or f"Pet {pet_id}"
    name = re.sub(r"^(?:Adopt|Meet)\s+", "", name, flags=re.I)
    return Candidate(
        key=f"adoptapet:{pet_id}", source="Adopt-a-Pet", name=name, url=url,
        images=imgs[:5], org=org, sex=sex, text=(title + " " + desc + " " + text[:4000]),
    )


def fetch(state, log):
    if not config.ADOPTAPET_ENABLED:
        log("adoptapet: disabled (site blocks automated requests)")
        return None
    seen = state.setdefault("seen", {})
    out, opened, failed, seen_any = [], 0, 0, False
    for sid, org in config.ADOPTAPET_SHELTERS.items():
        try:
            ids = _pet_ids(sid)
        except Exception as e:  # noqa: BLE001
            failed += 1
            log(f"adoptapet shelter {sid} ({org}) failed: {e}")
            continue
        seen_any = seen_any or bool(ids)
        for pid, url in ids.items():
            key = f"adoptapet:{pid}"
            if key in seen:
                seen[key]["last_seen"] = state["now"]
                continue
            if opened >= config.ADOPTAPET_MAX_NEW_PETS:
                break
            try:
                c = _pet(pid, url, org)
                opened += 1
                time.sleep(0.4)
            except Exception as e:  # noqa: BLE001
                log(f"adoptapet pet {pid} failed: {e}")
                continue
            if c.sex == "Male" or re.search(r"\b(cat|kitten)\b", c.text[:300].lower()):
                seen[key] = {"score": 0, "first_seen": state["now"], "last_seen": state["now"], "skipped": "filter"}
                continue
            out.append(c)
    if not seen_any and failed < len(config.ADOPTAPET_SHELTERS):
        raise RuntimeError("shelter pages loaded but no pet links found (" + getattr(_pet_ids, "debug", "") + ")")
    if failed == len(config.ADOPTAPET_SHELTERS):
        raise RuntimeError(f"all {failed} shelter pages failed (blocked?)")
    fetch.note = f"{failed} of {len(config.ADOPTAPET_SHELTERS)} shelters failed" if failed else ""
    log(f"adoptapet: opened {opened} new pet pages, {len(out)} to score")
    return out
