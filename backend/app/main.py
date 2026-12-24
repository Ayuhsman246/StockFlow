from pathlib import Path
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.config import get_settings
from backend.app.routers.health import router as health_router
from backend.app.routers import authentication, categories, dashboard, products, reports, suppliers, transactions, users
from backend.app.services.errors import ServiceError
from backend.app.services.inventory_service import InventoryConflict
from sqlalchemy.exc import IntegrityError, OperationalError

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        description="StockFlow inventory management API",
        version="0.1.0",
        debug=False,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.middleware("http")
    async def safe_responses(request: Request, call_next):
        try:
            response = await call_next(request)
        except Exception as exc:
            logger.error("Unhandled request error: %s", type(exc).__name__)
            response = JSONResponse(status_code=500, content={"detail": "Internal server error"})
        if request.url.path.startswith("/api/auth"):
            response.headers["Cache-Control"] = "no-store"
        if settings.app_env == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "same-origin"
        return response
    app.include_router(health_router, prefix="/api")
    for router in (authentication.router, categories.router, suppliers.router, products.router,
                   transactions.router, dashboard.router, reports.router, users.router):
        app.include_router(router, prefix="/api")

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        errors = [{"loc": list(error["loc"]), "msg": error["msg"], "type": error["type"]}
                  for error in exc.errors()]
        return JSONResponse(status_code=422, content={"detail": errors})

    @app.exception_handler(ServiceError)
    async def service_error_handler(request: Request, exc: ServiceError):
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=headers)

    @app.exception_handler(InventoryConflict)
    async def inventory_error_handler(request: Request, exc: InventoryConflict):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request: Request, exc: IntegrityError):
        return JSONResponse(status_code=409, content={"detail": "Duplicate or referenced record constraint violated"})

    @app.exception_handler(OperationalError)
    async def database_error_handler(request: Request, exc: OperationalError):
        return JSONResponse(status_code=503, content={"detail": "Database temporarily unavailable"})
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR / "static"), name="static")

    @app.get("/", include_in_schema=False)
    def home() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/{page}", include_in_schema=False)
    def frontend_page(page: str) -> FileResponse:
        if page == "dashboard":
            return FileResponse(FRONTEND_DIR / "index.html")
        pages = {"products", "categories", "suppliers", "stock-in", "stock-out", "history", "reports", "login"}
        if page not in pages:
            raise HTTPException(status_code=404, detail="Page not found")
        return FileResponse(FRONTEND_DIR / "pages" / f"{page}.html")

    return app


app = create_app()
