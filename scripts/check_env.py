"""Print environment diagnostics: Python, GPU/CUDA, key packages, config validity.

Exit code 0 = healthy, 1 = a required component is missing/invalid."""

from __future__ import annotations

import importlib
import platform
import sys
import warnings

warnings.filterwarnings("ignore")


def _ver(mod: str) -> str | None:
    try:
        m = importlib.import_module(mod)
        return getattr(m, "__version__", "installed")
    except Exception:
        return None


def main() -> int:
    ok = True
    print(f"Python      : {sys.version.split()[0]} ({platform.system()} {platform.release()})")
    if sys.version_info[:2] != (3, 11):
        print("  !! Python 3.11 is required")
        ok = False

    for mod, required in [("numpy", True), ("cv2", True), ("pydantic", True), ("fastapi", True),
                          ("uvicorn", True), ("torch", False), ("anomalib", False), ("rfdetr", False)]:
        v = _ver(mod)
        flag = "" if v else ("  !! MISSING (required)" if required else "  (optional, not installed)")
        print(f"{mod:<12}: {v or '-'}{flag}")
        if required and not v:
            ok = False

    try:
        import torch

        if torch.cuda.is_available():
            print(f"GPU         : {torch.cuda.get_device_name(0)} | CUDA {torch.version.cuda} | "
                  f"{torch.cuda.get_device_properties(0).total_memory / 2**30:.1f} GB")
        else:
            print("GPU         : not available -> CPU mode")
    except ImportError:
        print("GPU         : torch not installed -> CPU mode")

    try:
        from tbm.core.config import get_settings

        s = get_settings()
        print(f"Config      : OK (env={s.app.environment}, server={s.server.host}:{s.server.port}, "
              f"localiser={s.localiser.backend}, anomaly={s.anomaly.backend})")
    except Exception as exc:
        print(f"Config      : INVALID -> {exc}")
        ok = False

    print("Status      :", "READY" if ok else "NOT READY")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
