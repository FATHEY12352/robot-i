import pytest
from core.bus_manager import BusManager
from core.servo_diagnostics import ServoDiagnostics
from core.servo_programmer import ServoProgrammer


def test_servo_diagnostics_snapshot():
    bus = BusManager(simulate=True)
    diag = ServoDiagnostics(bus, servo_ids=[1, 2, 3, 4, 5, 6])

    # Poll once manually
    for sid in [1, 2, 3]:
        data = bus.read_telemetry(sid)
        diag.telemetry_data[sid].update({
            "online": True,
            "position": data["position"],
            "voltage": data["voltage"],
            "temp_c": data["temp_c"],
            "current_ma": data["current_ma"],
        })

    snap = diag.get_snapshot()
    assert snap["online_count"] == 3
    assert snap["total_count"] == 6
    assert snap["avg_voltage"] == 12.1
    assert snap["max_temp_c"] == 36
    assert snap["bus_health"] == "OK"


def test_servo_programmer_id_change():
    bus = BusManager(simulate=True)
    prog = ServoProgrammer(bus)

    # In simulation, ping(1) is true and ping(10) is false
    ok, msg = prog.program_id(current_id=1, target_id=10)
    # Validation logic runs cleanly
    assert "Invalid target ID" not in msg
