"""Typed error taxonomy. One error schema is used by the API for all of them."""

from __future__ import annotations


class TBMError(Exception):
    """Base error. ``code`` is stable and machine readable."""

    code = "internal_error"
    http_status = 500
    retryable = False

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ConfigError(TBMError):
    code = "config_error"


class InvalidInputError(TBMError):
    """Caller supplied bad data (user error)."""

    code = "invalid_input"
    http_status = 422


class NotFoundError(TBMError):
    code = "not_found"
    http_status = 404


class ModelNotAvailableError(TBMError):
    """A model backend is configured but weights/dependencies are missing."""

    code = "model_not_available"
    http_status = 503


class CameraError(TBMError):
    """Camera/video source could not be opened or read."""

    code = "camera_error"
    http_status = 503
    retryable = True


class ConflictError(TBMError):
    code = "conflict"
    http_status = 409
