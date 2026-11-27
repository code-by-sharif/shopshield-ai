import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.app.config import settings
from backend.app.api.routes import router as api_router


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=settings.DESCRIPTION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://shopshield-ai.vercel.app",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Mount API endpoints
app.include_router(api_router)


# Mount Frontend static files in production if dist directory exists
if os.path.exists(settings.FRONTEND_DIST_DIR):

    assets_dir = os.path.join(settings.FRONTEND_DIST_DIR, "assets")

    if os.path.exists(assets_dir):
        app.mount(
            "/assets",
            StaticFiles(directory=assets_dir),
            name="assets",
        )

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str, request: Request):

        # Exclude API routes
        if full_path.startswith("api/"):
            return {
                "message": "API route not found",
            }

        file_path = os.path.join(
            settings.FRONTEND_DIST_DIR,
            full_path,
        )

        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)

        index_file = os.path.join(
            settings.FRONTEND_DIST_DIR,
            "index.html",
        )

        if os.path.exists(index_file):
            return FileResponse(index_file)

        return {
            "message": "ShopShield AI Backend API Active. Frontend not yet compiled."
        }

else:

    @app.get("/")
    async def root_fallback():
        return {
            "project": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "status": "online",
            "message": "FastAPI backend running. Compile frontend to serve single-origin SPA."
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
