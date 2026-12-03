"""Server entrypoint: ``python -m tbm.serve`` — runs uvicorn with values from the
central config (``server.*``), so host/port/workers are never hard-coded in scripts."""

from __future__ import annotations

import uvicorn

from tbm.core.config import get_settings


def main() -> None:
    s = get_settings()
    uvicorn.run(
        "tbm.api.app:create_app",
        factory=True,
        host=s.server.host,
        port=s.server.port,
        workers=s.server.workers,
        reload=s.server.reload,
        log_config=None,  # our structured logging is configured by the app factory
        timeout_graceful_shutdown=5,
    )


if __name__ == "__main__":
    main()
