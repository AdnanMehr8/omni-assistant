"""Per-modality encoders (text, voice, vision, video).

All four are deterministic stubs in v0.1. The text processor is real (it
calls the router for an embedding); voice/vision/video are zero-vectors with
a TODO — replacing them needs an actual STT/VisionEncoder/Vid model.
"""
from __future__ import annotations

from dataclasses import dataclass

from omni.providers.base import _deterministic_embed


@dataclass
class MultimodalInput:
    text: str = ""
    audio: bytes | None = None
    image: bytes | None = None
    video: bytes | None = None


class TextProcessor:
    def encode(self, text: str) -> list[float]:
        return _deterministic_embed(text or "", dim=384)


class VoiceProcessor:
    def encode(self, audio: bytes | None) -> list[float]:
        # TODO: replace with real STT + embedding. For now, zero-vector.
        if not audio:
            return [0.0] * 384
        return _deterministic_embed(f"voice:{len(audio)}")


class VisionProcessor:
    def encode(self, image: bytes | None) -> list[float]:
        if not image:
            return [0.0] * 384
        return _deterministic_embed(f"image:{len(image)}")


class VideoProcessor:
    def encode(self, video: bytes | None) -> list[float]:
        if not video:
            return [0.0] * 384
        return _deterministic_embed(f"video:{len(video)}")
