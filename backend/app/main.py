from fastapi import FastAPI

from app.api.router import api_router


app = FastAPI(
    title="Companion Backend",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


app.include_router(
    api_router
)