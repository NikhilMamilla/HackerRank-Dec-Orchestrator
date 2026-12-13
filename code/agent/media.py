"""Creative inspection: deterministic asset/frame/audio tooling plus schema-constrained descriptive observations.

Division of labour
  code   : asset identity (sha256), carousel order, frame times and their mapping to the ORIGINAL video timeline, audio measures,
           validation of every model claim against what was actually sent.
  model  : describes what is visible in the supplied frames/images. It never supplies timestamps (it answers by frame index) and never
           makes causal or audio claims. Observed content and interpretation are separate fields.
Observations are content-addressed (asset bytes + model + prompt + schema + sampling + target) and keep a reference to the inference
that produced them; a cache hit is logged as a cache hit, never as a new invocation.
"""
from __future__ import annotations

import hashlib
import math
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from . import jsonschema_lite
from .errors import AgentError, InferenceError
from .llm import LLMClient
from .prompts import PREAMBLE
from .runtime import ContentCache, canonical, sha256_hex

OBS_VERSION = "obs-v1"
MAX_FRAMES = 8
TARGET_GAP_MS = 250                      # inside a targeted window: sample at least this densely (up to MAX_FRAMES)
ABSENCE_GAP_MS = 250                     # absence of a short event may be asserted only if the sampling gap is at most this


class MediaUnavailable(AgentError):
    kind = "media_unavailable"


# ---- deterministic tooling ----------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class AssetRef:
    ad_id: str
    index: int                      # position inside the ad's media list (carousel order preserved)
    rel_path: str
    kind: str                       # image | video
    exists: bool
    sha256: Optional[str]
    nbytes: Optional[int]


_sha_cache: dict = {}


def file_sha256(p: Path) -> str:
    key = (str(p), p.stat().st_mtime_ns, p.stat().st_size)
    if key not in _sha_cache:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        _sha_cache[key] = h.hexdigest()
    return _sha_cache[key]


def resolve_assets(ds, ad_row: dict) -> list:
    """Assets of one ad in the order stored (carousel cards keep their order). A missing file is reported, never skipped."""
    out = []
    for i, rel in enumerate(ds.media_paths(ad_row.get("media_path") or "")):
        p = ds.media_file(rel)
        ok = p.is_file()
        out.append(AssetRef(ad_row["ad_id"], i, rel, "video" if rel.lower().endswith((".mp4", ".mov", ".webm")) else "image", ok,
                            file_sha256(p) if ok else None, p.stat().st_size if ok else None))
    return out


