import sys
import time
import threading
import customtkinter as ctk
import serial.tools.list_ports

from core.feetech_bus import FeetechBus

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


def get_real_com_ports():
    """قراءة المنافذ الحقيقية فقط بدون أي Mock."""
    ports = [p.device for p in serial.tools.list_ports.comports()]
    return ports if ports else ["No Ports"]


class SimpleArmStudio(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Robo_I Studio V6 - Real Arm Controller")
        self.geometry("1100x760")
        self.minsize(950, 680)

        # ---------------- المتغيرات الأساسية ----------------
        self.dof = 6  # عدد المواتير (افتراضياً 6)
        self.motor_ids = list(range(1, 7))

        # منافذ حقيقية تم اكتشافها تلقائياً
        detected = get_real_com_ports()
        default_leader = "COM42" if "COM42" in detected else (detected[0] if detected else "COM1")
        default_follower = "COM43" if "COM43" in detected else (detected[1] if len(detected) > 1 else default_leader)

        self.leader_port_var = ctk.StringVar(value=default_leader)
        self.follower_port_var = ctk.StringVar(value=default_follower)
        self.num_leaders_var = ctk.StringVar(value="1 Leader")

        # حالة التشغيل
        self.is_connected = False
        self.teleop_active = False
        self.follower_torque_enabled = False
        self.stop_requested = False

        # حافلات الاتصال الفعلي (Real Hardware Buses)
        self.leader_bus: FeetechBus = None
        self.follower_bus: FeetechBus = None

        # مصفوفات المعايرة والاتجاهات
        self.zero_offsets = {i: 0 for i in self.motor_ids}
        self.directions = {i: 1 for i in self.motor_ids}

        # بيانات القياس اللحظية
        self.leader_positions = {i: 0 for i in self.motor_ids}
        self.follower_positions = {i: 0 for i in self.motor_ids}
        self.loop_hz = 0.0

        self._build_gui()
        self._start_control_loop()

    def _build_gui(self):
        # ---------------- الشريط العلوي الدائم ----------------
        top_bar = ctk.CTkFrame(self, height=60, corner_radius=8, fg_color="#0f172a")
        top_bar.pack(fill="x", padx=10, pady=(10, 5))

        title_lbl = ctk.CTkLabel(
            top_bar, text="⚡ Real Arm Controller",
            font=ctk.CTkFont(size=20, weight="bold"), text_color="#38bdf8"
        )
        title_lbl.pack(side="left", padx=15)

        self.status_lbl = ctk.CTkLabel(
            top_bar, text="Hardware: DISCONNECTED | Loop: 0.0 Hz | Teleop: OFF",
            font=ctk.CTkFont(family="Consolas", size=13), text_color="#e2e8f0"
        )
        self.status_lbl.pack(side="left", expand=True)

        self.estop_btn = ctk.CTkButton(
            top_bar, text="🚨 E-STOP (فصل العزم)", fg_color="#dc2626", hover_color="#991b1b",
            font=ctk.CTkFont(size=15, weight="bold"), width=160, height=40,
            command=self.emergency_stop
        )
        self.estop_btn.pack(side="right", padx=15, pady=8)

        # ---------------- التبويبين المطلوبين فقط ----------------
        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=5)

        self.tab_ctrl = self.tabs.add("1. التحكم والمعايرة (Control & Calibration)")
        self.tab_telemetry = self.tabs.add("2. بيانات المواتير الحية (Live Motor Data)")

        self._build_tab_control()
        self._build_tab_telemetry()

    # =========================================================
    # التبويب الأول: اختيار الأذرع، المعايرة، والتحكم
    # =========================================================
    def _build_tab_control(self):
        f = self.tab_ctrl
        ports = get_real_com_ports()

        # إعدادات المنافذ
        cfg_frame = ctk.CTkFrame(f)
        cfg_frame.pack(fill="x", padx=10, pady=10)

        # اختيار Leader واحد أو اثنين
        ctk.CTkLabel(cfg_frame, text="وضع الـ Leader:", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, padx=8, pady=8, sticky="w")
        leader_mode = ctk.CTkSegmentedButton(cfg_frame, values=["1 Leader", "2 Leaders"], variable=self.num_leaders_var)
        leader_mode.grid(row=0, column=1, padx=8, pady=8)

        ctk.CTkLabel(cfg_frame, text="منفذ ذراع القائد (Leader COM):").grid(row=0, column=2, padx=8, pady=8, sticky="e")
        self.leader_combo = ctk.CTkComboBox(cfg_frame, values=ports, variable=self.leader_port_var, width=120)
        self.leader_combo.grid(row=0, column=3, padx=8, pady=8)

        ctk.CTkLabel(cfg_frame, text="منفذ ذراع التابع (Follower COM):").grid(row=0, column=4, padx=8, pady=8, sticky="e")
        self.follower_combo = ctk.CTkComboBox(cfg_frame, values=ports, variable=self.follower_port_var, width=120)
        self.follower_combo.grid(row=0, column=5, padx=8, pady=8)

        refresh_btn = ctk.CTkButton(cfg_frame, text="تحديث المنافذ ↻", width=100, command=self._refresh_ports)
        refresh_btn.grid(row=0, column=6, padx=10, pady=8)

        # أزرار الإجراءات (اتصال، معايرة وتصفير، تشغيل التحكم)
        btn_frame = ctk.CTkFrame(f, fg_color="#1e293b")
        btn_frame.pack(fill="x", padx=10, pady=8)

        self.connect_btn = ctk.CTkButton(
            btn_frame, text="🔌 اتصال بالعتاد الفعلي (Connect)", fg_color="#2563eb",
            font=ctk.CTkFont(weight="bold"), width=180, height=36,
            command=self.toggle_connect
        )
        self.connect_btn.pack(side="left", padx=10, pady=10)

        self.zero_btn = ctk.CTkButton(
            btn_frame, text="🎯 معايرة الوضعية الحالية (Calibrate)", fg_color="#0284c7",
            state="disabled", font=ctk.CTkFont(weight="bold"), width=210, height=36,
            command=self.calibrate_zero
        )
        self.zero_btn.pack(side="left", padx=8, pady=10)

        self.torque_btn = ctk.CTkButton(
            btn_frame, text="⚡ تفعيل عزم التابع (Torque ON)", fg_color="#475569",
            state="disabled", font=ctk.CTkFont(weight="bold"), width=200, height=36,
            command=self.toggle_follower_torque
        )
        self.torque_btn.pack(side="left", padx=8, pady=10)

        self.teleop_btn = ctk.CTkButton(
            btn_frame, text="▶ بدء التحكم (Start Teleop)", fg_color="#16a34a",
            state="disabled", font=ctk.CTkFont(weight="bold"), width=180, height=36,
            command=self.toggle_teleop
        )
        self.teleop_btn.pack(side="left", padx=8, pady=10)

        # شريط ومؤشرات موضع المواتير (Leader -> Follower)
        joints_box = ctk.CTkFrame(f)
        joints_box.pack(fill="both", expand=True, padx=10, pady=8)
        ctk.CTkLabel(joints_box, text="متابعة حركة المواتير الحقيقية (Leader ➡️ Follower)", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=12, pady=6)

        self.joint_widgets = []
        for j in range(1, 7):
            row = ctk.CTkFrame(joints_box, fg_color="#0f172a")
            row.pack(fill="x", padx=10, pady=4)

            lbl = ctk.CTkLabel(row, text=f"موتور {j} (ID {j}):", width=110, anchor="w", font=ctk.CTkFont(weight="bold"))
            lbl.pack(side="left", padx=8)

            l_lbl = ctk.CTkLabel(row, text="Leader: ----", width=110, font=ctk.CTkFont(family="Consolas"))
            l_lbl.pack(side="left", padx=4)

            bar = ctk.CTkProgressBar(row, width=320)
            bar.set(0.5)
            bar.pack(side="left", padx=10)

            f_lbl = ctk.CTkLabel(row, text="Follower: ----", width=110, font=ctk.CTkFont(family="Consolas"))
            f_lbl.pack(side="left", padx=4)

            dir_btn = ctk.CTkButton(
                row, text="اتجاه (+1)", width=90, fg_color="#334155",
                command=lambda jid=j: self._toggle_dir(jid)
            )
            dir_btn.pack(side="left", padx=8)

            self.joint_widgets.append({
                "leader_lbl": l_lbl, "bar": bar, "foll_lbl": f_lbl, "dir_btn": dir_btn
            })

    # =========================================================
    # التبويب الثاني: قراءة بيانات المواتير الحية للكوم المتصل
    # =========================================================
    def _build_tab_telemetry(self):
        f = self.tab_telemetry

        top_ctrl = ctk.CTkFrame(f)
        top_ctrl.pack(fill="x", padx=10, pady=8)

        ctk.CTkLabel(top_ctrl, text="اختر الذراع لعرض بيانات مواتيره الحية:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
        self.inspect_arm_var = ctk.StringVar(value="Follower Arm")
        inspect_seg = ctk.CTkSegmentedButton(top_ctrl, values=["Leader Arm", "Follower Arm"], variable=self.inspect_arm_var)
        inspect_seg.pack(side="left", padx=10)

        ping_btn = ctk.CTkButton(top_ctrl, text="فحص المواتير (Ping All)", width=130, command=self._ping_active_bus)
        ping_btn.pack(side="left", padx=10)

        self.tel_info_lbl = ctk.CTkLabel(top_ctrl, text="قراءات حقيقية مباشرة من مسجلات Feetech STS3215", text_color="#38bdf8")
        self.tel_info_lbl.pack(side="right", padx=15)

        # جدول البيانات
        tbl = ctk.CTkFrame(f)
        tbl.pack(fill="both", expand=True, padx=10, pady=8)

        col_hdr = ctk.CTkFrame(tbl, fg_color="#0f172a")
        col_hdr.pack(fill="x", padx=8, pady=(8, 4))
        headers = [
            ("الموتور", 90), ("الحالة", 90), ("الموقع الفعلي (0..4095)", 180),
            ("شريط الموضع", 200), ("العزم / الحمل (%)", 140), ("التيار (mA)", 120),
            ("الجهد", 100), ("الحرارة", 90)
        ]
        for t, w in headers:
            ctk.CTkLabel(col_hdr, text=t, width=w, font=ctk.CTkFont(weight="bold"), text_color="#38bdf8").pack(side="left", padx=4, pady=6)

        self.tel_rows = []
        for m_id in range(1, 7):
            r = ctk.CTkFrame(tbl, fg_color="#1e293b")
            r.pack(fill="x", padx=8, pady=3)

            c_id = ctk.CTkLabel(r, text=f"ID {m_id}", width=90, font=ctk.CTkFont(weight="bold"))
            c_id.pack(side="left", padx=4, pady=6)

            c_stat = ctk.CTkLabel(r, text="OFFLINE", width=90, text_color="#94a3b8", font=ctk.CTkFont(family="Consolas"))
            c_stat.pack(side="left", padx=4)

            c_pos = ctk.CTkLabel(r, text="---- (---.-°)", width=180, font=ctk.CTkFont(family="Consolas"))
            c_pos.pack(side="left", padx=4)

            c_bar = ctk.CTkProgressBar(r, width=200)
            c_bar.set(0.5)
            c_bar.pack(side="left", padx=4)

            c_load = ctk.CTkLabel(r, text="  0.0 %", width=140, font=ctk.CTkFont(family="Consolas"))
            c_load.pack(side="left", padx=4)

            c_cur = ctk.CTkLabel(r, text="  0.0 mA", width=120, font=ctk.CTkFont(family="Consolas"))
            c_cur.pack(side="left", padx=4)

            c_volt = ctk.CTkLabel(r, text="--.- V", width=100, font=ctk.CTkFont(family="Consolas"))
            c_volt.pack(side="left", padx=4)

            c_temp = ctk.CTkLabel(r, text="-- °C", width=90, font=ctk.CTkFont(family="Consolas"))
            c_temp.pack(side="left", padx=4)

            self.tel_rows.append({
                "stat": c_stat, "pos": c_pos, "bar": c_bar,
                "load": c_load, "cur": c_cur, "volt": c_volt, "temp": c_temp
            })

    # =========================================================
    # دوال الاتصال والتحكم والمعايرة
    # =========================================================
    def _refresh_ports(self):
        ports = get_real_com_ports()
        self.leader_combo.configure(values=ports)
        self.follower_combo.configure(values=ports)

    def toggle_connect(self):
        if not self.is_connected:
            lp = self.leader_port_var.get()
            fp = self.follower_port_var.get()

            # اتصال حقيقي بـ 1,000,000 باود
            self.leader_bus = FeetechBus(lp, baudrate=1000000, timeout=0.03)
            self.follower_bus = FeetechBus(fp, baudrate=1000000, timeout=0.03)

            l_ok = self.leader_bus.connect()
            f_ok = self.follower_bus.connect()

            if not l_ok or not f_ok:
                msg = f"فشل الاتصال: Leader={l_ok}, Follower={f_ok}. تأكد من المنافذ."
                self.status_lbl.configure(text=msg, text_color="#ef4444")
                if l_ok: self.leader_bus.close()
                if f_ok: self.follower_bus.close()
                return

            # عند الاتصال: فصل العزم بالكامل عن الذراعين (Leader و Follower)
            # حتى يتمكن المستخدم من تحريك الاثنين بحرية وضبطهما على نفس الوضعية
            self.leader_bus.set_torque_all(self.motor_ids, enable=False)
            self.follower_bus.set_torque_all(self.motor_ids, enable=False)
            self.follower_torque_enabled = False

            # تشغيل قراءة القياسات في الخلفية
            self.leader_bus.start_telemetry_polling(self.motor_ids, hz=20.0)
            self.follower_bus.start_telemetry_polling(self.motor_ids, hz=20.0)

            self.is_connected = True
            self.connect_btn.configure(text="قطع الاتصال (Disconnect)", fg_color="#dc2626")
            self.zero_btn.configure(state="normal")
            self.torque_btn.configure(state="normal", text="⚡ تفعيل عزم التابع (Torque ON)", fg_color="#d97706")
            self.teleop_btn.configure(state="normal")
            self.status_lbl.configure(
                text=f"CONNECTED (العزم مفصول عن الذراعين - اضبط وضعية الأذرع يدوياً ثم اضغط معايرة)",
                text_color="#38bdf8"
            )
        else:
            self.emergency_stop()
            if self.leader_bus: self.leader_bus.close()
            if self.follower_bus: self.follower_bus.close()
            self.is_connected = False
            self.follower_torque_enabled = False
            self.connect_btn.configure(text="🔌 اتصال بالعتاد الفعلي (Connect)", fg_color="#2563eb")
            self.zero_btn.configure(state="disabled")
            self.teleop_btn.configure(state="disabled")
            self.torque_btn.configure(state="disabled", text="⚡ تفعيل عزم التابع (Torque ON)", fg_color="#475569")
            self.status_lbl.configure(text="Hardware: DISCONNECTED", text_color="#e2e8f0")

    def calibrate_zero(self):
        """
        المعايرة الحقيقية الصحيحة بين الذراعين:
        يتم قراءة موضع الـ Leader وموضع الـ Follower في هذه اللحظة،
        وحساب فرق الإزاحة (Offset) الفعلي بينهما لكل مفصل:
        offset = follower_current - leader_current
        """
        if not self.is_connected or not self.leader_bus or not self.follower_bus:
            return
        
        calib_details = []
        for m in self.motor_ids:
            leader_cur = self.leader_bus.telemetry[m].position
            follower_cur = self.follower_bus.telemetry[m].position
            
            # حساب الفرق النسبي المباشر بين الذراعين
            self.zero_offsets[m] = follower_cur - leader_cur
            calib_details.append(f"M{m}: Δ={self.zero_offsets[m]}")

        print("[Calibration Done]", " | ".join(calib_details))
        self.status_lbl.configure(
            text="تمت معايرة ومطابقة الذراعين بنجاح! يمكنك الآن تفعيل العزم والبدء.",
            text_color="#34d399"
        )

    def toggle_follower_torque(self):
        """التحكم اليدوي الكامل في تفعيل/تعطيل عزم التابع."""
        if not self.is_connected or not self.follower_bus:
            return
        
        self.follower_torque_enabled = not self.follower_torque_enabled
        self.follower_bus.set_torque_all(self.motor_ids, enable=self.follower_torque_enabled)

        if self.follower_torque_enabled:
            self.torque_btn.configure(text="🔒 تعطيل عزم التابع (Torque OFF)", fg_color="#16a34a")
            self.status_lbl.configure(text="تم تفعيل عزم الـ Follower بنجاح (جاهز للحركة)", text_color="#34d399")
        else:
            self.torque_btn.configure(text="⚡ تفعيل عزم التابع (Torque ON)", fg_color="#d97706")
            self.status_lbl.configure(text="تم فصل عزم الـ Follower (حر الحركة باليد)", text_color="#e2e8f0")

    def toggle_teleop(self):
        if not self.teleop_active:
            # إذا لم يكن العزم مفعلاً، نقوم بتفعيله تلقائياً عند بدء التحكم
            if not self.follower_torque_enabled and self.follower_bus:
                self.toggle_follower_torque()
            self.teleop_active = True
            self.teleop_btn.configure(text="⏹ إيقاف التحكم (Stop Teleop)", fg_color="#dc2626")
        else:
            self.teleop_active = False
            self.teleop_btn.configure(text="▶ بدء التحكم (Start Teleop)", fg_color="#16a34a")

    def emergency_stop(self):
        """زر الطوارئ: فصل العزم فوراً عن الفولوور لإيقاف الحركة."""
        self.teleop_active = False
        self.follower_torque_enabled = False
        if self.follower_bus and self.follower_bus.is_open:
            self.follower_bus.set_torque_all(self.motor_ids, enable=False)
        self.teleop_btn.configure(text="▶ بدء التحكم (Start Teleop)", fg_color="#16a34a")
        self.torque_btn.configure(text="⚡ تفعيل عزم التابع (Torque ON)", fg_color="#d97706")
        self.status_lbl.configure(text="🚨 E-STOP: تم فصل العزم بالكامل!", text_color="#ef4444")

    def _toggle_dir(self, jid: int):
        cur = self.directions.get(jid, 1)
        new_d = -1 if cur == 1 else 1
        self.directions[jid] = new_d
        self.joint_widgets[jid - 1]["dir_btn"].configure(text=f"اتجاه ({'+1' if new_d == 1 else '-1'})")

    def _ping_active_bus(self):
        target = self.follower_bus if self.inspect_arm_var.get() == "Follower Arm" else self.leader_bus
        if not target or not target.is_open:
            self.tel_info_lbl.configure(text="الذراع المحدد غير متصل حالياً", text_color="#ef4444")
            return
        online = sum(1 for m in self.motor_ids if target.ping(m))
        self.tel_info_lbl.configure(text=f"تم الفحص: {online}/6 مواتير متصلة وتستجيب!", text_color="#34d399")

    # =========================================================
    # حلقة التحكم الفعلي اللحظية (30..40 Hz)
    # =========================================================
    def _start_control_loop(self):
        threading.Thread(target=self._hardware_loop, daemon=True).start()
        self._refresh_gui()

    def _hardware_loop(self):
        last_t = time.perf_counter()
        while not self.stop_requested:
            t0 = time.perf_counter()

            if self.is_connected and self.leader_bus and self.follower_bus:
                # 1. قراءة مواضع ذراع القائد الحقيقية
                targets = {}
                for m in self.motor_ids:
                    raw_pos = self.leader_bus.telemetry[m].position
                    self.leader_positions[m] = raw_pos

                    # معادلة التتبع الدقيقة بناءً على المعايرة اللحظية:
                    # Target = Leader_pos * Dir + Offset
                    # بحيث لو وضعية المعايرة Leader كانت L0 و Follower كانت F0
                    # فإن Offset = F0 - L0
                    # وعند حركة الـ Leader إلى L1: Target = F0 + (L1 - L0) * Dir
                    offset = self.zero_offsets.get(m, 0)
                    dir_val = self.directions.get(m, 1)

                    if dir_val == 1:
                        target_val = raw_pos + offset
                    else:
                        # في حالة عكس الاتجاه حول نقطة البداية
                        # نحسب الفرق عن نقطة المعايرة ونعكسه
                        calib_leader = self.follower_bus.telemetry[m].position - offset if offset else raw_pos
                        target_val = (self.follower_bus.telemetry[m].position if not offset else (calib_leader + offset)) - (raw_pos - calib_leader)

                    targets[m] = max(0, min(4095, int(target_val)))

                # 2. إرسال الأوامر بالـ Sync Write (0x83) للفولوور فقط عند تفعيل التليوب وتفعيل العزم
                if self.teleop_active and self.follower_torque_enabled:
                    self.follower_bus.sync_write_positions(targets)

                # قراءة مواقع الفولوور
                for m in self.motor_ids:
                    self.follower_positions[m] = self.follower_bus.telemetry[m].position

            # حساب تردد الحلقة الفعلي
            dt = time.perf_counter() - last_t
            last_t = time.perf_counter()
            if dt > 0:
                self.loop_hz = 0.9 * self.loop_hz + 0.1 * (1.0 / dt)

            elapsed = time.perf_counter() - t0
            time.sleep(max(0.001, (1.0 / 35.0) - elapsed))

    def _refresh_gui(self):
        # تحديث شريط الحالة
        if self.is_connected:
            mode = "🔴 TELEOP ACTIVE" if self.teleop_active else "🟢 READY"
            self.status_lbl.configure(text=f"Hardware: CONNECTED | Loop: {self.loop_hz:4.1f} Hz | Mode: {mode}")

        # تحديث شريط التبويب الأول (المواقع)
        for i, m in enumerate(self.motor_ids):
            w = self.joint_widgets[i]
            l_val = self.leader_positions.get(m, 0)
            f_val = self.follower_positions.get(m, 0)
            w["leader_lbl"].configure(text=f"L: {l_val:4d}")
            w["bar"].set(l_val / 4095.0 if l_val else 0.5)
            w["foll_lbl"].configure(text=f"F: {f_val:4d}")

        # تحديث جدول التبويب الثاني (البيانات الحية)
        target_bus = self.follower_bus if self.inspect_arm_var.get() == "Follower Arm" else self.leader_bus
        if target_bus and target_bus.is_open:
            for i, m in enumerate(self.motor_ids):
                tel = target_bus.telemetry[m]
                row = self.tel_rows[i]
                if tel.online:
                    row["stat"].configure(text="ONLINE", text_color="#34d399")
                    row["pos"].configure(text=f"{tel.position:4d} ({tel.angle_deg:5.1f}°)")
                    row["bar"].set(tel.position / 4095.0)
                    row["load"].configure(text=f"{tel.load_pct:+6.1f} %")
                    row["cur"].configure(text=f"{tel.current_ma:6.1f} mA")
                    row["volt"].configure(text=f"{tel.voltage_v:4.1f} V")
                    row["temp"].configure(text=f"{tel.temperature_c:2d} °C")
                else:
                    row["stat"].configure(text="OFFLINE", text_color="#f87171")

        self.after(50, self._refresh_gui)

    def on_close(self):
        self.stop_requested = True
        self.emergency_stop()
        if self.leader_bus: self.leader_bus.close()
        if self.follower_bus: self.follower_bus.close()
        self.destroy()


if __name__ == "__main__":
    app = SimpleArmStudio()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
