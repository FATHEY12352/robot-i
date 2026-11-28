import sys
import time
import argparse
from core.feetech_bus import FeetechBus, MockFeetechBus

def main():
    parser = argparse.ArgumentParser(description="SO-101 Feetech Motor Communication Test CLI")
    parser.add_argument("--port", type=str, default="MOCK", help="Serial COM port (e.g., COM3, /dev/ttyUSB0, or MOCK)")
    parser.add_argument("--dof", type=int, default=6, choices=[4, 5, 6], help="Active joint count (4, 5, or 6)")
    parser.add_argument("--torque", action="store_true", help="Enable torque (Warning: arm will hold position!)")
    parser.add_argument("--baud", type=int, default=1000000, help="Bus baudrate (default: 1,000,000)")
    args = parser.parse_args()

    motor_ids = list(range(1, args.dof + 1))
    print("=" * 65)
    print(f"  SO-101 Feetech STS3215 Motor Test CLI")
    print(f"  Port: {args.port} | Baud: {args.baud} | Active Motors: {motor_ids}")
    print(f"  Torque: {'ENABLED' if args.torque else 'DISABLED (Free Move)'}")
    print("=" * 65)

    if args.port.upper() == "MOCK":
        bus = MockFeetechBus(args.port, args.baud)
    else:
        bus = FeetechBus(args.port, args.baud)

    if not bus.connect():
        print(f"[ERROR] Could not open port {args.port}. Check cable connection and permissions.")
        sys.exit(1)

    print(f"[OK] Port opened successfully. Pinging motor IDs 1..{args.dof}...")
    ping_status = {}
    for m_id in motor_ids:
        ok = bus.ping(m_id)
        ping_status[m_id] = ok
        print(f"  -> Motor ID {m_id}: {'ONLINE [OK]' if ok else 'NO RESPONSE [FAIL]'}")

    print(f"\nConfiguring torque state ({'ON' if args.torque else 'OFF'})...")
    bus.set_torque_all(motor_ids, enable=args.torque)

    print("\nReading live positions (0..4095, center ~2048). Press Ctrl+C to stop.")
    print("-" * 65)

    try:
        while True:
            t0 = time.perf_counter()
            positions = bus.read_positions(motor_ids)
            dt = time.perf_counter() - t0
            freq = 1.0 / dt if dt > 0 else 0.0

            pos_str = " | ".join([
                f"J{m_id}: {str(positions[m_id]).rjust(4) if positions[m_id] is not None else 'FAIL'}"
                for m_id in motor_ids
            ])
            sys.stdout.write(f"\r[Loop: {freq:4.1f} Hz] {pos_str}   ")
            sys.stdout.flush()
            time.sleep(0.03)
    except KeyboardInterrupt:
        print("\n\nStopping test...")
    finally:
        bus.set_torque_all(motor_ids, enable=False)
        bus.close()
        print("[OK] Bus closed safely. Done.")

if __name__ == "__main__":
    main()
