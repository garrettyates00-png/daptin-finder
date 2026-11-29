"""RescueGroups.org v5 public API (needs free key in RESCUEGROUPS_KEY)."""
import os

from .. import config
from ..common import Candidate, session

URL = "https://api.rescuegroups.org/v5/public/animals/search/available/dogs/haspic"


def fetch(state, log):
    key = os.environ.get("RESCUEGROUPS_KEY", "").strip()
    if not key:
        log("rescuegroups: no RESCUEGROUPS_KEY, skipped")
        return None
    body = {"data": {
        "filterRadius": {"miles": config.RADIUS_MILES, "postalcode": config.HOME_ZIP},
        "filters": [
            {"fieldName": "animals.sex", "operation": "equals", "criteria": "Female"},
            {"fieldName": "animals.ageGroup", "operation": "equal", "criteria": ["Baby", "Young"]},
        ],
    }}
    params = {
        "limit": 250, "sort": "-animals.updatedDate",
        "include": "pictures,orgs,locations",
        "fields[animals]": "name,sex,ageGroup,breedString,descriptionText,url,colorDetails,updatedDate",
    }
    headers = {"Authorization": key, "Content-Type": "application/vnd.api+json"}
    out = []
    for page in range(1, 9):
        params["page"] = page
        r = session().post(URL, json=body, params=params, headers=headers, timeout=config.HTTP_TIMEOUT)
        r.raise_for_status()
        j = r.json()
        inc = {(i["type"], i["id"]): i.get("attributes", {}) for i in j.get("included", [])}
        for a in j.get("data", []):
            at = a.get("attributes", {})
            rel = a.get("relationships", {})
            pics = []
            for p in rel.get("pictures", {}).get("data", []):
                pa = inc.get(("pictures", p["id"]), {})
                u = (pa.get("large") or {}).get("url") or (pa.get("original") or {}).get("url")
                if u:
                    pics.append(u)
            org, loc = "", ""
            for o in rel.get("orgs", {}).get("data", []):
                oa = inc.get(("orgs", o["id"]), {})
                org = oa.get("name", "")
                loc = ", ".join(x for x in [oa.get("city"), oa.get("state")] if x)
            out.append(Candidate(
                key=f"rescuegroups:{a['id']}", source="RescueGroups", name=at.get("name", ""),
                url=at.get("url") or f"https://rescuegroups.org/animals/detail?AnimalID={a['id']}",
                images=pics[:5], org=org, location=loc, sex=at.get("sex", ""), age=at.get("ageGroup", ""),
                breed=at.get("breedString", ""),
                text=" ".join(str(at.get(k, "")) for k in ("name", "breedString", "colorDetails", "descriptionText")),
            ))
        pages = (j.get("meta") or {}).get("pages") or 1
        if page >= pages:
            break
    log(f"rescuegroups: {len(out)} dogs")
    return out
