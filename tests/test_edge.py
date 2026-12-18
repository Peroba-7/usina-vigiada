from collector.buffer import OfflineBuffer
from collector.main import security_events, telemetry_payload
from usina_common.registers import FaultCode, InverterReading, InverterStatus, encode


def test_buffer_is_fifo_and_ack_removes():
    b = OfflineBuffer()
    for i in range(5):
        b.push("t", str(i))
    items = b.peek(3)
    assert [p for _, _, p in items] == ["0", "1", "2"]
    b.ack([i for i, _, _ in items])
    assert len(b) == 2 and b.peek(1)[0][2] == "3"


def test_buffer_drops_oldest_when_full():
    b = OfflineBuffer(max_items=3)
    for i in range(10):
        b.push("t", str(i))
    assert [p for _, _, p in b.peek(10)] == ["7", "8", "9"]


def test_security_event_only_on_rising_edge():
    assert security_events("s", [False, False], [True, False], 1.0)[0]["type"] == "DOOR_OPEN"
    assert security_events("s", [True, False], [True, False], 2.0) == []


def test_telemetry_payload_shape():
    r = InverterReading(InverterStatus.GENERATING, 4000, 400.0, 220.0, 35.0, 900, FaultCode.NONE)
    p = telemetry_payload("demo", "inv-01", encode(r), 1700000000.0)
    assert p["site"] == "demo" and p["ac_power_w"] == 4000 and p["status"] == "GENERATING"
