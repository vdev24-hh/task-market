from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

from src.admin.router import router as admin_router
from src.config import settings
from src.profile.router import router as profile_router
from src.proposals.router import router as proposals_router
from src.shared.database import Base, engine
from src.shared.health import router as health_router
from src.shared.logging import RequestIdMiddleware, configure_logging, get_logger
from src.shared.templates import templates
from src.tasks.router import router as tasks_router
from src.users import OptionalUserDep
from src.users.router import router as users_router

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("app_started", env=settings.APP_ENV.value)

    yield

    await engine.dispose()
    logger.info("app_stopped")


app = FastAPI(title="Task Market", lifespan=lifespan)

app.add_middleware(RequestIdMiddleware)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def index(
    request: Request,
    current_user: OptionalUserDep,
):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"is_guest": not current_user},
    )


@app.get("/privacy", response_class=HTMLResponse, include_in_schema=False)
async def privacy(
    request: Request,
):
    return templates.TemplateResponse(
        request=request,
        name="privacy.html",
        context={"base_url": settings.PRIVACY_BASE_URL, "name": settings.PRIVACY_NAME},
    )


app.include_router(health_router)
app.include_router(users_router)
app.include_router(tasks_router)
app.include_router(proposals_router)
app.include_router(profile_router)
app.include_router(admin_router)
