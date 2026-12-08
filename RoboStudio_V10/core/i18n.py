"""
RoboStudio V10 — Trilingual Internationalization Engine (English / Russian / Arabic).
Supports instant live switching across top bar, tabs, telemetry graphs, video recorder,
and LeRobot panels without restarting the application.
"""

from __future__ import annotations

from typing import Callable, Dict, List

SUPPORTED_LANGS = ("en", "ru", "ar")

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    # Top Bar & Global
    "app_title": {
        "en": "RoboStudio V10 | Embodied AI Dual-Arm Studio, Live Graphs & Video Suite",
        "ru": "RoboStudio V10 | Студия ИИ-манипуляторов, графики и запись видео",
        "ar": "RoboStudio V10 | استوديو الذراعين والذكاء الاصطناعي والرسوم البيانية وتسجيل الفيديو",
    },
    "brand_sub": {
        "en": "Embodied AI Dual-Arm Suite • Live Telemetry • Rerun & B-Roll Video",
        "ru": "Двуручный ИИ-комплекс • Телеметрия • Rerun и запись B-Roll видео",
        "ar": "منظومة الذراعين والذكاء الاصطناعي • رسوم حية • Rerun وتسجيل الفيديو",
    },
    "status_idle": {
        "en": "● Hardware: Disconnected | Rate: 0.0 Hz | Teleop: Idle",
        "ru": "● Оборудование: Отключено | Частота: 0.0 Гц | Телеоп: Ожидание",
        "ar": "● العتاد: غير متصل | التردد: 0.0 Hz | التحكم: متوقف",
    },
    "status_connected_ready": {
        "en": "● Connected | Rate: {hz:4.1f} Hz | Ready (Torque OFF)",
        "ru": "● Подключено | Частота: {hz:4.1f} Гц | Готов (Момент ВЫКЛ)",
        "ar": "● متصل | التردد: {hz:4.1f} Hz | جاهز (العزم متوقف)",
    },
    "status_connected_teleop": {
        "en": "● Connected | Rate: {hz:4.1f} Hz | TELEOP ACTIVE",
        "ru": "● Подключено | Частота: {hz:4.1f} Гц | ТЕЛЕОП АКТИВЕН",
        "ar": "● متصل | التردد: {hz:4.1f} Hz | مزامنة نشطة",
    },
    "btn_connect": {
        "en": "Connect All",
        "ru": "Подключить всё",
        "ar": "اتصال بالكل",
    },
    "btn_disconnect": {
        "en": "Disconnect All",
        "ru": "Отключить всё",
        "ar": "قطع الاتصال",
    },
    "btn_teleop_start": {
        "en": "▶ Start Teleop",
        "ru": "▶ Старт Телеоп",
        "ar": "▶ بدء المزامنة",
    },
    "btn_teleop_stop": {
        "en": "⏹ Stop Teleop",
        "ru": "⏹ Стоп Телеоп",
        "ar": "⏹ إيقاف المزامنة",
    },
    "btn_estop": {
        "en": "E-STOP",
        "ru": "АВАР. СТОП",
        "ar": "إيقاف طوارئ",
    },
    "btn_dark_mode": {
        "en": "Dark",
        "ru": "Тёмная",
        "ar": "داكن",
    },
    "btn_light_mode": {
        "en": "Light",
        "ru": "Светлая",
        "ar": "فاتح",
    },
    # Tab Headers (kept stable internally via tab_key mapping)
    "tab_arms": {
        "en": "Arms & Calibration",
        "ru": "Руки и калибровка",
        "ar": "الأذرع والمعايرة",
    },
    "tab_telemetry": {
        "en": "Live Telemetry & Graphs",
        "ru": "Телеметрия и графики",
        "ar": "القراءات والرسوم البيانية",
    },
    "tab_video": {
        "en": "Video Recorder",
        "ru": "Запись видео",
        "ar": "تسجيل الفيديو",
    },
    "tab_lerobot": {
        "en": "LeRobot AI Suite",
        "ru": "LeRobot ИИ",
        "ar": "ذكاء LeRobot",
    },
    "tab_pi": {
        "en": "Raspberry Pi Cluster",
        "ru": "Кластер Raspberry Pi",
        "ar": "التحكم البعيد Pi",
    },
    "tab_posing": {
        "en": "Posing Replay",
        "ru": "Запись движений",
        "ar": "تقليد الحركات",
    },
    "tab_programmer": {
        "en": "Servo ID Programmer",
        "ru": "Программатор ID",
        "ar": "مبرمج السيرفوهات",
    },
    "tab_esp32": {
        "en": "ESP32 Firmware",
        "ru": "Прошивка ESP32",
        "ar": "فيرموير ESP32",
    },
    # Arms Tab
    "arms_active_list": {
        "en": "Active Arms",
        "ru": "Активные манипуляторы",
        "ar": "قائمة الأذرع النشطة",
    },
    "btn_refresh_ports": {
        "en": "Refresh Ports ↻",
        "ru": "Обновить порты ↻",
        "ar": "تحديث المنافذ ↻",
    },
    "btn_add_leader": {
        "en": "+ Add Leader",
        "ru": "+ Добавить Leader",
        "ar": "+ إضافة Leader",
    },
    "btn_add_follower": {
        "en": "+ Add Follower",
        "ru": "+ Добавить Follower",
        "ar": "+ إضافة Follower",
    },
    "btn_save_calib": {
        "en": "Save Calib",
        "ru": "Сохранить",
        "ar": "حفظ الإعدادات",
    },
    "btn_zero_calib": {
        "en": "Set Zero Point",
        "ru": "Задать ноль",
        "ar": "تثبيت الصفر",
    },
    "btn_torque_on": {
        "en": "Torque ON",
        "ru": "Момент ВКЛ",
        "ar": "تفعيل العزم",
    },
    "btn_torque_off": {
        "en": "Torque OFF",
        "ru": "Момент ВЫКЛ",
        "ar": "تعطيل العزم",
    },
    "eeprom_limits_lbl": {
        "en": "EEPROM Angle Limits:",
        "ru": "Лимиты углов EEPROM:",
        "ar": "حدود المواتير (EEPROM):",
    },
    "btn_scan_minmax": {
        "en": "Scan Min/Max",
        "ru": "Скан Мин/Макс",
        "ar": "مسح Min/Max",
    },
    "btn_unlock_limits": {
        "en": "Unlock Full (0..4095)",
        "ru": "Открыть (0..4095)",
        "ar": "فتح الحدود (0..4095)",
    },
    "btn_open_live_graphs": {
        "en": "Pop-Out Live Graphs",
        "ru": "Окно графиков",
        "ar": "نافذة الرسوم الحية",
    },
    "btn_manual_enable": {
        "en": "🎚 Enable Manual Sliders (Zero-Jump)",
        "ru": "🎚 Вкл. ручные ползунки (без рывка)",
        "ar": "🎚 تفعيل التحكم بالسلايدر (بدون حركة مفاجئة)",
    },
    "btn_manual_disable": {
        "en": "⏹ Disable Manual Sliders",
        "ru": "⏹ Выкл. ручные ползунки",
        "ar": "⏹ إيقاف التحكم بالسلايدر",
    },
    "manual_hint_off": {
        "en": "Zero-Jump: Sliders lock to current arm pose on enable — moves only when you drag.",
        "ru": "Без рывка: ползунки фиксируют текущую позу — рука движется только при сдвиге.",
        "ar": "آمن تماماً: عند التفعيل يثبت الذراع مكانه ولا يتحرك إلا مع سحبك للسلايدر.",
    },
    "manual_hint_on": {
        "en": "ACTIVE: Drag any joint slider (or -25 / +25) to move directly without Leader arm.",
        "ru": "АКТИВНО: двигайте ползунки суставов напрямую без Leader-руки.",
        "ar": "نشط الآن: حرّك أي سلايدر (أو -25 / +25) لتحريك الموتور مباشرة بدون Leader.",
    },
    # Telemetry & Graphs Tab
    "tel_select_arm": {
        "en": "Monitored Arm:",
        "ru": "Выбранная рука:",
        "ar": "الذراع المراقب:",
    },
    "tel_ping_btn": {
        "en": "Ping Servos ↻",
        "ru": "Опрос серво ↻",
        "ar": "فحص المواتير ↻",
    },
    "tel_clear_graphs": {
        "en": "Clear Graphs",
        "ru": "Очистить графики",
        "ar": "مسح الرسوم",
    },
    "tel_pause_graphs": {
        "en": "Pause",
        "ru": "Пауза",
        "ar": "إيقاف مؤقت",
    },
    "tel_resume_graphs": {
        "en": "Resume",
        "ru": "Продолжить",
        "ar": "استئناف",
    },
    "tel_export_csv": {
        "en": "Export CSV",
        "ru": "Экспорт CSV",
        "ar": "تصدير CSV",
    },
    "graph_position": {
        "en": "Joint Positions (0..4095 ticks)",
        "ru": "Позиции суставов (0..4095)",
        "ar": "مواقع المفاصل (0..4095)",
    },
    "graph_torque": {
        "en": "Torque / Load (%)",
        "ru": "Крутящий момент / Нагрузка (%)",
        "ar": "العزم والحمل (%)",
    },
    "graph_voltage": {
        "en": "Bus Voltage (V)",
        "ru": "Напряжение питания (В)",
        "ar": "جهد التغذية (V)",
    },
    "graph_current": {
        "en": "Current (mA) & Temp (°C)",
        "ru": "Ток (мА) и Темп. (°C)",
        "ar": "التيار (mA) والحرارة (°C)",
    },
    # Video Recorder Tab
    "vid_title": {
        "en": "B-Roll / Training Video Recorder (Dedicated External Camera)",
        "ru": "Запись видео (внешняя камера для съёмки обучения / демо)",
        "ar": "مسجل فيديو التدريب والعرض (كاميرا خارجية مستقلة)",
    },
    "vid_cam_idx": {
        "en": "Camera Index:",
        "ru": "Индекс камеры:",
        "ar": "رقم الكاميرا:",
    },
    "vid_res": {
        "en": "Resolution:",
        "ru": "Разрешение:",
        "ar": "الدقة:",
    },
    "vid_fps": {
        "en": "FPS:",
        "ru": "FPS:",
        "ar": "الإطارات:",
    },
    "vid_save_dir": {
        "en": "Save Folder:",
        "ru": "Папка сохранения:",
        "ar": "مجلد الحفظ:",
    },
    "vid_browse": {
        "en": "Browse...",
        "ru": "Выбрать...",
        "ar": "اختيار مجلد...",
    },
    "vid_open_dir": {
        "en": "Open Folder",
        "ru": "Открыть папку",
        "ar": "فتح المجلد",
    },
    "vid_prefix": {
        "en": "File Prefix:",
        "ru": "Префикс файла:",
        "ar": "اسم الملف:",
    },
    "vid_preview_start": {
        "en": "Start Preview",
        "ru": "Вкл. превью",
        "ar": "تشغيل المعاينة",
    },
    "vid_preview_stop": {
        "en": "Stop Preview",
        "ru": "Выкл. превью",
        "ar": "إيقاف المعاينة",
    },
    "vid_rec_start": {
        "en": "● Record Video",
        "ru": "● Начать запись",
        "ar": "● بدء تسجيل الفيديو",
    },
    "vid_rec_stop": {
        "en": "■ Stop & Save MP4",
        "ru": "■ Стоп и сохранить MP4",
        "ar": "■ إيقاف وحفظ MP4",
    },
    "vid_auto_sync": {
        "en": "Auto-Record during LeRobot Record & Autonomous Rollout",
        "ru": "Автозапись видео во время LeRobot Record и Rollout",
        "ar": "تسجيل تلقائي أثناء تسجيل الداتاسيت وتشغيل الذكاء الاصطناعي",
    },
    "vid_scan_cams": {
        "en": "Scan Cameras",
        "ru": "Найти камеры",
        "ar": "فحص الكاميرات",
    },
    # LeRobot Tab Sections
    "lr_sec1": {
        "en": "1. Arms & Calibration (Clean Conference Setup)",
        "ru": "1. Манипуляторы и калибровка (чистая настройка)",
        "ar": "1. إعدادات الأذرع ومعايرة LeRobot (جديدة بدون ملفات قديمة)",
    },
    "lr_sec2": {
        "en": "2. Cameras & Live Rerun Visualizer (Dual Cam + Waveforms)",
        "ru": "2. Камеры и живой визуализатор Rerun (камеры + графики)",
        "ar": "2. الكاميرات وشاشة Rerun الحية (كاميرتان + موجات الحركة)",
    },
    "lr_sec3": {
        "en": "3. Dataset Recording (lerobot-record + Auto B-Roll Video)",
        "ru": "3. Запись датасета (lerobot-record + авто-видео)",
        "ar": "3. تسجيل الداتاسيت (lerobot-record + فيديو تلقائي)",
    },
    "lr_sec4": {
        "en": "4. ACT Policy Training (Lighting-Robust GPU Augmentation)",
        "ru": "4. Обучение ACT (стойкость к освещению + GPU)",
        "ar": "4. تدريب موديل ACT (مقاومة تغيّر الإضاءة + GPU)",
    },
    "lr_sec5": {
        "en": "5. Autonomous Rollout / Evaluation",
        "ru": "5. Автономный запуск модели (Rollout)",
        "ar": "5. التشغيل الذاتي للموديل (Rollout)",
    },
    "lr_sec6": {
        "en": "6. Terminal & Launcher Log",
        "ru": "6. Журнал запуска и терминала",
        "ar": "6. سجل الأوامر والطرفية",
    },
    "lr_rerun_chk": {
        "en": "Live Rerun Monitor (2 Cams + Joint Waveforms)",
        "ru": "Живой Rerun (2 камеры + графики суставов)",
        "ar": "شاشة Rerun الحية (الكاميرات + موجات المفاصل)",
    },
    "lr_light_aug_chk": {
        "en": "Conference Lighting Augmentation (3000K-15000K + Gamma + Shadows)",
        "ru": "Аугментация освещения (3000K-15000K + Гамма + Тени)",
        "ar": "مقاومة تغير إضاءة المؤتمر (أصفر/أبيض/ظلال)",
    },
    "lr_btn_record": {
        "en": "● Start Recording",
        "ru": "● Начать запись датасета",
        "ar": "● بدء تسجيل الداتاسيت",
    },
    "lr_btn_train": {
        "en": "Launch Local Training",
        "ru": "Запустить обучение (GPU)",
        "ar": "بدء التدريب المحلي (GPU)",
    },
    "lr_btn_rollout": {
        "en": "▶ Run Autonomous Policy",
        "ru": "▶ Запустить автономно",
        "ar": "▶ تشغيل الذكاء الاصطناعي ذاتياً",
    },
}


