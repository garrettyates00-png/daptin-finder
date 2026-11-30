"""Watch Daptin's own MAS Shelterluv page and report its status text."""
import re

from .common import get, strip_tags

URL = "https://new.shelterluv.com/embed/animal/214976512"


def check(log):
    try:
        r = get(URL)
        text = strip_tags(r.text)
    except Exception as e:  # noqa: BLE001
        log(f"mas watch failed: {e}")
        return {"ok": False, "status": f"check failed: {str(e)[:80]}", "url": URL}
    m = re.search(r"(Daptin[^.]{0,80}?(?:available|adopted|transferred|pending|hold)[^.]{0,80})", text, re.I)
    status = m.group(1).strip() if m else ("page no longer mentions Daptin" if "daptin" not in text.lower() else "listed, status unclear")
    log(f"mas watch: {status}")
    return {"ok": True, "status": status, "url": URL}
