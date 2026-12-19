from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.i18n import set_lang
from app.core.exceptions import register_exception_handlers
from app.modules.auth.router import router as auth_router
from app.modules.chat.router import router as chat_router
from app.modules.course.router import router as course_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.knowledge_graph.router import router as knowledge_graph_router
from app.modules.learning_path.router import router as learning_path_router
from app.modules.material.router import router as material_router
from app.modules.progress.router import router as progress_router
from app.modules.community.router import router as community_router
from app.modules.teachback.router import router as teachback_router


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="TeachBack API", version="0.1.0")
    @app.middleware("http")
    async def language_middleware(request, call_next):
        set_lang(request.headers.get("accept-language"))
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)

    for router in (
        auth_router,
        course_router,
        material_router,
        knowledge_graph_router,
        chat_router,
        teachback_router,
        dashboard_router,
        learning_path_router,
        progress_router,
        community_router,
    ):
        app.include_router(router)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
