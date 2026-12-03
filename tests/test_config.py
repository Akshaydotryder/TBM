from __future__ import annotations

import pytest
from pydantic import ValidationError

from tbm.core.config import PROJECT_ROOT, load_settings


def test_yaml_loads_and_paths_are_absolute():
    s = load_settings(environ={})
    assert s.server.port == 8000
    assert s.paths.data_dir.is_absolute()
    assert s.paths.data_dir == (PROJECT_ROOT / "data").resolve()


def test_env_override_nested_and_typed():
    s = load_settings(environ={"TBM__SERVER__PORT": "9001", "TBM__SPEC__OVERLAP_MAX_MM": "10.5",
                               "TBM__LOCALISER__RFDETR__CONFIDENCE": "0.3"})
    assert s.server.port == 9001
    assert s.spec.overlap_max_mm == 10.5
    assert s.localiser.rfdetr.confidence == 0.3


def test_invalid_values_rejected():
    with pytest.raises(ValidationError):
        load_settings(environ={"TBM__SERVER__PORT": "70000"})
    with pytest.raises(ValidationError):
        load_settings(environ={"TBM__SPEC__OVERLAP_MIN_MM": "9", "TBM__SPEC__OVERLAP_MAX_MM": "8"})


def test_unknown_keys_rejected():
    with pytest.raises(ValidationError):
        load_settings(environ={"TBM__SERVER__PROT": "1"})


def test_settings_are_immutable():
    s = load_settings(environ={})
    with pytest.raises(ValidationError):
        s.server.port = 1  # type: ignore[misc]
