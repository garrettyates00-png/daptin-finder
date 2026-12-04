"""Generic rescue-website scan: grab every photo on adoption pages, group by the link it sits in."""
import hashlib
import re
from urllib.parse import urljoin, urlparse

from .. import config
from ..common import Candidate, get, strip_tags

IMG_TAG = re.compile(r'<img\b[^>]*>', re.I)
ATTR = lambda name: re.compile(r'\b%s=["\']([^"\']+)' % name, re.I)  # noqa: E731
SRC, DATASRC, ALT = ATTR("src"), ATTR("data-src"), ATTR("alt")
SRCSET = re.compile(r'\b(?:data-)?srcset=["\']([^"\']+)', re.I)
HREF = re.compile(r'<a\b[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', re.I | re.S)
SKIP = re.compile(r'logo|icon|sprite|banner|favicon|donate|sponsor|badge|footer|/plugins/|/assets/images/|flag|screen-shot|\.svg|\.gif|facebook|instagram|paypal|cdn11\.editmysite', re.I)
FILENAME = re.compile(r'^[\w%+.,()-]+\.(?:jpe?g|png|webp)$', re.I)
FOLLOW = re.compile(r'adopt|available|dogs|pups|puppies|our-animals|pets', re.I)


def _best_src(tag, base):
    ss = SRCSET.search(tag)
    if ss:
        parts = [p.strip().split(" ")[0] for p in ss.group(1).split(",") if p.strip()]
        if parts:
            return urljoin(base, parts[-1])
    m = DATASRC.search(tag) or SRC.search(tag)
    return urljoin(base, m.group(1)) if m else None


def _scan_page(url, org):
    html = get(url).text
    _scan_page.last_text = strip_tags(html)
    cands = {}
    # images inside links -> one candidate per link
    for href, inner in HREF.findall(html):
        for tag in IMG_TAG.findall(inner):
            src = _best_src(tag, url)
            if not src or SKIP.search(src) or src.startswith("data:"):
                continue
            link = urljoin(url, href)
            alt = (ALT.search(tag).group(1) if ALT.search(tag) else "")
            c = cands.setdefault(link, {"imgs": [], "text": strip_tags(inner) + " " + alt})
            if src not in c["imgs"]:
                c["imgs"].append(src)
    # loose images (galleries without links)
    for tag in IMG_TAG.findall(html):
        src = _best_src(tag, url)
        if not src or SKIP.search(src) or src.startswith("data:"):
            continue
        if any(src in c["imgs"] for c in cands.values()):
            continue
        alt = (ALT.search(tag).group(1) if ALT.search(tag) else "")
        cands.setdefault(src, {"imgs": [src], "text": alt, "loose": True})
    follow = []
    host = urlparse(url).netloc
    for href, _ in HREF.findall(html):
        full = urljoin(url, href)
        if urlparse(full).netloc == host and FOLLOW.search(urlparse(full).path) and full not in follow:
            follow.append(full)
    return cands, follow[:4]


def _name_hits(text, url):
    low = text.lower()
    for t in config.STRONG_TERMS:
        i = low.find(t)
        if i >= 0:
            return [(url, text[max(0, i - 80): i + 160])]
    return []


def fetch(state, log):
    out, failed = [], []
    for site in config.RESCUE_SITES:
        total = 0
        try:
            pages = [site["url"]]
            cands, follow = _scan_page(site["url"], site["name"])
            hits = _name_hits(_scan_page.last_text, site["url"])
            for f in follow:
                if f in pages:
                    continue
                pages.append(f)
                try:
                    more, _ = _scan_page(f, site["name"])
                    hits += _name_hits(_scan_page.last_text, f)
                    for k, v in more.items():
                        cands.setdefault(k, v)
                except Exception as e:  # noqa: BLE001
                    log(f"site {f} failed: {e}")
        except Exception as e:  # noqa: BLE001
            log(f"site {site['name']} failed: {e}")
            failed.append(site["name"])
            continue
        for h_url, snippet in hits:
            key = "sitetext:" + hashlib.sha1(h_url.encode()).hexdigest()[:16]
            out.append(Candidate(key=key, source="Rescue site", name="Her name/ID on " + site["name"], url=h_url,
                                 images=[], org=site["name"], text=snippet))
            log(f"  NAME HIT on {site['name']}: {snippet[:120]}")
        n, used = 0, set()
        for link, c in cands.items():
            c["imgs"] = [u for u in c["imgs"] if u.split("?")[0] not in used]
            if not c["imgs"]:
                continue
            used.update(u.split("?")[0] for u in c["imgs"])
            if total >= config.SITE_MAX_IMAGES:
                break
            key = "site:" + hashlib.sha1((link + "|" + c["imgs"][0]).encode()).hexdigest()[:16]
            name = re.sub(r"\s+", " ", c["text"]).strip()[:60]
            if not name or FILENAME.match(name) or len(name) < 2:
                name = "Photo on " + site["name"]
            out.append(Candidate(key=key, source="Rescue site", name=name,
                                 url=link if not c.get("loose") else site["url"],
                                 images=c["imgs"][:3], org=site["name"], text=c["text"]))
            n += 1
            total += len(c["imgs"][:3])
        log(f"site {site['name']}: {n} photo groups from {len(pages)} pages")
    if failed and len(failed) == len(config.RESCUE_SITES):
        raise RuntimeError("all rescue sites failed")
    fetch.note = ("failed: " + ", ".join(failed)) if failed else ""
    return out
