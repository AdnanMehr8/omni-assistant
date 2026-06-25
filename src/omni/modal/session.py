"""MultimodalSession — orchestrate per-modality encoders + fusion + routing."""
from __future__ import annotations

from dataclasses import dataclass

from omni.modal.fusion import combine, dominant_modality
from omni.modal.processors import (
    MultimodalInput,
    TextProcessor,
    VideoProcessor,
    VisionProcessor,
    VoiceProcessor,
)


@dataclass
class RoutingResult:
    fused: list[float]
    dominant_modality: str
    text_summary: str  # for downstream router input


class MultimodalSession:
    def __init__(self) -> None:
        self.text_p = TextProcessor()
        self.voice_p = VoiceProcessor()
        self.vision_p = VisionProcessor()
        self.video_p = VideoProcessor()

    def process(self, inputs: MultimodalInput) -> RoutingResult:
        t = self.text_p.encode(inputs.text)
        v = self.voice_p.encode(inputs.audio)
        im = self.vision_p.encode(inputs.image)
        vid = self.video_p.encode(inputs.video)
        fused = combine(t, v, im, vid)
        dom = dominant_modality(t, v, im, vid)
        return RoutingResult(
            fused=fused,
            dominant_modality=dom,
            text_summary=inputs.text or f"[{dom}-only input]",
        )
