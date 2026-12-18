import pytest

from usina_common.registers import (
    FaultCode,
    InverterReading,
    InverterStatus,
    decode,
    encode,
)


def make(**kw):
    base = dict(status=InverterStatus.GENERATING, ac_power_w=5432, dc_voltage_v=412.3,
                ac_voltage_v=221.7, temperature_c=41.5, energy_today_wh=123_456,
                fault_code=FaultCode.NONE)
    base.update(kw)
    return InverterReading(**base)


def test_roundtrip():
    r = make()
    assert decode(encode(r)) == r


def test_negative_temperature_survives_int16():
    r = make(temperature_c=-5.2)
    assert decode(encode(r)).temperature_c == -5.2


def test_energy_uses_two_registers():
    regs = encode(make(energy_today_wh=70_000))  # > 65535
    assert regs[5] == 1 and regs[6] == 70_000 - 65_536


def test_values_are_16_bit():
    regs = encode(make(ac_power_w=10**9))
    assert all(0 <= v <= 0xFFFF for v in regs)


def test_decode_rejects_short_frame():
    with pytest.raises(ValueError):
        decode([0, 1, 2])
