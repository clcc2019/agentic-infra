from __future__ import annotations

import uvicorn

from agentic_infra.config import settings


def main() -> None:
    uvicorn.run("agentic_infra.app:app", host=settings.api_host, port=settings.api_port)


if __name__ == "__main__":
    main()
