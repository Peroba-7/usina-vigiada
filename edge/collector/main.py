"""Coletor de borda: lê o inversor via Modbus e publica no MQTT.

Roda no gateway (EG5120, Raspberry Pi ou PC). Toda leitura passa pela fila
offline antes de ir para o broker, então nada se perde se a rede cair.

Tópicos publicados:
    usina/<SITE_ID>/inverter/<DEVICE_ID>/telemetry   (JSON, QoS 1)
    usina/<SITE_ID>/security/events                  (JSON, QoS 1)
    usina/<SITE_ID>/gateway/status                   (online/offline, retained, LWT)

Variáveis de ambiente:
    MODBUS_HOST, MODBUS_PORT, MODBUS_DEVICE_ID
    MQTT_HOST, MQTT_PORT, MQTT_USER, MQTT_PASSWORD
    SITE_ID (padrão demo-01), DEVICE_ID (padrão inv-01)
    POLL_INTERVAL_S (padrão 5), BUFFER_PATH (padrão /data/outbox.db)
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time

import paho.mqtt.client as mqtt
from pymodbus.client import AsyncModbusTcpClient

from collector.buffer import OfflineBuffer
from usina_common.registers import DI_COUNT, DI_DOOR, DI_FENCE, HOLDING_COUNT, decode

log = logging.getLogger("collector")


def telemetry_payload(site: str, device: str, registers: list[int], ts: float) -> dict:
    reading = decode(registers)
    return {"site": site, "device": device, "ts": round(ts, 3), **reading.to_dict()}


def security_events(site: str, previous: list[bool], current: list[bool], ts: float) -> list[dict]:
    """Gera eventos apenas na borda de subida (fechado -> aberto)."""
    names = {DI_DOOR: "DOOR_OPEN", DI_FENCE: "FENCE_BREACH"}
    events = []
    for idx, name in names.items():
        if current[idx] and not previous[idx]:
            events.append({"site": site, "ts": round(ts, 3), "type": name, "input": idx})
    return events


class Publisher:
    def __init__(self, site: str, buffer: OfflineBuffer) -> None:
        self.site = site
        self.buffer = buffer
        self.status_topic = f"usina/{site}/gateway/status"
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id=f"edge-{site}", clean_session=False)
        user = os.getenv("MQTT_USER")
        if user:
            self.client.username_pw_set(user, os.getenv("MQTT_PASSWORD"))
        self.client.will_set(self.status_topic, "offline", qos=1, retain=True)
        self.client.on_connect = self._on_connect
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)

    def _on_connect(self, client, _userdata, _flags, reason_code, _props) -> None:
        if reason_code == 0:
            log.info("MQTT conectado")
            client.publish(self.status_topic, "online", qos=1, retain=True)
        else:
            log.error("MQTT recusou conexão: %s", reason_code)

    def start(self, host: str, port: int) -> None:
        self.client.connect_async(host, port, keepalive=30)
        self.client.loop_start()

    def enqueue(self, topic: str, payload: dict) -> None:
        self.buffer.push(topic, json.dumps(payload, separators=(",", ":")))

    def flush(self) -> int:
        """Envia o que estiver na fila. Retorna quantas mensagens saíram."""
        if not self.client.is_connected():
            return 0
        sent: list[int] = []
        for msg_id, topic, payload in self.buffer.peek(200):
            info = self.client.publish(topic, payload, qos=1)
            if info.rc != mqtt.MQTT_ERR_SUCCESS:
                break
            sent.append(msg_id)
        self.buffer.ack(sent)
        return len(sent)


async def run() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    site = os.getenv("SITE_ID", "demo-01")
    device = os.getenv("DEVICE_ID", "inv-01")
    device_id = int(os.getenv("MODBUS_DEVICE_ID", "1"))
    interval = float(os.getenv("POLL_INTERVAL_S", "5"))

    buffer = OfflineBuffer(os.getenv("BUFFER_PATH", "/data/outbox.db"))
    pub = Publisher(site, buffer)
    pub.start(os.getenv("MQTT_HOST", "localhost"), int(os.getenv("MQTT_PORT", "1883")))

    modbus = AsyncModbusTcpClient(os.getenv("MODBUS_HOST", "localhost"),
                                  port=int(os.getenv("MODBUS_PORT", "5020")))
    tel_topic = f"usina/{site}/inverter/{device}/telemetry"
    sec_topic = f"usina/{site}/security/events"
    prev_di = [False] * DI_COUNT

    while True:
        started = time.monotonic()
        queued = 0  # mensagens geradas neste ciclo
        try:
            if not modbus.connected:
                await modbus.connect()
            hr = await modbus.read_holding_registers(0, count=HOLDING_COUNT, device_id=device_id)
            di = await modbus.read_discrete_inputs(0, count=DI_COUNT, device_id=device_id)
            if hr.isError() or di.isError():
                raise OSError(f"resposta Modbus com erro: {hr} / {di}")
            now = time.time()
            pub.enqueue(tel_topic, telemetry_payload(site, device, hr.registers, now))
            queued += 1
            current_di = list(di.bits[:DI_COUNT])
            for event in security_events(site, prev_di, current_di, now):
                log.warning("evento de segurança: %s", event["type"])
                pub.enqueue(sec_topic, event)
                queued += 1
            prev_di = current_di
        except Exception as exc:  # noqa: BLE001 - o coletor nunca pode morrer
            log.error("falha na leitura Modbus: %s", exc)
            modbus.close()

        sent = pub.flush()
        if sent > queued:  # saiu mais do que o ciclo gerou: havia atraso acumulado
            log.info("rede de volta: fila offline descarregada (%d mensagens)", sent)
        elif len(buffer):
            log.debug("%d mensagens aguardando rede", len(buffer))

        await asyncio.sleep(max(0.0, interval - (time.monotonic() - started)))


if __name__ == "__main__":
    asyncio.run(run())
