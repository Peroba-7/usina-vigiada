from usina_common.registers import FaultCode, InverterStatus
from usina_common.solar import SolarPlant, clear_sky_fraction


def test_no_sun_at_night():
    assert clear_sky_fraction(3) == 0
    assert clear_sky_fraction(21) == 0


def test_peak_at_noon():
    assert clear_sky_fraction(12) > clear_sky_fraction(9) > 0


def test_night_is_standby():
    r = SolarPlant(seed=1).step(hour=2, dt_s=60)
    assert r.status == InverterStatus.STANDBY and r.ac_power_w == 0


def test_never_exceeds_rated_power():
    plant = SolarPlant(rated_power_w=8000, seed=7)
    for minute in range(6 * 60, 18 * 60):
        assert plant.step(minute / 60, 60).ac_power_w <= 8100  # margem do ruído


def test_energy_accumulates():
    plant = SolarPlant(seed=3)
    for minute in range(10 * 60, 11 * 60):
        last = plant.step(minute / 60, 60)
    assert last.energy_today_wh > 1000


def test_string_open_halves_power_and_flags_fault():
    ok = SolarPlant(seed=5).step(12, 60)
    bad = SolarPlant(seed=5, fault=FaultCode.STRING_OPEN).step(12, 60)
    assert bad.status == InverterStatus.FAULT
    assert bad.ac_power_w < ok.ac_power_w * 0.6
