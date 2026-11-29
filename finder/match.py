"""Scores a candidate against Daptin's reference photos.

Three signals:
  1. Perceptual hash: catches reposts of the MAS photos (crops, recompression, resizing).
  2. CLIP embedding similarity: catches new photos of a similar-looking dog (merle/leopard coat, ears).
  3. Text: her name/ID (instant top score), coat words, MAS mentions.
"""
import io
import re
from pathlib import Path

import imagehash
import numpy as np
from PIL import Image, ImageOps

from . import config
from .common import get

REF_DIR = Path(__file__).resolve().parent.parent / "reference"
MAX_BYTES = 12_000_000


def load_image(url):
    r = get(url, stream=True)
    data = r.raw.read(MAX_BYTES + 1, decode_content=True)
    if len(data) > MAX_BYTES:
        raise ValueError("image too large")
    im = Image.open(io.BytesIO(data))
    im = ImageOps.exif_transpose(im).convert("RGB")
    if min(im.size) < 120:
        raise ValueError("image too small")
    return im


def _views(im):
    """Original, center crop, mirror. Rescues crop and flip photos."""
    w, h = im.size
    s = min(w, h)
    sq = im.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2))
    return [im, sq, ImageOps.mirror(im), ImageOps.mirror(sq)]


class Matcher:
    def __init__(self, log=print):
        self.log = log
        self.refs = [Image.open(p).convert("RGB") for p in sorted(REF_DIR.glob("*.jpg"))]
        if not self.refs:
            raise RuntimeError("no reference photos in reference/")
        self.ref_hashes = []
        for im in self.refs:
            for v in _views(im):
                self.ref_hashes.append((imagehash.phash(v), imagehash.dhash(v)))
        self.clip = None
        try:
            import open_clip
            import torch
            model, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
            model.eval()
            self.torch, self.model, self.pre = torch, model, pre
            self.ref_emb = self._embed([v for im in self.refs for v in (im, ImageOps.mirror(im))])
            self.clip = True
            log(f"matcher: CLIP loaded, {len(self.refs)} reference photos")
        except Exception as e:  # noqa: BLE001
            log(f"matcher: CLIP unavailable ({e}); using hashes + color only")
            self.ref_hist = np.stack([self._hist(im) for im in self.refs])

    def _embed(self, ims):
        with self.torch.no_grad():
            x = self.torch.stack([self.pre(i) for i in ims])
            e = self.model.encode_image(x)
            e = e / e.norm(dim=-1, keepdim=True)
        return e.cpu().numpy()

    @staticmethod
    def _hist(im):
        h = np.asarray(im.resize((128, 128)).convert("HSV")).reshape(-1, 3)
        hist, _ = np.histogramdd(h, bins=(8, 4, 4), range=((0, 256),) * 3)
        hist = hist.ravel()
        return hist / (np.linalg.norm(hist) + 1e-9)

    def image_score(self, im):
        """Returns (score 0-100, details)."""
        best_hash = 64
        for v in _views(im):
            p, d = imagehash.phash(v), imagehash.dhash(v)
            for rp, rd in self.ref_hashes:
                best_hash = min(best_hash, min(p - rp, d - rd))
        # <=8 bits: same photo. 9-14: likely same photo, heavier edits.
        hash_score = 100 if best_hash <= 8 else (80 if best_hash <= 11 else 0)
        if self.clip:
            sim = float((self._embed([im]) @ self.ref_emb.T).max())
            # Calibrated on first live run: unrelated dogs land 0.75-0.86; same dog should be 0.92+
            vis = max(0.0, min(1.0, (sim - 0.80) / (0.95 - 0.80))) * 90
            det = {"hash_bits": int(best_hash), "clip": round(sim, 3)}
        else:
            sim = float((self.ref_hist @ self._hist(im)).max())
            vis = max(0.0, min(1.0, (sim - 0.80) / 0.18)) * 60
            det = {"hash_bits": int(best_hash), "color": round(sim, 3)}
        return max(hash_score, vis), det

    def score(self, cand, log):
        text = (cand.text + " " + cand.name + " " + cand.breed).lower()
        reasons, bonus, strong = [], 0, False
        for t in config.STRONG_TERMS:
            if re.search(r"\b" + re.escape(t) + r"\b", text):
                strong = True
                reasons.append(f'text mentions "{t}"')
        coat = [t for t in config.COAT_TERMS if t in text]
        if coat:
            bonus += 8
            reasons.append("coat words: " + ", ".join(coat[:3]))
        if any(t in text for t in config.FROM_MAS_TERMS):
            bonus += 6
            reasons.append("mentions Memphis Animal Services")
        if cand.sex.lower().startswith("f") or re.search(r"\bfemale\b|\bshe\b|\bher\b", text):
            bonus += 2
        best, best_det, best_img, best_hash = 0.0, {}, None, None
        for url in cand.images[:5]:
            try:
                im = load_image(url)
                s, det = self.image_score(im)
            except Exception as e:  # noqa: BLE001
                log(f"  image fail {url[:90]}: {e}")
                continue
            if s > best or best_img is None:
                best, best_det, best_img, best_hash = s, det, url, str(imagehash.phash(im))
        if best_det.get("hash_bits", 64) <= 11:
            reasons.insert(0, "photo matches one of hers (reposted MAS photo)")
        elif best >= 55:
            reasons.insert(0, "looks very similar to her")
        score = 100 if strong else min(99, best + bonus)
        return round(score, 1), {"reasons": reasons, "phash": best_hash, "best_image": best_img or (cand.images[0] if cand.images else None), **best_det}
