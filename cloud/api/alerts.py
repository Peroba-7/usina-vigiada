"""Regras de alerta avaliadas a cada telemetria ou evento recebido.

Regras puras (sem I/O) para serem fáceis de testar.
"""

from __future__ import annotations

from dataclasses import dataclass

TEMP_WARNING_C = 70.0


@dataclass(frozen=True)
class Alert:
    site: str
    ts: float
    severity: str  # info | warning | critical
    kind: str
    message: str


def evaluate_telemetry(t: dict, previous: dict | None = None) -> list[Alert]:
    alerts: list[Alert] = []
    site, ts = t["site"], t["ts"]
    was_fault = previous is not None and previous.get("status") == "FAULT"

    if t["status"] == "FAULT" and not was_fault:
        critical = t["fault_code"] == "STRING_OPEN"  # possível corte de cabo
        alerts.append(Alert(
            site, ts,
            "critical" if critical else "warning",
            f"INVERTER_{t['fault_code']}",
            f"Inversor {t['device']} em falha: {t['fault_code']}",
        ))
    elif t["status"] != "FAULT" and was_fault:
        alerts.append(Alert(site, ts, "info", "INVERTER_RECOVERED",
                            f"Inversor {t['device']} voltou ao normal"))

    prev_temp = previous.get("temperature_c", 0) if previous else 0
    if t["temperature_c"] >= TEMP_WARNING_C > prev_temp:
        alerts.append(Alert(site, ts, "warning", "HIGH_TEMPERATURE",
                            f"Temperatura do inversor em {t['temperature_c']:.1f} °C"))
    return alerts


def evaluate_security_event(e: dict) -> list[Alert]:
    messages = {
        "DOOR_OPEN": "Porta do quadro aberta",
        "FENCE_BREACH": "Cerca violada",
    }
    return [Alert(e["site"], e["ts"], "critical", e["type"],
                  messages.get(e["type"], e["type"]))]
