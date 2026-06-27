from fastapi import FastAPI
from app.routes import auth_routes, document_routes
from app.database import engine, Base
from app.services.file_service import ensure_storage_directories
import logging
import os

logger = logging.getLogger(__name__)

app = FastAPI(title="GED Aéroport Backend")

app.include_router(auth_routes.router, prefix="/auth", tags=["auth"])
app.include_router(document_routes.router, prefix="/documents", tags=["documents"])


@app.on_event("startup")
def on_startup():
    try:
        ensure_storage_directories()
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables ensured on startup.")
    except Exception as e:
        logger.exception("Failed creating tables on startup: %s", e)


@app.get("/")
def read_root():
    return {"message": "GED Aéroport backend running"}
