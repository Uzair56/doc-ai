# Application entry point. Start it with: uvicorn app.main:app --reload

from fastapi import FastAPI

from app.api.router import api_router

# Create the web app. The title is shown on the automatic docs page (/docs).
app = FastAPI(title="Doc AI")
# Attach every route (health check + documents) to the app.
app.include_router(api_router)