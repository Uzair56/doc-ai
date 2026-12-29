# Collects all route files into one router, which app/main.py attaches to the app.

from fastapi import APIRouter

from app.api.routes import documents, health

api_router = APIRouter()
# Adds GET /health.
api_router.include_router(health.router)
# Adds the document routes under /documents, e.g. POST /documents/extract.
# "tags" groups them together on the docs page.
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])