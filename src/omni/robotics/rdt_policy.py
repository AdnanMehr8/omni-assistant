"""OMNI RDT-1B manipulation policy — feature-flagged by `OMNI_RDT=1`.

If torch/RDT weights are not available, this module exposes a graceful-
disabled `status()` and a `RdtPolicy` stub that raises `RdtNotAvailable`.
"""
from __future__ import annotations

import os


class RdtNotAvailable(RuntimeError):
    """Raised when OMNI_RDT=1 but the RDT deps or checkpoint are missing."""


def status() -> str:
    enabled = os.environ.get("OMNI_RDT", "0").lower() in ("1", "true", "yes")
    if not enabled:
        return "RDT: disabled (set OMNI_RDT=1 to enable)"
    try:
        import torch  # type: ignore
        cuda = torch.cuda.is_available()
    except Exception as e:
        return f"RDT: requested but torch unavailable: {e}"
    if not cuda:
        return "RDT: requested but no CUDA GPU detected"
    ckpt = os.environ.get("RDT_CHECKPOINT_PATH", "")
    if not ckpt or not os.path.exists(ckpt):
        return f"RDT: enabled, GPU present, but RDT_CHECKPOINT_PATH missing or file not found ({ckpt!r})"
    return f"RDT: enabled, GPU present, checkpoint OK ({ckpt})"


class RdtPolicy:
    """RDT-1B manipulation policy (stub).

    Real implementation would load the 1B-param transformer from
    `RoboticsDiffusionTransformer-main/models/rdt/model.py` and the
    T5/SigLIP encoders. For v0.1 this is a typed stub.
    """

    def __init__(self, checkpoint_path: str | None = None, device: str = "cuda") -> None:
        if os.environ.get("OMNI_RDT", "0") not in ("1", "true", "yes"):
            raise RdtNotAvailable("set OMNI_RDT=1 to enable RDT policy")
        if device == "cuda":
            try:
                import torch  # type: ignore
                if not torch.cuda.is_available():
                    raise RdtNotAvailable("CUDA not available")
            except Exception as e:
                raise RdtNotAvailable(f"torch unavailable: {e}") from e
        self.device = device
        self.checkpoint_path = checkpoint_path or os.environ.get("RDT_CHECKPOINT_PATH", "")
        if not self.checkpoint_path or not os.path.exists(self.checkpoint_path):
            raise RdtNotAvailable(f"checkpoint missing: {self.checkpoint_path!r}")

    def encode_instruction(self, text: str):
        """Return a T5 embedding tensor (stub)."""
        raise RdtNotAvailable("RDT T5 encoder not loaded in v0.1 stub")

    def step(self, proprio, images, text_embeds):
        """Return a [64, action_dim] action chunk (stub)."""
        raise RdtNotAvailable("RDT step() not loaded in v0.1 stub")
