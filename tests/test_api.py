import json
import time

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("MQTT_ENABLED", "0")
    from api import main

    main.store.__init__(":memory:")  # banco limpo a cada teste
    main.ingestor.gateway_status.clear()
    with TestClient(main.app) as c:
        yield c, main.ingestor


def telemetry(status="GENERATING", fault="NONE", temp=40.0):
    return json.dumps({
        "site": "demo", "device": "inv-01", "ts": time.time(), "status": status,
        "ac_power_w": 3000, "dc_voltage_v": 400.0, "ac_voltage_v": 220.0,
        "temperature_c": temp, "energy_today_wh": 500, "fault_code": fault,
    }).encode()


def test_health(client):
    c, _ = client
    assert c.get("/health").json() == {"status": "ok"}


def test_dashboard_served(client):
    c, _ = client
    assert "Usina Vigiada" in c.get("/").text


def test_unknown_site_404(client):
    c, _ = client
    assert c.get("/sites/nada/status").status_code == 404


def test_ingest_telemetry_and_status(client):
    c, ing = client
    ing.handle("usina/demo/gateway/status", b"online")
    ing.handle("usina/demo/inverter/inv-01/telemetry", telemetry())
    body = c.get("/sites/demo/status").json()
    assert body["gateway"] == "online" and body["latest"]["ac_power_w"] == 3000
    assert len(c.get("/sites/demo/telemetry?minutes=5").json()) == 1


def test_fault_raises_single_critical_alert(client):
    c, ing = client
    ing.handle("usina/demo/inverter/inv-01/telemetry", telemetry())
    for _ in range(3):  # falha persistente gera só um alerta
        ing.handle("usina/demo/inverter/inv-01/telemetry", telemetry("FAULT", "STRING_OPEN"))
    ing.handle("usina/demo/inverter/inv-01/telemetry", telemetry())
    kinds = [a["kind"] for a in c.get("/sites/demo/alerts").json()]
    assert kinds.count("INVERTER_STRING_OPEN") == 1 and "INVERTER_RECOVERED" in kinds


def test_security_event_alert(client):
    c, ing = client
    ing.handle("usina/demo/inverter/inv-01/telemetry", telemetry())
    ing.handle("usina/demo/security/events",
               json.dumps({"site": "demo", "ts": time.time(), "type": "FENCE_BREACH"}).encode())
    alert = c.get("/sites/demo/alerts").json()[0]
    assert alert["severity"] == "critical" and alert["message"] == "Cerca violada"


def test_garbage_payload_is_ignored(client):
    _, ing = client
    ing.handle("usina/demo/inverter/inv-01/telemetry", b"not json")  # não pode derrubar
