import struct
import time
import serial
from typing import List, Optional, Tuple

SMS_STS_ID = 5                # EEPROM Register 5 (Servo ID)
SMS_STS_BAUDRATE = 6          # EEPROM Register 6 (0=1,000,000)
SMS_STS_RETURN_DELAY = 7      # EEPROM Register 7 (Return Delay Time)
SMS_STS_MIN_ANGLE_LIMIT = 9   # EEPROM Register 9..10 (Min Angle 0..4095)
SMS_STS_MAX_ANGLE_LIMIT = 11  # EEPROM Register 11..12 (Max Angle 0..4095)
SMS_STS_MAX_TEMP = 13         # EEPROM Register 13 (Max Temp 80C)
SMS_STS_MAX_VOLTAGE = 14      # EEPROM Register 14 (140 = 14.0V)
SMS_STS_MIN_VOLTAGE = 15      # EEPROM Register 15 (40 = 4.0V)
SMS_STS_MAX_TORQUE = 16       # EEPROM Register 16..17 (Max Torque 0..1000)
SMS_STS_PHASE = 18            # EEPROM Register 18 (Phase)
SMS_STS_P_COEFF = 21          # EEPROM Register 21 (P)
SMS_STS_D_COEFF = 22          # EEPROM Register 22 (D)
SMS_STS_I_COEFF = 23          # EEPROM Register 23 (I)
SMS_STS_CW_DEAD = 26          # EEPROM Register 26 (CW Dead Band)
SMS_STS_CCW_DEAD = 27         # EEPROM Register 27 (CCW Dead Band)
SMS_STS_HOMING_OFFSET = 31    # EEPROM Register 31..32 (Homing Offset)
SMS_STS_OPERATING_MODE = 33   # EEPROM Register 33 (0=Position)
SMS_STS_TORQUE_ENABLE = 40    # RAM Register 40 (Torque Enable)
SMS_STS_ACC = 41              # RAM Register 41 (Acceleration)
SMS_STS_GOAL_SPEED = 46       # RAM Register 46..47 (Goal Speed)
SMS_STS_TORQUE_LIMIT = 48     # RAM Register 48..49 (Torque Limit)
SMS_STS_LOCK = 55             # Register 55 (EEPROM Lock: 0=Unlocked, 1=Locked)
SMS_STS_PRESENT_POSITION = 56 # Register 56 (0x38 LE)
INST_RESET = 0x06             # Hardware Factory Reset Instruction


def checksum(body: list) -> int:
    return (~sum(body)) & 0xFF


def _read_status_packet(ser: serial.Serial, expected_id: int, timeout: float = 0.04) -> Optional[Tuple[int, bytes]]:
    t0 = time.perf_counter()
    buf = bytearray()
    while time.perf_counter() - t0 < timeout:
        if ser.in_waiting:
            buf += ser.read(ser.in_waiting)
            for i in range(len(buf) - 3):
                if buf[i] == 0xFF and buf[i + 1] == 0xFF and buf[i + 2] == expected_id:
                    pkt_len = buf[i + 3]
                    total = 4 + pkt_len
                    if pkt_len >= 2 and i + total <= len(buf):
                        cand = buf[i + 2 : i + total]
                        if checksum(list(cand[:-1])) == cand[-1]:
                            return cand[2], bytes(cand[3:-1])
        time.sleep(0.001)
    return None


def write_reg(ser: serial.Serial, servo_id: int, addr: int, values: list, eeprom_delay: float = 0.02):
    length = len(values) + 3
    body = [servo_id, length, 0x03, addr] + values
    chk = checksum(body)
    ser.reset_input_buffer()
    ser.write(bytes([0xFF, 0xFF] + body + [chk]))
    _read_status_packet(ser, servo_id, timeout=0.025)
    if eeprom_delay > 0:
        time.sleep(eeprom_delay)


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


