"""RSS/Atom feeds (e.g. Google Alerts set to 'Deliver to: RSS feed').

Put one feed URL per line in the RSS_FEEDS secret. Each new item's page is opened
and its main photos are scored like any other listing.
"""
import hashlib
import os
import re
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlparse

from ..common import Candidate, get, meta, strip_tags

IMG = re.compile(r'<img\b[^>]*\bsrc=["\']([^"\']+\.(?:jpe?g|png|webp)[^"\']*)', re.I)


def _real_url(u):
    # Google Alerts wraps links: https://www.google.com/url?...&url=<real>
    q = parse_qs(urlparse(u).query)
    return q.get("url", [u])[0]


def _items(xml):
    root = ET.fromstring(xml)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for e in root.findall(".//a:entry", ns):
        link = e.find("a:link", ns)
        yield (strip_tags((e.findtext("a:title", "", ns))),
               _real_url(link.get("href") if link is not None else ""),
               strip_tags(e.findtext("a:content", "", ns)))
    for i in root.findall(".//item"):
        yield strip_tags(i.findtext("title", "")), _real_url(i.findtext("link", "")), strip_tags(i.findtext("description", ""))


def fetch(state, log):
    feeds = [f.strip() for f in os.environ.get("RSS_FEEDS", "").splitlines() if f.strip()]
    if not feeds:
        log("rss: no RSS_FEEDS, skipped")
        return None
    out, failed = [], []
    seen = state.setdefault("seen", {})
    for f in feeds:
        try:
            items = list(_items(get(f).content))
        except Exception as e:  # noqa: BLE001
            failed.append(f[:40])
            log(f"rss feed failed {f[:60]}: {e}")
            continue
        for title, url, snippet in items[:40]:
            if not url:
                continue
            key = "rss:" + hashlib.sha1(url.encode()).hexdigest()[:16]
            if key in seen:
                continue
            imgs, text = [], title + " " + snippet
            try:
                page = get(url).text
                og = meta(page, "og:image")
                imgs = ([og] if og else []) + [m for m in IMG.findall(page)[:6] if m.startswith("http")]
                text += " " + strip_tags(page)[:3000]
            except Exception as e:  # noqa: BLE001
                log(f"rss page failed {url[:70]}: {e}")
            if not imgs:
                # still record text-only hits (e.g. her name in a post)
                imgs = []
            out.append(Candidate(key=key, source="Google Alert", name=title[:70] or url, url=url,
                                 images=imgs[:4], org=urlparse(url).netloc, text=text))
    if failed and len(failed) == len(feeds):
        raise RuntimeError("all RSS feeds failed")
    fetch.note = ("failed: " + ", ".join(failed)) if failed else ""
    log(f"rss: {len(out)} new items")
    return out
