"""Modelo simples de geração solar, bom o bastante para um demo realista.

Curva em forma de sino entre o nascer e o pôr do sol, com nuvens passageiras
e injeção opcional de falhas. Não é um modelo físico de precisão: o objetivo é
gerar dados com cara de usina de verdade para testar o pipeline.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .registers import FaultCode, InverterReading, InverterStatus

SUNRISE_H = 6.0
SUNSET_H = 18.0


def clear_sky_fraction(hour: float) -> float:
    """Fração da potência nominal em céu limpo (0..1) para a hora do dia."""
    if hour <= SUNRISE_H or hour >= SUNSET_H:
        return 0.0
    x = (hour - SUNRISE_H) / (SUNSET_H - SUNRISE_H)  # 0..1
    return math.sin(math.pi * x) ** 1.5


@dataclass
class SolarPlant:
    rated_power_w: int = 8000
    seed: int | None = None
    fault: FaultCode = FaultCode.NONE
    energy_today_wh: float = 0.0
    _cloud: float = 1.0
    _rng: random.Random = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._rng = random.Random(self.seed)

    def step(self, hour: float, dt_s: float) -> InverterReading:
        """Avança a simulação dt_s segundos e devolve a leitura atual."""
        # Nuvens: passeio aleatório entre 0.35 e 1.0
        self._cloud += self._rng.uniform(-0.04, 0.04)
        if self._rng.random() < 0.01:
            self._cloud -= self._rng.uniform(0.2, 0.4)  # nuvem passando
        self._cloud = min(1.0, max(0.35, self._cloud + 0.01))

        sun = clear_sky_fraction(hour)
        power = self.rated_power_w * sun * self._cloud

        if self.fault == FaultCode.STRING_OPEN:
            power *= 0.5  # metade das strings fora
        elif self.fault in (FaultCode.GRID_LOSS, FaultCode.OVER_TEMPERATURE):
            power = 0.0

        power = max(0.0, power + self._rng.gauss(0, 15) if power > 0 else 0.0)
        self.energy_today_wh += power * dt_s / 3600

        if self.fault != FaultCode.NONE:
            status = InverterStatus.FAULT
        elif power > 0:
            status = InverterStatus.GENERATING
        else:
            status = InverterStatus.STANDBY

        ambient = 18 + 12 * sun
        temperature = ambient + 25 * (power / self.rated_power_w)
        if self.fault == FaultCode.OVER_TEMPERATURE:
            temperature = 85.0

        dc_v = 0.0 if sun == 0 else 380 + 60 * sun + self._rng.gauss(0, 2)
        if self.fault == FaultCode.STRING_OPEN and sun > 0:
            dc_v *= 0.5
        ac_v = 0.0 if self.fault == FaultCode.GRID_LOSS else 220 + self._rng.gauss(0, 1.5)

        return InverterReading(
            status=status,
            ac_power_w=int(power),
            dc_voltage_v=round(dc_v, 1),
            ac_voltage_v=round(ac_v, 1),
            temperature_c=round(temperature, 1),
            energy_today_wh=int(self.energy_today_wh),
            fault_code=self.fault,
        )

    def reset_day(self) -> None:
        self.energy_today_wh = 0.0