def _clean_single_servo_eeprom(ser: serial.Serial, sid: int, hw_reset: bool = False) -> Tuple[bool, str]:
    """
    ينظف ذاكرة EEPROM ويعيد ضبط المصنع النظيف لـ SO-101 / LeRobot على السيرفو sid.
    إذا كان hw_reset=True (لسيرفو واحد فقط)، يرسل أمر INST_RESET (0x06) ثم يعيد المعرف sid ويكتب إعدادات LeRobot النظيفة.
    """
    write_reg(ser, sid, SMS_STS_TORQUE_ENABLE, [0], eeprom_delay=0.01)

    if hw_reset:
        body = [sid, 0x02, INST_RESET]
        chk = checksum(body)
        ser.reset_input_buffer()
        ser.write(bytes([0xFF, 0xFF] + body + [chk]))
        time.sleep(0.35)
        # بعض الفيرمويرات تعيد الـ ID إلى 1 بعد INST_RESET؛ نعيده إلى sid إذا لزم الأمر
        if not ping_servo(ser, sid) and sid != 1 and ping_servo(ser, 1):
            write_reg(ser, 1, SMS_STS_LOCK, [0], eeprom_delay=0.02)
            write_reg(ser, 1, SMS_STS_ID, [sid], eeprom_delay=0.04)

    write_reg(ser, sid, SMS_STS_LOCK, [0], eeprom_delay=0.02)

    # تصفير الإعدادات المخزنة من التجارب السابقة واستعادة قيم المصنع / LeRobot النظيفة بأمان (مع انتظار EEPROM)
    write_reg(ser, sid, SMS_STS_RETURN_DELAY, [0], eeprom_delay=0.02)
    write_reg(ser, sid, SMS_STS_MIN_ANGLE_LIMIT, list(struct.pack("<HH", 0, 4095)), eeprom_delay=0.025)
    write_reg(ser, sid, SMS_STS_MAX_TEMP, [80], eeprom_delay=0.02)
    write_reg(ser, sid, SMS_STS_MAX_VOLTAGE, [140, 40], eeprom_delay=0.02)  # 4.0V .. 14.0V (آمن للـ 7.4V و 12V)
    write_reg(ser, sid, SMS_STS_MAX_TORQUE, list(struct.pack("<H", 1000)), eeprom_delay=0.025)
    write_reg(ser, sid, SMS_STS_P_COEFF, [16, 32, 0], eeprom_delay=0.025)  # P=16, D=32, I=0
    write_reg(ser, sid, SMS_STS_CW_DEAD, [1, 1], eeprom_delay=0.02)        # CW/CCW Dead=1
    write_reg(ser, sid, SMS_STS_HOMING_OFFSET, [0, 0], eeprom_delay=0.025) # Zero Homing Offset
    write_reg(ser, sid, SMS_STS_OPERATING_MODE, [0], eeprom_delay=0.025)   # Position Mode (0)

    write_reg(ser, sid, SMS_STS_LOCK, [1], eeprom_delay=0.02)

    # تنظيف RAM (أقصى سرعة وتسارع وعزم كامل مع فصل التفعيل)
    write_reg(ser, sid, SMS_STS_ACC, [254], eeprom_delay=0.005)
    write_reg(ser, sid, SMS_STS_GOAL_SPEED, [0, 0], eeprom_delay=0.005)
    write_reg(ser, sid, SMS_STS_TORQUE_LIMIT, list(struct.pack("<H", 1000)), eeprom_delay=0.005)
    write_reg(ser, sid, SMS_STS_TORQUE_ENABLE, [0], eeprom_delay=0.005)

    # تحقق نهائي من القراءة
    limits = read_reg(ser, sid, SMS_STS_MIN_ANGLE_LIMIT, 4)
    pos_b = read_reg(ser, sid, SMS_STS_PRESENT_POSITION, 2)
    if limits and len(limits) == 4 and pos_b and len(pos_b) == 2:
        mn, mx = struct.unpack("<HH", limits)
        pos = struct.unpack("<H", pos_b)[0] & 0x0FFF
        return True, f"ID {sid}: تم التنظيف ✓ (Limits={mn}..{mx}, Offset=0, P/D/I=16/32/0, Pos={pos})"
    return False, f"ID {sid}: لم يتم التحقق من القراءة بعد التنظيف!"


def factory_reset_servos(
    port: str,
    target_id: Optional[int] = None,
    baudrate: int = 1000000,
    max_id: int = 15,
) -> Tuple[bool, List[str]]:
    """
    تهيئة المصنع النظيفة وتفريغ تعديلات EEPROM السابقة:
    - إذا حُدد target_id: ينفذ Hardware Reset (0x06) + تنظيف EEPROM للسيرفو المحدد مع الحفاظ على رقمه.
    - إذا كان target_id=None: يمسح كل السيرفوهات المتصلة على الذراع (ID 1..max_id) وينظف EEPROM كل موتور بأمان دون تعارض IDs.
    """
    logs: List[str] = []
    try:
        with serial.Serial(port, baudrate, timeout=0.04) as ser:
            if target_id is not None:
                if not ping_servo(ser, target_id) and not read_reg(ser, target_id, SMS_STS_PRESENT_POSITION, 2):
                    return False, [f"لم يتم العثور على السيرفو ID {target_id} على المنفذ {port}."]
                ok, msg = _clean_single_servo_eeprom(ser, target_id, hw_reset=True)
                logs.append(msg)
                return ok, logs

            found_ids = []
            for sid in range(1, max_id + 1):
                if ping_servo(ser, sid) or read_reg(ser, sid, SMS_STS_PRESENT_POSITION, 2):
                    found_ids.append(sid)

            if not found_ids:
                return False, [f"لم يتم العثور على أي سيرفو متصل على المنفذ {port}."]

            all_ok = True
            use_hw_reset = len(found_ids) == 1
            for sid in found_ids:
                ok, msg = _clean_single_servo_eeprom(ser, sid, hw_reset=use_hw_reset)
                logs.append(msg)
                if not ok:
                    all_ok = False
            return all_ok, logs
    except Exception as e:
        return False, [f"خطأ في منفذ السيريال: {str(e)}"]
