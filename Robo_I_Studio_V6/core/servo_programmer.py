import time
import serial
from typing import List, Optional, Tuple

SMS_STS_ID = 5                # EEPROM Register 5 (Servo ID)
SMS_STS_TORQUE_ENABLE = 40     # Register 40 (Torque Enable)
SMS_STS_LOCK = 55              # Register 55 (EEPROM Lock: 0=Unlocked, 1=Locked)
SMS_STS_PRESENT_POSITION = 56  # Register 56 (0x38 LE)


def checksum(body: list) -> int:
    return (~sum(body)) & 0xFF


def write_reg(ser: serial.Serial, servo_id: int, addr: int, values: list):
    length = len(values) + 3
    body = [servo_id, length, 0x03, addr] + values
    chk = checksum(body)
    ser.reset_input_buffer()
    ser.write(bytes([0xFF, 0xFF] + body + [chk]))
    time.sleep(0.005)


def read_reg(ser: serial.Serial, servo_id: int, addr: int, length: int, timeout: float = 0.04) -> Optional[bytes]:
    body = [servo_id, 0x04, 0x02, addr, length]
    chk = checksum(body)
    ser.reset_input_buffer()
    ser.write(bytes([0xFF, 0xFF] + body + [chk]))
    
    t0 = time.time()
    buf = bytearray()
    while time.time() - t0 < timeout:
        if ser.in_waiting:
            buf += ser.read(ser.in_waiting)
        for i in range(len(buf)):
            if buf[i] == servo_id and i + 1 < len(buf):
                pkt_len = buf[i+1]
                total = pkt_len + 2
                if i + total <= len(buf):
                    cand = buf[i : i + total]
                    if checksum(cand[:-1]) == cand[-1]:
                        return bytes(cand[3:-1])
        time.sleep(0.001)
    return None


def ping_servo(ser: serial.Serial, servo_id: int) -> bool:
    body = [servo_id, 0x02, 0x01]
    chk = checksum(body)
    ser.reset_input_buffer()
    ser.write(bytes([0xFF, 0xFF] + body + [chk]))
    time.sleep(0.01)
    t0 = time.time()
    buf = bytearray()
    while time.time() - t0 < 0.03:
        if ser.in_waiting:
            buf += ser.read(ser.in_waiting)
        for i in range(len(buf)):
            if buf[i] == servo_id and i + 1 < len(buf):
                return True
        time.sleep(0.001)
    return False


def scan_servos(port: str, baudrate: int = 1000000, max_id: int = 15) -> List[dict]:
    """مسح وفحص جميع السيرفوهات المتصلة بالمنفذ وإرجاع تفاصيل كل سيرفو."""
    found = []
    try:
        with serial.Serial(port, baudrate, timeout=0.03) as ser:
            for sid in range(1, max_id + 1):
                data = read_reg(ser, sid, SMS_STS_PRESENT_POSITION, 8, timeout=0.03)
                if data and len(data) >= 8:
                    pos = int.from_bytes(data[0:2], 'little')
                    volt = data[6] / 10.0
                    temp = data[7]
                    found.append({
                        "id": sid,
                        "position": pos,
                        "voltage": volt,
                        "temp": temp
                    })
                elif ping_servo(ser, sid):
                    found.append({
                        "id": sid,
                        "position": 2048,
                        "voltage": 12.0,
                        "temp": 30
                    })
    except Exception as e:
        print(f"[Scan Error] {e}")
    return found


def program_servo_id(port: str, old_id: int, new_id: int, baudrate: int = 1000000) -> Tuple[bool, str]:
    """
    برمجة وتغيير معرف السيرفو (Servo ID) في الـ EEPROM بأمان:
    1. تعطيل العزم (Torque = 0).
    2. فك قفل الذاكرة (Lock = 0).
    3. كتابة المعرف الجديد في المسجل 5 (ID Register).
    4. إعادة قفل الذاكرة على المعرف الجديد (Lock = 1).
    5. التحقق من الاستجابة على المعرف الجديد.
    """
    if old_id == new_id:
        return False, "المعرف القديم مطابق للمعرف الجديد!"

    try:
        with serial.Serial(port, baudrate, timeout=0.04) as ser:
            # التحقق أولاً من وجود السيرفو القديم
            if not ping_servo(ser, old_id) and not read_reg(ser, old_id, SMS_STS_PRESENT_POSITION, 2):
                return False, f"لم يتم العثور على أي سيرفو يحمل المعرف {old_id} على المنفذ {port}!"

            # 1. إيقاف العزم
            write_reg(ser, old_id, SMS_STS_TORQUE_ENABLE, [0])
            time.sleep(0.02)

            # 2. فك قفل الـ EEPROM
            write_reg(ser, old_id, SMS_STS_LOCK, [0])
            time.sleep(0.02)

            # 3. كتابة المعرف الجديد في المسجل 5
            write_reg(ser, old_id, SMS_STS_ID, [new_id])
            time.sleep(0.05)

            # 4. إعادة قفل الـ EEPROM على المعرف الجديد
            write_reg(ser, new_id, SMS_STS_LOCK, [1])
            time.sleep(0.02)

            # 5. التحقق النهائي من الاستجابة على المعرف الجديد
            time.sleep(0.05)
            if read_reg(ser, new_id, SMS_STS_PRESENT_POSITION, 2) or ping_servo(ser, new_id):
                return True, f"نجحت العملية! تم تغيير المعرف من {old_id} إلى {new_id} وحفظه في EEPROM بنجاح."
            else:
                return False, f"تم إرسال الأمر ولكن السيرفو لم يستجب فوراً على المعرف {new_id}، تأكد من إعادة تشغيل التغذية."
    except Exception as e:
        return False, f"خطأ في منفذ السيريال: {str(e)}"
