# 📘 سجل توثيق وتعديلات مشروع Robo_I Studio V7
> **ملاحظة إلزامية للأداة والمطور:** هذا الملف هو المرجع الأساسي والدائم لتاريخ المشروع. يجب تحديث هذا الملف عند كل تعديل أو ميزة جديدة تتم إضافتها.

---

## 📌 ملخص ما تم إنجازه مسبقاً (Project Overview & History)

1. **المرحلة الأولى: اختبار الاتصال والبروتوكول (Feetech STS3215 Protocol):**
   - بناء مكتبة `FeetechBus` للتعامل مع بروتوكول سيرفوهات Feetech STS3215 بسرعة `1,000,000 Baud`.
   - استخدام حزم الاتصال: `[0xFF, 0xFF, ID, Length, Instruction, Params..., Checksum]`.
   - دعم قراءة الموقع (`0x38`)، الحمل والعزم (`0x3A`)، التيار بالمللي أمبير (`0x45`)، الجهد (`0x3E`)، والحرارة (`0x3F`).
   - دعم أوامر `Sync Write (0x83)` لتحريك المواتير بشكل متزامن دون أي تأخير.

2. **المرحلة الثانية: اكتشاف المنافذ والعتاد الحقيقي:**
   - فحص الجهاز واكتشاف محولات `CH343` المتصلة فعلياً على المنفذين `COM42` و `COM43` بالإضافة إلى `ESP32-C3` على `COM41`.
   - إزالة أي محاكاة وهمية (Mock) وتأكيد اتصال المواتير الحقيقية الـ 6 لكل ذراع.

3. **المرحلة الثالثة: حل مشكلة العزم والمعايرة النسبية:**
   - **فصل العزم التلقائي عند الاتصال (`Torque OFF` للذراعين):** أصبح الاتصال يحرر الذراعين بالكامل لتتمكن من تحريكهما باليد بحرية وأمان وضبطهما على نفس الوضعية الفيزيائية.
   - **المعايرة النسبية الدقيقة (`Calibrate Zero`):** حساب وحفظ نقطة الصفر `home_12bit` للـ Leader ولكل أذرع الـ Follower المتصلة في ضغطة واحدة:
     $$\text{Offset}_i = \text{Position}(\text{Follower}_i) - \text{Position}(\text{Leader}_i)$$
   - إضافة زر تحكم يدوي مستقل لتفعيل العزم (`Torque ON/OFF`).

4. **المرحلة الرابعة: تشخيص وحل مشكلة الرعشة والتهنيج في حركة السيرفوهات:**
   - تطبيق فلتر تنعيم فوري (Exponential Moving Average Filter - EMA) مع حد خطوة أمان (`45 ticks/cycle`):
     $$Target_{\text{smoothed}} = (\alpha \times Target_{\text{raw}}) + ((1 - \alpha) \times Target_{\text{prev}})$$
   - إضافة عتبة حركة ميتة (Deadband) وضبط مسجلات التسارع الداخلي (`Acc = 40`) والسرعة (`Profile Speed/Acc`) عبر دالة `set_profile`.

5. **المرحلة الخامسة: ذراع القيادة المغناطيسي `ESP32-C3 + AS5600` (`COM41`) وتشخيص المغناطيس:**
   - قراءة البث السريع `S:s0,s1,s2,s3,s4,s5\n` بمعدل `~100 Hz` مع تتبع مستمر للزوايا بلا حدود (`Continuous 12-bit Unwrapped`) وفلتر `OneEuroFilter`.
   - قراءة سطر تشخيص المغناطيس `M:st0:agc0,...\n` وعرض حالة المغناطيس بالعربية بجانب كل مفصل (`ممتازة (مظبوط)`، `محتاج يتقرب شوية`، `بعيد جداً`، `قريب زيادة`، `غير متصل / مفيش مغناطيس`).
   - مسح حدود الـ Follower (`Min/Max`) وكتابتها مباشرة في `EEPROM` المواتير (`0x09..0x0C`) أو فتح النطاق الكامل (`0..4095`).

---

## 🕒 سجل التعديلات المحدث (Changelog)

