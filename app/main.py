"""App entry point: wires middleware, API routes and the static frontend."""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.responses import Response
from starlette.types import Scope

from app.api.routes import router
from app.api.security import SecurityHeaders

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

STATIC_DIR = Path(__file__).parent / "static"


class CachedStatic(StaticFiles):
    """Static assets: cache for a day; the HTML shell is always revalidated."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        is_html = path in ("", ".", "index.html")
        response.headers["Cache-Control"] = "no-cache" if is_html else "public, max-age=86400"
        return response


app = FastAPI(title="Sanjeevani Bridge", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(SecurityHeaders)
app.include_router(router)


@app.get("/healthz", include_in_schema=False)
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


app.mount("/", CachedStatic(directory=STATIC_DIR, html=True), name="static")
