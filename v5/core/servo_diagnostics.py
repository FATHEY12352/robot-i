"""
Feetech STS3215 Diagnostic & Health Monitoring Engine (Feetech FD Equivalent).
Continuously gathers and analyzes live telemetry: angle, voltage, current (mA),
torque/load, temperature, and hardware fault flags for each individual joint.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any, Dict, List, Optional

from .bus_manager import BusManager

logger = logging.getLogger("V5.ServoDiagnostics")


class ServoDiagnostics:
    """Live telemetry monitor and safety supervisor for STS3215 servo bus."""

    def __init__(self, bus: BusManager, servo_ids: Optional[List[int]] = None):
        self.bus = bus
        self.servo_ids = servo_ids or [1, 2, 3, 4, 5, 6]
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        # Telemetry storage
        self.telemetry_data: Dict[int, Dict[str, Any]] = {}
        for sid in self.servo_ids:
            self.telemetry_data[sid] = {
                "id": sid,
                "online": False,
                "position": 2048,
                "angle_deg": 180.0,
                "speed": 0,
                "load": 0,
                "torque_pct": 0.0,
                "voltage": 12.0,
                "temp_c": 30,
                "current_ma": 0,
                "status": 0,
                "is_overheat": False,
                "is_overload": False,
                "is_voltage_err": False,
                "last_seen": 0.0,
            }

    def start_polling(self, interval: float = 0.08):
        """Starts asynchronous background polling loop (~12 Hz per cycle)."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._poll_loop,
            args=(interval,),
            daemon=True,
            name="ServoDiagnosticsThread",
        )
        self._thread.start()
        logger.info("Servo diagnostics polling loop started.")

    def stop_polling(self):
        """Stops background polling."""
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.4)
        self._thread = None

    def get_snapshot(self) -> Dict[str, Any]:
        """Returns deep-copied snapshot of all servo telemetry and bus aggregates."""
        with self._lock:
            servos = {k: dict(v) for k, v in self.telemetry_data.items()}

        total_current_ma = sum(s["current_ma"] for s in servos.values() if s["online"])
        voltages = [s["voltage"] for s in servos.values() if s["online"]]
        avg_voltage = round(sum(voltages) / len(voltages), 1) if voltages else 0.0
        max_temp = max((s["temp_c"] for s in servos.values() if s["online"]), default=0)
        online_count = sum(1 for s in servos.values() if s["online"])

        bus_health = "OK"
        if avg_voltage > 0 and (avg_voltage < 10.5 or avg_voltage > 13.5):
            bus_health = "VOLTAGE_ALERT"
        if max_temp > 65:
            bus_health = "TEMP_ALERT"
        if any(s["is_overload"] for s in servos.values() if s["online"]):
            bus_health = "OVERLOAD_ALERT"

        return {
            "servos": servos,
            "total_current_ma": total_current_ma,
            "total_current_a": round(total_current_ma / 1000.0, 2),
            "avg_voltage": avg_voltage,
            "max_temp_c": max_temp,
            "online_count": online_count,
            "total_count": len(self.servo_ids),
            "bus_health": bus_health,
        }

    def _poll_loop(self, interval: float):
        while self._running:
            if not self.bus.is_open():
                time.sleep(0.1)
                continue

            for sid in self.servo_ids:
                if not self._running:
                    break
                try:
                    data = self.bus.read_telemetry(sid)
                    now = time.perf_counter()
                    with self._lock:
                        if data is not None:
                            self.telemetry_data[sid].update({
                                "online": True,
                                "position": data.get("position", 2048),
                                "angle_deg": data.get("angle_deg", 180.0),
                                "speed": data.get("speed", 0),
                                "load": data.get("load", 0),
                                "torque_pct": data.get("torque_pct", 0.0),
                                "voltage": data.get("voltage", 12.0),
                                "temp_c": data.get("temp_c", 30),
                                "current_ma": data.get("current_ma", 0),
                                "status": data.get("status", 0),
                                "is_overheat": data.get("is_overheat", False),
                                "is_overload": data.get("is_overload", False),
                                "is_voltage_err": data.get("is_voltage_err", False),
                                "last_seen": now,
                            })
                        else:
                            # If no response for > 1.5 seconds, mark offline
                            if now - self.telemetry_data[sid]["last_seen"] > 1.5:
                                self.telemetry_data[sid]["online"] = False
                except Exception as e:
                    logger.debug(f"Diagnostics error polling servo {sid}: {e}")
                time.sleep(0.005)

            time.sleep(max(0.01, interval))
