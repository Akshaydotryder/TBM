"""Compute-device selection (GPU first, CPU fallback)."""

from __future__ import annotations

from functools import lru_cache

from tbm.core.config import DeviceSettings
from tbm.core.logging import get_logger

log = get_logger(__name__)


@lru_cache(maxsize=4)
def resolve_device(prefer: str = "cuda") -> str:
    """Return 'cuda' if requested and available, else 'cpu'. Torch is optional."""
    if prefer != "cuda":
        return "cpu"
    try:
        import torch
    except ImportError:
        log.warning("torch not installed; using cpu")
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    log.warning("CUDA requested but not available; falling back to cpu")
    return "cpu"


def device_info(cfg: DeviceSettings) -> dict:
    info: dict = {"preferred": cfg.prefer, "selected": resolve_device(cfg.prefer)}
    try:
        import torch

        info["torch"] = torch.__version__
        info["cuda_available"] = torch.cuda.is_available()
        if torch.cuda.is_available():
            info["gpu"] = torch.cuda.get_device_name(0)
            info["cuda"] = torch.version.cuda
    except ImportError:
        info["torch"] = None
    return info