### [تحديث الإصدار السابع: 2026-11-27 — الترقية إلى `Robo_I_Studio_V7`]
- **دمج الأساس العتادي الكامل من `V6` مع منظومة `LeRobot` ومشغل التيرمنال التلقائي من `V5`:**
  1. **الحفاظ الكامل (100%) على محرك العتاد والواجهة من `V6`:**
     - التصميم الفحمي المحايد والهادئ (`Charcoal / Zinc Theme`) والشريط العلوي الدائم (`Connect All`, `Start/Stop Teleop`, `E-STOP`, ومؤشر التردد `Hz`).
     - مكتبة `core/feetech_bus.py` (`1,000,000 Baud`، `Torque OFF` عند الاتصال، المعايرة النسبية بضغطة واحدة `Calibrate Zero`، تنعيم `EMA`، مسح حدود `Min/Max` وكتابتها في `EEPROM`، وفتح النطاق الكامل `0..4095`).
     - دعم ذراع القائد `ESP32-C3 + AS5600` (`core/sources.py` على `COM41` افتراضياً، فك التفاف الـ 12-بت المستمر، فلتر `1€` التكيفي، وتشخيص حالة المغناطيس بالعربية).
     - تبويب **`🔧 مبرمج السيرفوهات (ID Programmer)`** (`core/servo_programmer.py` لفحص الناقل، فك قفل `0x37`، كتابة المعرف `0x05`، إعادة القفل والتحقق).
     - تبويب **`🔌 فيرموير ESP32 (COM41)`** (`firmware/esp32_as5600_leader/main.cpp` لتعديل وحفظ ورفع الكود عبر PlatformIO مع فصل وإعادة توصيل `COM41` تلقائياً).
  2. **إزالة كود الذكاء الاصطناعي المخصص التجريبي الذي أُضيف في `V6`:**
     - حذف تبويب `Dual-Cam AI` بالكامل.
     - إزالة الملفات غير المستخدمة: `ai/policy.py`، `ai/trainer.py`، `core/vision.py` (تتبع HSV/YOLO المخصص)، و `core/recorder.py` (مسجل `.npz` المخصص) للحفاظ على خفة ونظافة `Robo_I_Studio_V7`.
  3. **استعادة ودمج تبويب `🤖 LeRobot (Calibrate / Record / Train / Eval)` ومشغل التيرمنال التلقائي من `V5` (`core/lerobot_runner.py` و `core/train_act_wrapper.py`):**
     - **معايرة LeRobot الرسمية (`lerobot-calibrate`):** أزرار معايرة `Follower` و `Leader` في نافذة تيرمنال تفاعلية باستخدام المنافذ والمعرفات المختارة.
     - **التحكم الحي وتسجيل الداتاسيت (`lerobot-teleoperate` & `lerobot-record`):** ضبط منافذ الـ COM، نوع الذراع (`so101_follower` / `so101_leader`)، أرقام الكاميرات (`Top` و `Wrist`)، الدقة، الـ `FPS`، صيغة `MJPG`، اسم المستودع (`repo_id`)، وصف المهمة (`single_task`)، وعدد وأزمنة الحلقات.
     - **التدريب المحلي وحزم السحابة (`lerobot-train`):** دعم سياسات `act` و `diffusion` مع تفعيل `TF32` وإيقاف `AMP` لمنع أخطاء `NaN`، وأزرار إعدادات سريعة (`Fast` / `Balanced` / `High` / `حساب تلقائي`)، بالإضافة إلى ضغط الداتاسيت في ملف `ZIP` للتدريب السحابي واستيراد الموديلات المدربة.
     - **التشغيل الذاتي للموديل (`lerobot-rollout`):** اختيار الـ Checkpoint، جهاز التشغيل (`cuda` / `cpu`)، ومعامل التنعيم (`interpolation_multiplier`).
     - **مشغل التيرمنال التفاعلي التلقائي (Automatic Interactive Terminal Launcher):** فتح نافذة تيرمنال حقيقية (PowerShell / CMD) تلقائياً عند الضغط على أي زر لتنفيذ أمر `lerobot` مع دعم كامل للإدخال التفاعلي والاختصارات (`Enter` / `Space` / `Ctrl+C`).
     - **التسليم الآمن للمنافذ والكاميرات (Safe Port & Camera Handoff):** فصل أي اتصال سيريال نشط في الواجهة (`FeetechBus` أو `ESP32`) تلقائياً قبل إطلاق أي أمر `LeRobot` في التيرمنال لمنع تعارض المنافذ (`PermissionError / Port Busy`) مع إظهار تنبيه واضح في الواجهة.
  4. **بناء وتثبيت إضافة `lerobot_teleoperator_esp32_leader` الرسمية لدعم `ESP32-C3 + AS5600` (`COM41`) داخل أوامر `LeRobot CLI`:**
     - حل مشكلة `SerialMotorsBus motor check failed on port 'COM41'` التي كانت تحدث لأن `--teleop.type=so101_leader` يبحث عن مواتير Feetech STS3215 بسرعة `1,000,000 Baud` بينما `COM41` هو ذراع الإنكودرز المغناطيسية `ESP32-C3 + AS5600` بسرعة `115,200 Baud`.
     - تسجيل النوع الجديد `--teleop.type=esp32_as5600_leader` كإضافة `LeRobot` رسمية (`lerobot_teleoperator_esp32_leader`) تعمل مباشرة مع `lerobot-calibrate`، و `lerobot-teleoperate`، و `lerobot-record`.
     - ضبط تبويب `LeRobot` في `Robo_I_Studio_V7.py` ليختار تلقائياً `esp32_as5600_leader` على `COM41` و `so101_follower` على `COM42`.
  5. **إضافة ملف التشغيل والتثبيت التلقائي بنقرة واحدة (`start_v7.bat`):**
     - إنشاء [`start_v7.bat`](file:///d:/projekt/ARM/Robo_I_Studio_V7/start_v7.bat) لتهيئة البيئة الافتراضية `.venv` تلقائياً، وفحص كرت الشاشة (CUDA/CPU)، وتثبيت جميع المكتبات المطلوبة (`requirements.txt`، و `PyTorch`، و `lerobot[feetech]`، وإضافة `lerobot_teleoperator_esp32_leader`) في أول تشغيل ثم تشغيل `Robo_I_Studio_V7.py` مباشرة.
  6. **إضافة أداة فحص واختبار الكاميرات الحية في تبويب `LeRobot` (`_lr_scan_cameras`, `_lr_test_top_camera`, `_lr_test_wrist_camera`, `_lr_test_both_cameras`):**
     - فحص الكاميرات المتاحة (`0..4`) وعرض معاينة فورية لكل من `Top Cam` و `Wrist Cam` جنباً إلى جنب مع تحرير الكاميرا فوراً (`cap.release()`) حتى لا تتعارض مع `lerobot-record` أو `lerobot-rollout`.