def fmt_ts(ms: int) -> str:
    s = max(int(ms // 1000), 0)
    return f"{s // 60:02d}:{s % 60:02d}"


def fmt_ts_ms(ms: int) -> str:
    return f"{fmt_ts(ms)}.{int(ms % 1000):03d}"


def fmt_window(a_ms: int, b_ms: int) -> str:
    return f"{fmt_ts(a_ms)}–{fmt_ts(b_ms)}"


def _cv2():
    try:
        import cv2
        return cv2
    except ImportError as e:                                   # optional extra: pip install .[media]
        raise MediaUnavailable("opencv-python-headless is not installed (extra 'media')") from e


def video_probe(path: Path) -> dict:
    cv2 = _cv2()
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise MediaUnavailable("video cannot be opened", path=path.name)
        n, fps = cap.get(cv2.CAP_PROP_FRAME_COUNT), cap.get(cv2.CAP_PROP_FPS)
        if not n or not fps or fps <= 0:
            raise MediaUnavailable("video has no readable frame count or fps", path=path.name)
        return {"frames": int(n), "fps": float(fps), "duration_ms": int(round(n / fps * 1000)),
                "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}
    finally:
        cap.release()


def plan_frames(duration_ms: int, boundaries_ms=(), window: Optional[tuple] = None, max_frames: int = MAX_FRAMES) -> tuple:
    """Frame times (ms on the ORIGINAL timeline) and the largest gap between consecutive samples.

    Whole video: start, end, every recorded segment boundary and the midpoints between them, thinned evenly to max_frames while always
    keeping the first and last. Targeted window (a, b): both bounds and evenly spaced points, at least every TARGET_GAP_MS when the
    frame budget allows. An invalid or out-of-range window raises ValueError (never silently clamped to a different window)."""
    last = max(duration_ms - 40, 0)
    if window is not None:
        a, b = int(window[0]), int(window[1])
        if not (0 <= a < b) or a >= duration_ms:
            raise ValueError(f"invalid window {a}-{b} ms for a {duration_ms} ms video")
        b = min(b, last)
        if b <= a:
            return [a], 0
        n = min(max(math.ceil((b - a) / TARGET_GAP_MS) + 1, 2), max_frames)
        times = sorted({a + round(i * (b - a) / (n - 1)) for i in range(n)})
    else:
        pts = sorted({0, last} | {min(max(int(x), 0), last) for x in boundaries_ms})
        mids = [(x + y) // 2 for x, y in zip(pts, pts[1:])]
        times = sorted(set(pts) | set(mids)) if len(pts) * 2 - 1 <= max_frames else pts
        if len(times) > max_frames:
            keep = {0, len(times) - 1} | {round(i * (len(times) - 1) / (max_frames - 1)) for i in range(max_frames)}
            times = [times[i] for i in sorted(keep)][:max_frames]
    gap = max((y - x for x, y in zip(times, times[1:])), default=0)
    return times, gap


@dataclass(frozen=True)
class Frame:
    index: int                      # 1-based label shown to the model
    requested_ms: int
    actual_ms: int                  # timestamp of the frame actually decoded, on the original timeline
    jpeg: bytes
    sha256: str


def extract_frames(path: Path, times_ms: list, max_side: int = 512) -> list:
    cv2 = _cv2()
    info = video_probe(path)
    cap = cv2.VideoCapture(str(path))
    out = []
    try:
        for i, t in enumerate(times_ms, 1):
            idx = min(max(int(round(t * info["fps"] / 1000.0)), 0), info["frames"] - 1)
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, img = cap.read()
            if not ok or img is None:
                raise MediaUnavailable("frame could not be decoded", path=path.name, t_ms=t)
            h, w = img.shape[:2]
            s = max_side / max(h, w)
            if s < 1:
                img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
            ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            b = bytes(buf)
            out.append(Frame(i, int(t), int(round(idx * 1000.0 / info["fps"])), b, sha256_hex(b)))
    finally:
        cap.release()
    return out


def audio_metrics(path: Path) -> dict:
    """Deterministic acoustic facts only (track present, peak, per-second RMS, silent or not). No speech/music/semantic claims."""
    try:
        import av
        import numpy as np
    except ImportError:
        return {"available": False, "reason": "PyAV/numpy not installed (extra 'audio')"}
    try:
        with av.open(str(path)) as c:
            streams = [s for s in c.streams if s.type == "audio"]
            if not streams:
                return {"available": True, "has_audio_track": False}
            s = streams[0]
            chunks = [fr.to_ndarray().astype("float32").reshape(-1) for fr in c.decode(s)]
        if not chunks:
            return {"available": True, "has_audio_track": True, "decodable": False}
        sig = np.concatenate(chunks)
        sig = sig / (np.abs(sig).max() if sig.dtype.kind == "f" and np.abs(sig).max() > 1 else 1.0)
        per = max(int(s.rate * s.channels), 1)
        rms = [round(float(np.sqrt(np.mean(sig[i:i + per] ** 2))), 5) for i in range(0, len(sig), per)]
        peak = float(np.abs(sig).max())
        return {"available": True, "has_audio_track": True, "decodable": True, "peak": round(peak, 6), "rms_per_second": rms,
                "digital_silence": bool(peak < 1e-3), "note": "signal levels only; speech, music and spoken claims are NOT inferable"}
    except Exception as e:                                       # decoder errors must not crash a case
        return {"available": True, "has_audio_track": None, "error": type(e).__name__}


# ---- observation contract -------------------------------------------------------------------------------------------------------
S = {"type": "string"}
NS = {"type": ["string", "null"]}
OBS_SCHEMA = {"type": "object", "properties": {
    "language": NS,
    "cta_text": NS,
    "cta_readable": {"type": "boolean"},
    "branding": {"type": "array", "maxItems": 4, "items": {"type": "string", "maxLength": 80}},
    "layout": {"type": "string", "maxLength": 200},
    "product_presentation": {"type": "string", "maxLength": 200},
    "promotional_claims": {"type": "array", "maxItems": 4, "items": {"type": "string", "maxLength": 120}},
    "legibility": {"type": "string", "enum": ["good", "partial", "poor"]},
    "frames": {"type": "array", "maxItems": MAX_FRAMES, "items": {"type": "object", "properties": {
        "index": {"type": "integer"},
        "description": {"type": "string", "maxLength": 220},
        "on_screen_text": {"type": "array", "maxItems": 5, "items": {"type": "object", "properties": {
            "text": NS, "readable": {"type": "boolean"}}, "required": ["text", "readable"], "additionalProperties": False}},
        "product_visible": {"type": "boolean"}},
        "required": ["index", "description", "on_screen_text", "product_visible"], "additionalProperties": False}},
    "targeted_answer": {"type": ["object", "null"], "properties": {
        "answerable": {"type": "boolean"}, "answer": {"type": "string", "maxLength": 300},
        "evidence_frame_indices": {"type": "array", "maxItems": MAX_FRAMES, "items": {"type": "integer"}}},
        "required": ["answerable", "answer", "evidence_frame_indices"], "additionalProperties": False},
    "interpretations": {"type": "array", "maxItems": 3, "items": {"type": "object", "properties": {
        "claim": {"type": "string", "maxLength": 200}, "frame_indices": {"type": "array", "maxItems": MAX_FRAMES, "items": {"type": "integer"}}},
        "required": ["claim", "frame_indices"], "additionalProperties": False}},
    "uncertainties": {"type": "array", "maxItems": 5, "items": {"type": "string", "maxLength": 160}}},
    "required": ["language", "cta_text", "cta_readable", "branding", "layout", "product_presentation", "promotional_claims", "legibility",
                 "frames", "targeted_answer", "interpretations", "uncertainties"], "additionalProperties": False}
OBS_SCHEMA_ID = sha256_hex(canonical(OBS_SCHEMA))[:12]

OBSERVE_SYSTEM = PREAMBLE + """
Task: describe the supplied advertising frames or images. You are given ordered, numbered items; report by their number.
Rules:
- Report only what is visible in the supplied items. Copy on-screen text verbatim; if text is unreadable set readable=false and text=null. Never guess words.
- `frames` has one entry per supplied item, in order, using the given number as `index`. Describe objects, people, setting, layout, product presentation and any on-screen text or call-to-action button.
- Describe each item independently. Do not claim something is ABSENT from the whole ad: you only see the sampled items.
- `interpretations` are separate from observations: at most 3 short, hedged readings that cite frame numbers. Never claim an effect on performance, clicks or sales, and never make claims about sound, speech or music (you receive no audio).
- If a QUESTION is given, fill `targeted_answer` from the items only: answerable=false if the items cannot settle it. Otherwise targeted_answer is null.
- `language` is the language of the visible copy (null if there is none). `legibility` summarises how readable the text is.
- List genuine doubts (blur, cropped text, ambiguous object) in `uncertainties`."""

_CAUSAL = re.compile(r"\b(caus\w+|driv\w+|led to|leads to|boost\w*|increas\w+|improv\w+|lift\w*|convert\w*|outperform\w*|because)\b", re.I)
_AUDIO = re.compile(r"\b(hear|heard|sound\w*|audio|music|voice\w*|speak\w*|spoken|narrat\w+|song|soundtrack)\b", re.I)


def validate_observation(obs: dict, n_items: int) -> tuple:
    """Mechanical consistency checks. Returns (clean_obs, issues). Never invents content: only removes or downgrades unsupported parts."""
    issues, o = [], dict(obs)
    errs = jsonschema_lite.validate(o, OBS_SCHEMA)
    if errs:
        return None, [f"schema: {e}" for e in errs[:3]]
    seen = [f["index"] for f in o["frames"]]
    if sorted(seen) != list(range(1, n_items + 1)):
        issues.append(f"frame entries {seen} do not match the {n_items} supplied items")
        fixed = {f["index"]: f for f in o["frames"] if 1 <= f["index"] <= n_items}
        o["frames"] = [fixed[i] for i in sorted(fixed)]
    for f in o["frames"]:
        for t in f["on_screen_text"]:
            if not t["readable"] and t["text"] is not None:
                issues.append(f"frame {f['index']}: text marked unreadable but transcribed; dropped")
                t["text"] = None
    if any(not t["readable"] for f in o["frames"] for t in f["on_screen_text"]) and o["legibility"] == "good":
        issues.append("legibility 'good' contradicts unreadable on-screen text; downgraded to 'partial'")
        o["legibility"] = "partial"
    if o["cta_text"] and not o["cta_readable"]:
        issues.append("cta text given but cta_readable=false; text dropped")
        o["cta_text"] = None
    keep = []
    for it in o["interpretations"]:
        bad = _CAUSAL.search(it["claim"]) or _AUDIO.search(it["claim"]) or any(not (1 <= i <= n_items) for i in it["frame_indices"]) or not it["frame_indices"]
        if bad:
            issues.append(f"interpretation dropped (causal/audio claim or invalid frame reference): {it['claim'][:60]}")
        else:
            keep.append(it)
    o["interpretations"] = keep
    ta = o["targeted_answer"]
    if ta is not None:
        if any(not (1 <= i <= n_items) for i in ta["evidence_frame_indices"]):
            issues.append("targeted_answer cites a frame that was not supplied; marked unanswerable")
            o["targeted_answer"] = {"answerable": False, "answer": "evidence reference invalid", "evidence_frame_indices": []}
        elif ta["answerable"] and not ta["evidence_frame_indices"]:
            issues.append("targeted_answer without evidence frames; marked unanswerable")
            o["targeted_answer"] = {"answerable": False, "answer": ta["answer"], "evidence_frame_indices": []}
        elif _AUDIO.search(ta["answer"]) or _CAUSAL.search(ta["answer"]):
            issues.append("targeted_answer contains an audio or causal claim; marked unanswerable")
            o["targeted_answer"] = {"answerable": False, "answer": "withdrawn: unsupported claim", "evidence_frame_indices": []}
    return o, issues


# ---- inspector -------------------------------------------------------------------------------------------------------------------
class MediaInspector:
    """Produces cached descriptive observations for assets. All model traffic goes through LLMClient (audited)."""

    def __init__(self, ds, llm: Optional[LLMClient], model: str, cache: ContentCache, ledger=None, run_id: str = ""):
        self.ds, self.llm, self.model, self.cache, self.ledger, self.run_id = ds, llm, model, cache, ledger, run_id
        self.stats = {"model_inspections": 0, "cache_hits": 0, "unavailable": 0}

    def key(self, asset: AssetRef, mode: str, params: dict, ad_copy: str = "") -> str:
        """Every prompt input is in the key: the caption shown to the model is one, so ads sharing an asset but not a caption never share an observation."""
        return sha256_hex(canonical({"asset": asset.sha256, "model": self.model, "prompt": OBS_VERSION, "system": sha256_hex(OBSERVE_SYSTEM)[:16],
                                     "schema": OBS_SCHEMA_ID, "mode": mode, "params": params, "caption": sha256_hex(ad_copy[:300])[:16]}))

    def observe(self, asset: AssetRef, *, boundaries_ms=(), window: Optional[tuple] = None, question: Optional[str] = None,
                case_id: Optional[str] = None, tracer=None, ad_copy: str = "") -> dict:
        """Returns {"status": ok|asset_missing|unavailable|model_failed, ...}. Never raises for a missing or unreadable asset."""
        if not asset.exists:
            self.stats["unavailable"] += 1
            return {"status": "asset_missing", "ad_id": asset.ad_id, "rel_path": asset.rel_path, "asset_sha256": None}
        path = self.ds.media_file(asset.rel_path)
        try:
            if asset.kind == "video":
                info = video_probe(path)
                times, gap = plan_frames(info["duration_ms"], boundaries_ms, window)
                mode, params = "video", {"times_ms": times, "window": list(window) if window else None, "question": question}
            else:
                info, times, gap = {}, [], 0
                mode, params = "image", {"question": question}
        except (MediaUnavailable, ValueError) as e:
            self.stats["unavailable"] += 1
            return {"status": "unavailable", "ad_id": asset.ad_id, "rel_path": asset.rel_path, "asset_sha256": asset.sha256, "reason": str(e)[:160]}
        key = self.key(asset, mode, params, ad_copy or "")
        hit = self.cache.get(key)
        if hit is not None:
            self.stats["cache_hits"] += 1
            if self.ledger:
                self.ledger.record({"kind": "cache_hit", "case_id": case_id, "stage": "media_observation", "role": "vision", "model": self.model, "cache_key": key})
            if tracer:
                tracer.event("media", ad_id=asset.ad_id, asset=asset.rel_path, cache_hit=True, key=key, origin=hit["value"].get("origin"))
            return {**hit["value"], "ad_id": asset.ad_id, "rel_path": asset.rel_path, "asset_index": asset.index, "cache_hit": True}
        if self.llm is None:
            return {"status": "model_unavailable", "ad_id": asset.ad_id, "rel_path": asset.rel_path, "asset_sha256": asset.sha256, "reason": "no inference client (offline)"}
        try:
            frames = extract_frames(path, times) if asset.kind == "video" else []
            if asset.kind == "image":
                data = path.read_bytes()
                images = [(f"item 1 (image {asset.index + 1})", data, "image/png" if asset.rel_path.lower().endswith(".png") else "image/jpeg")]
                labels = [{"index": 1, "requested_ms": None, "actual_ms": None, "label": f"image {asset.index + 1}", "sha256": asset.sha256}]
            else:
                images = [(f"item {f.index} at {fmt_ts_ms(f.actual_ms)} of {fmt_ts_ms(info['duration_ms'])}", f.jpeg, "image/jpeg") for f in frames]
                labels = [{"index": f.index, "requested_ms": f.requested_ms, "actual_ms": f.actual_ms, "label": fmt_ts_ms(f.actual_ms), "sha256": f.sha256} for f in frames]
        except MediaUnavailable as e:
            self.stats["unavailable"] += 1
            return {"status": "unavailable", "ad_id": asset.ad_id, "rel_path": asset.rel_path, "asset_sha256": asset.sha256, "reason": str(e)[:160]}
        user = ("<data>ASSET: " + asset.kind + (f", {len(images)} frames sampled from a {info['duration_ms'] / 1000:.1f}s video; timestamps are on the original video timeline"
                                                if asset.kind == "video" else f", card {asset.index + 1} of the ad's media list") +
                (("\nAD CAPTION (record text, may differ from what is visible): " + ad_copy[:300]) if ad_copy else "") +
                (("\nQUESTION: " + question) if question else "\nNo question: set targeted_answer to null.") + "</data>")
        try:
            res = self.llm.call(role="vision", model=self.model, system=OBSERVE_SYSTEM, user=user, schema_name="observation", schema=OBS_SCHEMA,
                                prompt_version=OBS_VERSION, max_tokens=1100, case_id=case_id, stage="media_observation", tracer=tracer, images=images)
        except InferenceError as e:
            return {"status": "model_failed", "ad_id": asset.ad_id, "rel_path": asset.rel_path, "asset_sha256": asset.sha256, "error": e.to_dict(), "retryable": e.retryable}
        obs, issues = validate_observation(res.parsed, len(images))
        if obs is None:
            return {"status": "model_failed", "ad_id": asset.ad_id, "rel_path": asset.rel_path, "asset_sha256": asset.sha256, "error": {"kind": "observation_invalid", "issues": issues}, "retryable": False}
        coverage = {"frames": len(images), "max_gap_ms": gap, "absence_claims_allowed": bool(asset.kind == "image" or gap <= ABSENCE_GAP_MS),
                    "window_ms": list(window) if window else None}
        value = {"status": "ok", "ad_id": asset.ad_id, "rel_path": asset.rel_path, "asset_index": asset.index, "kind": asset.kind, "asset_sha256": asset.sha256,
                 "duration_ms": info.get("duration_ms"), "items": labels, "coverage": coverage, "observation": obs, "issues": issues, "question": question,
                 "origin": {"llm_cache_key": res.cache_key, "model": self.model, "run_id": self.run_id, "prompt_version": OBS_VERSION, "schema": OBS_SCHEMA_ID,
                            "created": time.strftime("%Y-%m-%dT%H:%M:%S"), "repaired": res.repaired}}
        self.cache.put(key, value, {"stage": "media_observation", "model": self.model})
        self.stats["model_inspections"] += 1
        if tracer:
            tracer.event("media", ad_id=asset.ad_id, asset=asset.rel_path, cache_hit=res.cache_hit, key=key, issues=issues, coverage=coverage)
        return {**value, "cache_hit": False}
