"""Modality fusion — weighted-sum + dominant-modality."""
from __future__ import annotations

WEIGHTS = {"text": 0.4, "vision": 0.3, "voice": 0.2, "video": 0.1}


def combine(text_emb, voice_emb, vision_emb, video_emb) -> list[float]:
    """Weighted-sum of embeddings (all 384-dim). Missing modality → zero vector."""
    parts = {
        "text":   text_emb,
        "voice":  voice_emb,
        "vision": vision_emb,
        "video":  video_emb,
    }
    fused = [0.0] * 384
    for k, emb in parts.items():
        w = WEIGHTS[k]
        if not emb:
            continue
        for i, x in enumerate(emb[:384]):
            fused[i] += w * x
    return fused


def dominant_modality(text_emb, voice_emb, vision_emb, video_emb) -> str:
    """Return the modality with the largest contribution (by L2 norm × weight)."""
    def _norm(e):
        if not e:
            return 0.0
        return sum(x * x for x in e) ** 0.5
    scores = {
        "text":   _norm(text_emb)   * WEIGHTS["text"],
        "voice":  _norm(voice_emb)  * WEIGHTS["voice"],
        "vision": _norm(vision_emb) * WEIGHTS["vision"],
        "video":  _norm(video_emb)  * WEIGHTS["video"],
    }
    return max(scores, key=scores.get)
