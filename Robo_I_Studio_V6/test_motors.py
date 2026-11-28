import sys
import time
import argparse
from core.feetech_bus import FeetechBus, MockFeetechBus


def main():
    parser = argparse.ArgumentParser(description="Robo_I Studio V6 - Feetech STS3215 Diagnostic CLI")
    parser.add_argument("--port", type=str, default="MOCK", help="COM port (e.g. COM3, /dev/ttyUSB0, or MOCK)")
    parser.add_argument("--dof", type=int, default=6, choices=[4, 5, 6], help="Number of joints to scan (IDs 1..N)")
    parser.add_argument("--baud", type=int, default=1000000, help="Baudrate (default: 1,000,000)")
    parser.add_argument("--torque", action="store_true", help="Enable torque on motors (default: disabled)")
    args = parser.parse_args()

    motor_ids = list(range(1, args.dof + 1))
    print("=" * 78)
    print("  Robo_I Studio V6 | Feetech STS3215 Motor Telemetry Diagnostic")
    print(f"  Port: {args.port} | Baud: {args.baud} | IDs: {motor_ids} | Torque: {'ON' if args.torque else 'OFF'}")
    print("=" * 78)

    bus = MockFeetechBus(args.port, args.baud) if args.port.upper() == "MOCK" else FeetechBus(args.port, args.baud)
    if not bus.connect():
        print(f"[ERROR] Failed to open {args.port}.")
        sys.exit(1)

    print("Scanning IDs 1..6...")
    for m_id in range(1, 7):
        ok = bus.ping(m_id)
        print(f"  ID {m_id}: {'ONLINE [OK]' if ok else 'OFFLINE'}")

    bus.set_torque_all(motor_ids, enable=args.torque)
    print("\nStreaming live telemetry (Ctrl+C to stop)...")
    print("-" * 78)

    try:
        while True:
            t0 = time.perf_counter()
            lines = []
            for m_id in motor_ids:
                tel = bus.read_motor_telemetry(m_id)
                if tel.online:
                    lines.append(
                        f"ID{m_id}: Pos={tel.position:4d}({tel.angle_deg:5.1f}°) "
                        f"Load={tel.load_pct:+5.1f}% Cur={tel.current_ma:5.1f}mA "
                        f"V={tel.voltage_v:4.1f}V T={tel.temperature_c:2d}°C"
                    )
                else:
                    lines.append(f"ID{m_id}: OFFLINE")
            dt = time.perf_counter() - t0
            hz = 1.0 / dt if dt > 0 else 0.0
            output = f"[{hz:4.1f} Hz] " + " | ".join(lines)
            sys.stdout.write("\r" + output[:160].ljust(160))
            sys.stdout.flush()
            time.sleep(0.04)
    except KeyboardInterrupt:
        print("\n\nStopping diagnostic...")
    finally:
        bus.set_torque_all(motor_ids, enable=False)
        bus.close()
        print("[OK] Bus closed safely.")


if __name__ == "__main__":
    main()
