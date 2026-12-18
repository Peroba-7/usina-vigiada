"""API da nuvem (FastAPI).

Rotas:
    GET /health
    GET /sites
    GET /sites/{site}/status            última leitura + status do gateway
    GET /sites/{site}/telemetry?minutes=60
    GET /sites/{site}/alerts?limit=50
Documentação interativa em /docs.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

from .db import Store
from .ingest import Ingestor, start_mqtt

store = Store(os.getenv("DB_PATH", ":memory:"))
ingestor = Ingestor(store)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    client = None
    if os.getenv("MQTT_ENABLED", "1") == "1":
        client = start_mqtt(ingestor, os.getenv("MQTT_HOST", "localhost"),
                            int(os.getenv("MQTT_PORT", "1883")),
                            os.getenv("MQTT_USER"), os.getenv("MQTT_PASSWORD"))
    yield
    if client:
        client.loop_stop()
        client.disconnect()


app = FastAPI(title="Usina Vigiada API", version="0.1.0", lifespan=lifespan)
# Front-end fica em /dashboard na raiz do repositório (pode ser trocado por DASHBOARD_DIR)
DASHBOARD_DIR = Path(os.getenv("DASHBOARD_DIR", Path(__file__).resolve().parents[2] / "dashboard"))


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(DASHBOARD_DIR / "index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/sites")
def sites() -> list[str]:
    return store.sites()


@app.get("/sites/{site}/status")
def site_status(site: str) -> dict:
    latest = store.latest(site)
    if latest is None:
        raise HTTPException(404, f"sem dados para o site '{site}'")
    return {"gateway": ingestor.gateway_status.get(site, "unknown"), "latest": latest}


@app.get("/sites/{site}/telemetry")
def telemetry(site: str, minutes: float = Query(60, gt=0, le=7 * 24 * 60)) -> list[dict]:
    return store.history(site, minutes)


@app.get("/sites/{site}/alerts")
def alerts(site: str, limit: int = Query(50, gt=0, le=1000)) -> list[dict]:
    return store.alerts(site, limit)
