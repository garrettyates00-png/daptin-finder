import re
import time
import html
from dataclasses import dataclass, field

import requests

from . import config

_session = None


def session():
    global _session
    if _session is None:
        s = requests.Session()
        s.headers.update({"User-Agent": config.USER_AGENT,
                          "Accept-Language": "en-US,en;q=0.9"})
        _session = s
    return _session


def get(url, **kw):
    """GET with 2 retries. Raises on final failure."""
    kw.setdefault("timeout", config.HTTP_TIMEOUT)
    last = None
    for attempt in range(3):
        try:
            r = session().get(url, **kw)
            if r.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(f"{r.status_code} for {url}")
            r.raise_for_status()  # 403/404 re-raised below without retry
            return r
        except requests.HTTPError as e:
            if e.response is not None and 400 <= e.response.status_code < 500 and e.response.status_code != 429:
                raise
            last = e
            time.sleep(1.5 * (attempt + 1))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise last


@dataclass
class Candidate:
    key: str                 # stable unique id, e.g. "adoptapet:12345"
    source: str
    name: str
    url: str
    images: list
    org: str = ""
    location: str = ""
    sex: str = ""
    age: str = ""
    breed: str = ""
    text: str = ""
    extra: dict = field(default_factory=dict)


def strip_tags(s):
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s or "")
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def meta(page, prop):
    m = re.search(r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]+content=["\']([^"\']*)' % re.escape(prop), page, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:property|name)=["\']%s["\']' % re.escape(prop), page, re.I)
    return html.unescape(m.group(1)).strip() if m else ""
