"""FastAPI application entry point."""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("app").setLevel(logging.INFO)
logger = logging.getLogger("app")

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Vaani")


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


# Mounted last so API routes take precedence over static files.
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
