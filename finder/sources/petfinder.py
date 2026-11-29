"""Petfinder v2 API. Only runs if PETFINDER_KEY and PETFINDER_SECRET are set."""
import os

from .. import config
from ..common import Candidate, session

API = "https://api.petfinder.com/v2"


def fetch(state, log):
    k, s = os.environ.get("PETFINDER_KEY", "").strip(), os.environ.get("PETFINDER_SECRET", "").strip()
    if not (k and s):
        log("petfinder: no keys, skipped")
        return None
    tok = session().post(f"{API}/oauth2/token", data={
        "grant_type": "client_credentials", "client_id": k, "client_secret": s}, timeout=config.HTTP_TIMEOUT)
    tok.raise_for_status()
    h = {"Authorization": f"Bearer {tok.json()['access_token']}"}
    out = []
    for page in range(1, 11):
        r = session().get(f"{API}/animals", headers=h, timeout=config.HTTP_TIMEOUT, params={
            "type": "dog", "gender": "female", "age": "baby,young", "location": config.HOME_ZIP,
            "distance": min(config.RADIUS_MILES, 500), "sort": "recent", "limit": 100, "page": page})
        r.raise_for_status()
        j = r.json()
        for a in j.get("animals", []):
            if not a.get("photos"):
                continue
            addr = (a.get("contact") or {}).get("address") or {}
            b = a.get("breeds") or {}
            out.append(Candidate(
                key=f"petfinder:{a['id']}", source="Petfinder", name=a.get("name", ""), url=a.get("url", ""),
                images=[p.get("full") or p.get("large") for p in a["photos"]][:5],
                org=a.get("organization_id", ""), location=f"{addr.get('city', '')}, {addr.get('state', '')}",
                sex=a.get("gender", ""), age=a.get("age", ""),
                breed=" / ".join(x for x in [b.get("primary"), b.get("secondary")] if x),
                text=" ".join(str(x) for x in [a.get("name"), b.get("primary"), b.get("secondary"),
                                               a.get("description"), (a.get("colors") or {}).get("primary")]),
            ))
        pag = j.get("pagination") or {}
        if page >= pag.get("total_pages", 1):
            break
    log(f"petfinder: {len(out)} dogs")
    return out
