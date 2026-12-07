"""Liveness and readiness endpoints.

- /healthz — process is up. Never touches external dependencies.
- /readyz  — can serve traffic. Checks DB if configured.
"""

from fastapi import APIRouter, Response, status
from sqlalchemy import text

from src.shared.database import SessionDep

router = APIRouter(tags=["Health"])


@router.get("/healthz", include_in_schema=False)
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/readyz", include_in_schema=False)
async def readyz(response: Response, session: SessionDep) -> dict[str, str]:
    checks: dict[str, str] = {}

    try:
        await session.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = f"error: {exc}"

    if any(v != "ok" for v in checks.values()):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unavailable", **checks}

    return {"status": "ok", **checks}
