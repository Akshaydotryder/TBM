from __future__ import annotations

from pathlib import Path

import pytest

from tbm.core.config import Settings, load_settings


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    """Settings isolated from the developer's environment and disk state."""
    env = {
        "TBM__PATHS__DB_PATH": str(tmp_path / "events.sqlite"),
        "TBM__LOGGING__FILE": "",
        "TBM__LOGGING__JSON": "false",
        "TBM__ANOMALY__BACKEND": "none",
        "TBM__LOCALISER__BACKEND": "classical",
        "TBM__CALIBRATION__FILE": str(tmp_path / "no_calib.yaml"),
        "TBM__DEVICE__PREFER": "cpu",
    }
    return load_settings(environ=env)
