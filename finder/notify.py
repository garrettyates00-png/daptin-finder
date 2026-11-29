"""Push alerts through ntfy.sh. Set NTFY_TOPIC secret; subscribe to that topic in the ntfy phone app."""
import os

from .common import session


def notify(hit):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        print("notify: NTFY_TOPIC not set, skipping")
        return
    site = os.environ.get("SITE_URL", "")
    body = (f"{hit['name']} at {hit.get('org') or hit['source']} scored {hit['score']:.0f}/100.\n"
            + "; ".join(hit.get("reasons", [])[:3]))
    headers = {
        "Title": "Possible Daptin match!",
        "Tags": "dog,sparkles",
        "Priority": "high" if hit["score"] >= 85 else "default",
        "Click": hit["url"],
    }
    if hit.get("image"):
        headers["Attach"] = hit["image"]
    if site:
        headers["Actions"] = f"view, Open Daptin Finder, {site}"
    try:
        session().post(f"https://ntfy.sh/{topic}", data=body.encode(), headers=headers, timeout=20)
    except Exception as e:  # noqa: BLE001
        print(f"notify failed: {e}")
