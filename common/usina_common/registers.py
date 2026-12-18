"""Mapa de registradores Modbus do inversor solar (simulado).

O mesmo mapa é usado pelo simulador (escrita) e pelo coletor de borda (leitura),
garantindo que os dois lados falem a mesma "língua".

Holding registers (função 03), endereço base 0:

| Reg | Campo            | Tipo    | Escala | Unidade |
|-----|------------------|---------|--------|---------|
| 0   | status           | uint16  | 1      | enum    |
| 1   | ac_power         | uint16  | 1      | W       |
| 2   | dc_voltage       | uint16  | 0.1    | V       |
| 3   | ac_voltage       | uint16  | 0.1    | V       |
| 4   | temperature      | int16   | 0.1    | °C      |
| 5-6 | energy_today     | uint32  | 1      | Wh      |
| 7   | fault_code       | uint16  | 1      | código  |

Discrete inputs (função 02): 0 = porta do quadro aberta, 1 = cerca violada.
Coils (função 01/05): 0 = sirene, 1 = refletor.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import IntEnum

HOLDING_COUNT = 8
DI_COUNT = 2
COIL_COUNT = 2

DI_DOOR = 0
DI_FENCE = 1
COIL_SIREN = 0
COIL_FLOODLIGHT = 1


class InverterStatus(IntEnum):
    STANDBY = 0  # noite / sem irradiância
    GENERATING = 1
    FAULT = 2


class FaultCode(IntEnum):
    NONE = 0
    STRING_OPEN = 101  # string desconectada (ex.: cabo cortado)
    OVER_TEMPERATURE = 102
    GRID_LOSS = 103


@dataclass(frozen=True)
class InverterReading:
    status: InverterStatus
    ac_power_w: int
    dc_voltage_v: float
    ac_voltage_v: float
    temperature_c: float
    energy_today_wh: int
    fault_code: FaultCode

    def to_dict(self) -> dict:
        d = asdict(self)
        d["status"] = self.status.name
        d["fault_code"] = self.fault_code.name
        return d


def _u16(value: int) -> int:
    return max(0, min(0xFFFF, int(round(value))))


def _i16_to_u16(value: int) -> int:
    value = max(-0x8000, min(0x7FFF, int(round(value))))
    return value & 0xFFFF


def _u16_to_i16(value: int) -> int:
    return value - 0x10000 if value & 0x8000 else value


def encode(reading: InverterReading) -> list[int]:
    """Converte uma leitura em 8 registradores de 16 bits."""
    energy = max(0, min(0xFFFFFFFF, int(reading.energy_today_wh)))
    return [
        int(reading.status),
        _u16(reading.ac_power_w),
        _u16(reading.dc_voltage_v * 10),
        _u16(reading.ac_voltage_v * 10),
        _i16_to_u16(reading.temperature_c * 10),
        (energy >> 16) & 0xFFFF,
        energy & 0xFFFF,
        int(reading.fault_code),
    ]


def decode(registers: list[int]) -> InverterReading:
    """Converte 8 registradores de volta em uma leitura tipada."""
    if len(registers) < HOLDING_COUNT:
        raise ValueError(f"esperados {HOLDING_COUNT} registradores, recebidos {len(registers)}")
    r = registers
    return InverterReading(
        status=InverterStatus(r[0]),
        ac_power_w=r[1],
        dc_voltage_v=r[2] / 10,
        ac_voltage_v=r[3] / 10,
        temperature_c=_u16_to_i16(r[4]) / 10,
        energy_today_wh=(r[5] << 16) | r[6],
        fault_code=FaultCode(r[7]),
    )
