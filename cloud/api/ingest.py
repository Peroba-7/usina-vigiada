"""Assina os tópicos MQTT da borda e grava telemetria + alertas."""

from __future__ import annotations

import json
import logging

import paho.mqtt.client as mqtt

from .alerts import evaluate_security_event, evaluate_telemetry
from .db import Store

log = logging.getLogger("ingest")

TOPICS = [
    ("usina/+/inverter/+/telemetry", 1),
    ("usina/+/security/events", 1),
    ("usina/+/gateway/status", 1),
]


class Ingestor:
    def __init__(self, store: Store) -> None:
        self.store = store
        self.gateway_status: dict[str, str] = {}

    def handle(self, topic: str, payload: bytes) -> None:
        parts = topic.split("/")
        try:
            if topic.endswith("/telemetry"):
                t = json.loads(payload)
                previous = self.store.latest(t["site"], t["device"])
                self.store.add_telemetry(t)
                for alert in evaluate_telemetry(t, previous):
                    log.warning("[%s] %s", alert.severity, alert.message)
                    self.store.add_alert(alert)
            elif topic.endswith("/security/events"):
                for alert in evaluate_security_event(json.loads(payload)):
                    log.warning("[%s] %s", alert.severity, alert.message)
                    self.store.add_alert(alert)
            elif topic.endswith("/gateway/status"):
                self.gateway_status[parts[1]] = payload.decode()
        except (ValueError, KeyError) as exc:
            log.error("mensagem inválida em %s: %s", topic, exc)


def start_mqtt(ingestor: Ingestor, host: str, port: int,
               user: str | None = None, password: str | None = None) -> mqtt.Client:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="cloud-ingest")
    if user:
        client.username_pw_set(user, password)

    def on_connect(c, _u, _f, reason_code, _p):
        log.info("ingest conectado ao MQTT (%s)", reason_code)
        c.subscribe(TOPICS)

    client.on_connect = on_connect
    client.on_message = lambda _c, _u, msg: ingestor.handle(msg.topic, msg.payload)
    client.reconnect_delay_set(1, 30)
    client.connect_async(host, port, keepalive=30)
    client.loop_start()
    return client
