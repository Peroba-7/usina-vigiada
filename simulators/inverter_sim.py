"""Simulador de inversor solar via Modbus TCP.

Expõe o mapa de registradores de `usina_common.registers` e atualiza os valores
a cada segundo seguindo a curva solar. O relógio pode ser acelerado para que um
dia inteiro caiba em poucos minutos de demo.

Variáveis de ambiente:
    MODBUS_HOST          (padrão 0.0.0.0)
    MODBUS_PORT          (padrão 5020)
    SIM_SPEED            minutos simulados por segundo real (padrão 1 = 1 dia em 24 min)
    SIM_START_HOUR       hora inicial do relógio simulado (padrão 6.0)
    SIM_RATED_POWER_W    potência nominal (padrão 8000)
    SIM_INTRUSION_PROB   chance por segundo, à noite, de abrir porta/cerca (padrão 0.002)

Injeção de falhas: escreva um FaultCode no holding register 10
(ex.: 101 = string aberta). Escreva 0 para limpar.
"""

from __future__ import annotations

import asyncio
import logging
import os
import random

from pymodbus.datastore import (
    ModbusDeviceContext,
    ModbusSequentialDataBlock,
    ModbusServerContext,
)
from pymodbus.server import StartAsyncTcpServer

from usina_common.registers import (
    COIL_COUNT,
    DI_COUNT,
    DI_DOOR,
    DI_FENCE,
    FaultCode,
    encode,
)
from usina_common.solar import SUNRISE_H, SUNSET_H, SolarPlant

log = logging.getLogger("inverter_sim")

FC_COILS = 1
FC_DI = 2
FC_HOLDING = 3
FAULT_INJECT_REG = 10


def build_context() -> ModbusServerContext:
    device = ModbusDeviceContext(
        di=ModbusSequentialDataBlock(0, [0] * (DI_COUNT + 1)),
        co=ModbusSequentialDataBlock(0, [0] * (COIL_COUNT + 1)),
        hr=ModbusSequentialDataBlock(0, [0] * 16),
        ir=ModbusSequentialDataBlock(0, [0] * 2),
    )
    return ModbusServerContext(devices=device, single=True)


async def update_loop(ctx: ModbusServerContext, plant: SolarPlant, speed: float, start_hour: float,
                      intrusion_prob: float) -> None:
    device = ctx[0]
    sim_hour = start_hour
    rng = random.Random()
    while True:
        # Falha injetada externamente (ex.: pelo dashboard ou por um teste)
        requested = device.getValues(FC_HOLDING, FAULT_INJECT_REG, 1)[0]
        try:
            plant.fault = FaultCode(requested)
        except ValueError:
            plant.fault = FaultCode.NONE

        reading = plant.step(sim_hour, dt_s=60 * speed)
        device.setValues(FC_HOLDING, 0, encode(reading))

        # Intrusão simulada apenas à noite; volta ao normal sozinha
        night = sim_hour < SUNRISE_H or sim_hour > SUNSET_H
        door = fence = 0
        if night and rng.random() < intrusion_prob:
            door, fence = 1, rng.choice([0, 1])
            log.warning("intrusão simulada às %05.2fh", sim_hour)
        device.setValues(FC_DI, DI_DOOR, [door])
        device.setValues(FC_DI, DI_FENCE, [fence])

        sim_hour += speed / 60
        if sim_hour >= 24:
            sim_hour -= 24
            plant.reset_day()
        log.debug("%05.2fh %s", sim_hour, reading)
        await asyncio.sleep(1)


async def main() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    host = os.getenv("MODBUS_HOST", "0.0.0.0")
    port = int(os.getenv("MODBUS_PORT", "5020"))
    speed = float(os.getenv("SIM_SPEED", "1"))
    start_hour = float(os.getenv("SIM_START_HOUR", "6.0"))
    plant = SolarPlant(rated_power_w=int(os.getenv("SIM_RATED_POWER_W", "8000")))
    intrusion_prob = float(os.getenv("SIM_INTRUSION_PROB", "0.002"))

    ctx = build_context()
    asyncio.create_task(update_loop(ctx, plant, speed, start_hour, intrusion_prob))
    log.info("simulador Modbus em %s:%s (velocidade %sx)", host, port, speed)
    await StartAsyncTcpServer(context=ctx, address=(host, port))


if __name__ == "__main__":
    asyncio.run(main())