class I18NManager:
    """Centralized live translation registry."""

    def __init__(self, initial_lang: str = "en"):
        self.lang = initial_lang if initial_lang in SUPPORTED_LANGS else "en"
        self._listeners: List[Callable[[str], None]] = []
        self._widget_bindings: List[tuple[object, str]] = []

    def t(self, key: str, **kwargs) -> str:
        entry = TRANSLATIONS.get(key)
        if not entry:
            return key
        txt = entry.get(self.lang) or entry.get("en") or key
        if kwargs:
            try:
                return txt.format(**kwargs)
            except Exception:
                return txt
        return txt

    def bind(self, widget: object, key: str) -> None:
        """Bind a CTk widget's `text` property so it auto-updates on language change."""
        self._widget_bindings.append((widget, key))
        try:
            widget.configure(text=self.t(key))
        except Exception:
            pass

    def subscribe(self, fn: Callable[[str], None]) -> None:
        self._listeners.append(fn)

    def set_language(self, lang: str) -> None:
        code = lang.strip().lower()
        if code not in SUPPORTED_LANGS:
            return
        self.lang = code
        alive = []
        for widget, key in self._widget_bindings:
            try:
                if hasattr(widget, "winfo_exists") and not widget.winfo_exists():
                    continue
                widget.configure(text=self.t(key))
                alive.append((widget, key))
            except Exception:
                pass
        self._widget_bindings = alive
        for fn in list(self._listeners):
            try:
                fn(code)
            except Exception:
                pass
