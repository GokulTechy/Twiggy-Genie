"""Main FastAPI application entry point mounting REST API and Remote MCP Server (/mcp)."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from app.api import auth, carts, chat, groups, menus, orders, restaurants
from app.config import get_settings
from app.database import SessionLocal, init_db
from app.mcp.tools import EXACT_MCP_TOOL_NAMES
from app.models.dish import Dish
from app.models.restaurant import Restaurant


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()

    mcp_server = None
    mcp_asgi_app = None
    try:
        from app.mcp.server import create_mcp_server_and_app

        mcp_server, mcp_asgi_app = create_mcp_server_and_app()
    except ImportError:
        pass

    @asynccontextmanager
    async def app_lifespan(app: FastAPI):
        init_db()
        # Automatically import the official dataset on first deploy when DB is empty (idempotent)
        try:
            with SessionLocal() as db:
                if (db.scalar(select(func.count(Restaurant.id))) or 0) == 0:
                    from app.seed.import_dataset import import_dataset

                    import_dataset(db)
        except Exception:
            pass
        if mcp_server is not None and hasattr(mcp_server, "session_manager"):
            async with mcp_server.session_manager.run():
                yield
        else:
            yield

    app = FastAPI(
        title=settings.APP_NAME,
        description="AI-powered food ordering platform with Commerce API, Remote MCP Server (8 tools), and Gemini Agent.",
        version="1.0.0",
        lifespan=app_lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(restaurants.router)
    app.include_router(menus.router)
    app.include_router(carts.router)
    app.include_router(orders.router)
    app.include_router(groups.router)
    app.include_router(chat.router)

    @app.get("/api/context", tags=["system"])
    def ambient_context(city: str | None = None) -> dict:
        from app.services.context_service import build_ambient_context

        return build_ambient_context(city)

    @app.get("/health", tags=["system"])
    def health() -> dict:
        with SessionLocal() as db:
            restaurant_count = db.scalar(select(func.count(Restaurant.id))) or 0
            dish_count = db.scalar(select(func.count(Dish.id))) or 0
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "dataset_loaded": restaurant_count > 0 and dish_count > 0,
            "restaurants": restaurant_count,
            "dishes": dish_count,
            "mcp_path": settings.MCP_PATH,
            "mcp_tool_count": len(EXACT_MCP_TOOL_NAMES),
            "gemini_configured": bool(settings.GEMINI_API_KEY and not settings.GEMINI_API_KEY.startswith("your_")),
        }

    # Mount the official Remote MCP Server over Streamable HTTP when the mcp SDK is installed
    if mcp_asgi_app is not None:
        app.mount(settings.MCP_PATH, mcp_asgi_app)

        @app.middleware("http")
        async def _normalize_mcp_slash(request, call_next):
            if request.url.path == settings.MCP_PATH:
                request.scope["path"] = f"{settings.MCP_PATH}/"
                request.scope["raw_path"] = f"{settings.MCP_PATH}/".encode("utf-8")
            return await call_next(request)

    return app


app = create_app()
