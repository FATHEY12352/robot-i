# -*- coding: utf-8 -*-
r"""
FLAGSHIP DIRECTOR PRESENTATION BUILDER — ARABIC 1-TO-1 MIRROR (Robo I & RoboStudio V9)
Exact 13-slide Arabic RTL translation matching Robo_I_Director_V9_Showcase_RU.pdf slide-for-slide
so the user can review every detail and request any edits before presenting to the Institute Director.

Outputs:
  - D:\projekt\ARM\DOS\Robo_I_Director_V9_Showcase_AR.html
  - D:\projekt\ARM\DOS\Robo_I_Director_V9_Showcase_AR.pdf
"""

import base64
import subprocess
from pathlib import Path
import pymupdf

DOS_DIR = Path(r"D:\projekt\ARM\DOS")
IMG_DIR = DOS_DIR / "images_authentic"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

OUT_HTML = DOS_DIR / "Robo_I_Director_V9_Showcase_AR.html"
OUT_PDF = DOS_DIR / "Robo_I_Director_V9_Showcase_AR.pdf"


def b64(name: str) -> str:
    p = IMG_DIR / name
    return f"data:image/png;base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"


def ltr(s: str) -> str:
    return f'<span class="ltr" dir="ltr">{s}</span>'


def motor_6layer_visual_ar() -> str:
    """Pure geometric SVG on left + crisp HTML Arabic RTL cards on right (zero SVG BiDi issues)."""
    return f"""
    <div style="display:grid; grid-template-columns: 0.92fr 1.08fr; gap:8px; height:100%; background:#060c1a; border:1px solid rgba(56,189,248,0.35); border-radius:9px; padding:8px; align-items:center;">
      <svg viewBox="0 0 230 390" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" style="display:block; direction:ltr;">
        <defs>
          <pattern id="g4ar" width="20" height="20" patternUnits="userSpaceOnUse">
            <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(56,189,248,0.08)" stroke-width="1"/>
          </pattern>
          <linearGradient id="stAr" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#64748b"/>
            <stop offset="50%" stop-color="#f1f5f9"/>
            <stop offset="100%" stop-color="#475569"/>
          </linearGradient>
          <linearGradient id="mgAr" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#0284c7"/>
            <stop offset="50%" stop-color="#38bdf8"/>
            <stop offset="100%" stop-color="#6366f1"/>
          </linearGradient>
        </defs>
        <rect width="230" height="390" fill="url(#g4ar)" rx="6"/>
        <line x1="115" y1="12" x2="115" y2="378" stroke="#38bdf8" stroke-width="1.3" stroke-dasharray="5,4" opacity="0.65"/>

        <!-- L1 -->
        <path d="M40 24 L190 24 L202 36 L202 58 L184 58 L184 42 L46 42 L46 58 L28 58 L28 36 Z" fill="#334155" stroke="#94a3b8" stroke-width="1.3"/>
        <text x="115" y="18" fill="#7dd3fc" font-size="9" font-weight="700" text-anchor="middle">L1</text>

        <!-- L2 -->
        <rect x="65" y="74" width="100" height="38" rx="5" fill="#1e293b" stroke="#38bdf8" stroke-width="1.6"/>
        <rect x="78" y="82" width="74" height="22" rx="3" fill="#0284c7" opacity="0.35"/>
        <text x="115" y="97" fill="#e0f2fe" font-size="9.5" font-weight="700" text-anchor="middle">L2: STS3215</text>

        <!-- L3 -->
        <ellipse cx="115" cy="142" rx="56" ry="11" fill="#475569" stroke="#cbd5e1" stroke-width="1.3"/>
        <text x="115" y="129" fill="#7dd3fc" font-size="9" font-weight="700" text-anchor="middle">L3</text>

        <!-- L4 -->
        <rect x="73" y="176" width="84" height="24" rx="3" fill="#334155" stroke="#94a3b8" stroke-width="1.3"/>
        <circle cx="87" cy="188" r="7" fill="url(#stAr)"/>
        <circle cx="143" cy="188" r="7" fill="url(#stAr)"/>
        <rect x="99" y="172" width="32" height="32" rx="3" fill="url(#stAr)"/>
        <text x="115" y="168" fill="#7dd3fc" font-size="9" font-weight="700" text-anchor="middle">L4</text>

        <!-- L5 -->
        <rect x="83" y="232" width="64" height="20" rx="4" fill="url(#mgAr)" stroke="#bae6fd" stroke-width="1.5"/>
        <text x="96" y="246" fill="#082f49" font-size="10" font-weight="900">N</text>
        <text x="128" y="246" fill="#082f49" font-size="10" font-weight="900">S</text>
        <path d="M89 256 Q115 278 141 256" fill="none" stroke="#38bdf8" stroke-width="1.4" stroke-dasharray="3,2"/>
        <text x="115" y="226" fill="#7dd3fc" font-size="9" font-weight="700" text-anchor="middle">L5</text>

        <!-- L6 -->
        <circle cx="115" cy="322" r="34" fill="#065f46" stroke="#34d399" stroke-width="1.8"/>
        <rect x="101" y="308" width="28" height="28" rx="3" fill="#0f172a" stroke="#34d399" stroke-width="1.2"/>
        <text x="115" y="325" fill="#34d399" font-size="8.5" font-weight="800" text-anchor="middle">AS5600</text>
        <text x="115" y="374" fill="#6ee7b7" font-size="9" font-weight="700" text-anchor="middle">L6: 12-bit (4096)</text>
      </svg>

      <div style="display:flex; flex-direction:column; gap:6px; justify-content:space-between; height:100%;">
        <div style="font-size:8.6pt; font-weight:800; color:#38bdf8; border-bottom:1px solid rgba(56,189,248,0.25); padding-bottom:3px;">
          التشريح التفكيكي للمفصل والمحرك (6 طبقات)
        </div>
        <div class="layer-pill"><strong>{ltr("L1.")} الغلاف الميكانيكي:</strong> مطبوع بخامة {ltr("PETG / CF-PETG")}</div>
        <div class="layer-pill"><strong>{ltr("L2.")} وحدة المحرك:</strong> سيرفو بعزم {ltr("30 кг·см (1 Мбод)")}</div>
        <div class="layer-pill"><strong>{ltr("L3.")} صندوق التروس:</strong> تروس معدنية عالية التحمل</div>
        <div class="layer-pill"><strong>{ltr("L4.")} محور الدوران والـ Bearing:</strong> رولمان بلي شعاعي دقيق</div>
        <div class="layer-pill"><strong>{ltr("L5.")} المغناطيس القطبي ({ltr("N/S")}):</strong> قياس بدون تلامس أو احتكاك</div>
        <div class="layer-pill" style="border-color:#10b981; background:rgba(6,95,70,0.25);">
          <strong style="color:#6ee7b7;">{ltr("L6.")} بوردة الإنكودر {ltr("AS5600")}:</strong> دقة {ltr("12-bit")} ({ltr("4096")} خطوة / {ltr("0.088°")})
        </div>
      </div>
    </div>
    """


def cloud_pipeline_ar() -> str:
    return f"""
    <div class="pipe-4">
      <div class="pipe-box" style="border-color:#38bdf8;">
        <div class="pipe-t" style="color:#38bdf8;">1. الطالب أو الجامعة عن بُعد</div>
        <div class="pipe-sub">من روسيا أو أي دولة في العالم</div>
        <ul>
          <li>يكتب الكود بـ {ltr("Python / ROS")}</li>
          <li>يدرب نموذج AI في المحاكاة</li>
          <li>يحجز فترة تشغيل أونلاين</li>
        </ul>
        <div class="pipe-f" style="color:#7dd3fc;">بدون شراء روبوتات غالية</div>
      </div>
      <div class="pipe-arr">◀</div>
      <div class="pipe-box" style="border-color:#818cf8;">
        <div class="pipe-t" style="color:#a5b4fc;">2. بوابة الويب وصندوق الأمان</div>
        <div class="pipe-sub">منصة {ltr("RoboStudio Cloud")}</div>
        <ul>
          <li>فحص حدود الزوايا والأمان</li>
          <li>مراقبة حدود {ltr("EEPROM")}</li>
          <li>جدولة المهام وجسر {ltr("ROS")}</li>
        </ul>
        <div class="pipe-f" style="color:#c7d2fe;">تنفيذ آمن للكود عن بُعد</div>
      </div>
      <div class="pipe-arr">◀</div>
      <div class="pipe-box" style="border-color:#10b981;">
        <div class="pipe-t" style="color:#34d399;">3. كلستر المعمل الفعلي</div>
        <div class="pipe-sub">{ltr("Dual Raspberry Pi + Robo I")}</div>
        <ul>
          <li>تشغيل {ltr("ROS / ACT")} على ذراع حقيقية في {ltr("МИСИС")}</li>
          <li>فيزياء وإضاءة وضوضاء حقيقية</li>
        </ul>
        <div class="pipe-f" style="color:#6ee7b7;">صفر فجوة {ltr("Sim-to-Real")}!</div>
      </div>
      <div class="pipe-arr">◀</div>
      <div class="pipe-box" style="border-color:#f59e0b;">
        <div class="pipe-t" style="color:#fbbf24;">4. الفيديو والبيانات الحية</div>
        <div class="pipe-sub">بث فوري بسرعة {ltr("30 FPS")}</div>
        <ul>
          <li>بث حي من كاميرا {ltr("Top + Wrist")}</li>
          <li>رسوم التيار والإنكودرز لحظياً</li>
          <li>تحميل الداتاسيت والتقرير</li>
        </ul>
        <div class="pipe-f" style="color:#fde68a;">{ltr("МИСИС")} مركز عالمي للـ {ltr("Physical AI")}</div>
      </div>
    </div>
    """


def retrofit_pipeline_ar() -> str:
    return f"""
    <div class="pipe-4">
      <div class="pipe-box" style="border-color:#64748b; background:rgba(30,41,59,0.75);">
        <div class="pipe-t" style="color:#cbd5e1;">قبل: ماكينة قديمة في المصنع</div>
        <ul>
          <li>تحكم يدوي أو حركة ثابتة "غبية" بدون رؤية أو تكيف</li>
          <li>أي إزاحة للقطعة = توقف أو هالك</li>
        </ul>
        <div class="pipe-f" style="color:#fca5a5;">استبدالها بروبوت جديد: {ltr("1.5–2+ млн ₽")}</div>
      </div>
      <div class="pipe-arr">◀</div>
      <div class="pipe-box" style="border-color:#38bdf8; background:rgba(14,116,144,0.22);">
        <div class="pipe-t" style="color:#38bdf8;">طقم تحديث {ltr("Robo I Retrofit")}</div>
        <ul>
          <li>1. بوردتنا المطورة {ltr("V4 (ESP32-S3 / CAN)")}</li>
          <li>2. إنكودرز {ltr("AS5600")} على محاور الآلة</li>
          <li>3. 2–3 كاميرات رؤية ({ltr("Top + Wrist")})</li>
        </ul>
        <div class="pipe-f" style="color:#7dd3fc;">تركيب مباشر بدون تغيير الميكانيكا!</div>
      </div>
      <div class="pipe-arr">◀</div>
      <div class="pipe-box" style="border-color:#818cf8; background:rgba(67,56,202,0.22);">
        <div class="pipe-t" style="color:#a5b4fc;">تدريب «بالعرض» 15–30 دقيقة</div>
        <ul>
          <li>العامل بدون أي برمجة يوجّه المهمة 30–50 مرة</li>
          <li>تدريب محلي لـ {ltr("ACT")} في {ltr("RoboStudio")}</li>
        </ul>
        <div class="pipe-f" style="color:#c7d2fe;">ذاتي 100% بدون إنترنت أو سحابة</div>
      </div>
      <div class="pipe-arr">◀</div>
      <div class="pipe-box" style="border-color:#10b981; background:rgba(6,95,70,0.28);">
        <div class="pipe-t" style="color:#34d399;">بعد: خلية ذكاء اصطناعي</div>
        <ul>
          <li>تكتشف مكان القطعة بالكاميرات تلقائياً</li>
          <li>إعادة ضبط لمهمة جديدة في 30 دقيقة</li>
        </ul>
        <div class="pipe-f" style="color:#6ee7b7;">توفير أكثر من {ltr("85%")} من التكلفة!</div>
      </div>
    </div>
    """


def build_html() -> str:
    img_hero = b64("01_real_arm_hero_v3.png")
    img_exp = b64("Robo_I_Arm_3D_Exploded_Clean.png")
    img_enc = b64("03_leader_encoder_macro.png")
    img_pcb = b64("04_power_pcb_architecture.png")
    img_bench = b64("05_leader_follower_3cams.png")
    img_top = b64("real_cam_top_cube.png")
    img_wrist = b64("real_cam_wrist.png")
    img_front = b64("real_cam_front.png")
    img_v9_main = b64("v9_ui_main.png")
    img_v9_pi = b64("v9_ui_pi_cluster.png")
    img_lerobot = b64("06_studio_v72_lerobot_tab.png")
    img_retrofit = b64("v9_industrial_retrofit_diagram.png")
    img_cloud = b64("v9_remote_cloud_lab.png")

    def hdr(num, cat, title, sub=""):
        sub_html = f'<div class="s-sub">{sub}</div>' if sub else ""
        return f"""
        <div class="s-hdr">
          <div>
            <div class="s-cat">{cat}</div>
            <div class="s-title">{title}</div>
            {sub_html}
          </div>
          <div class="s-num">شريحة {ltr(f"{num:02d} / 13")}</div>
        </div>"""

    def ftr():
        return f"""
        <div class="s-ftr">
          <span>جامعة {ltr("НИТУ МИСИС")} (معهد علوم الحاسب، قسم {ltr("ИКТ")}) • منصة «{ltr("Robo I")}» و {ltr("RoboStudio V9")}</span>
          <span>عوض فتحي عبد المنعم محمد أحمد • {ltr("2026–2027")}</span>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<title>Robo I &amp; RoboStudio V9 — نسخة المراجعة العربية لرئيس المعهد</title>
<style>
  @page {{
    size: 297mm 167mm;
    margin: 0;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'Segoe UI', 'Tahoma', 'Arial', sans-serif;
    background: #060c1a;
    color: #f8fafc;
    direction: rtl;
  }}
  .ltr {{
    direction: ltr;
    unicode-bidi: isolate;
    display: inline-block;
  }}
  .slide {{
    width: 297mm;
    height: 167mm;
    page-break-after: always;
    padding: 11mm 14mm 9mm 14mm;
    background: radial-gradient(circle at 15% 15%, rgba(14,165,233,0.12), transparent 45%),
                linear-gradient(135deg, #060c1a 0%, #0b162d 55%, #071022 100%);
    position: relative;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    overflow: hidden;
  }}
  .slide:last-child {{ page-break-after: auto; }}
  .slide::before {{
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3.5px;
    background: linear-gradient(90deg, #38bdf8, #3b82f6, #10b981);
  }}

  .s-hdr {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    border-bottom: 1px solid rgba(148,163,184,0.2);
    padding-bottom: 6px;
    margin-bottom: 8px;
  }}
  .s-cat {{
    font-size: 8.5pt;
    font-weight: 800;
    color: #38bdf8;
  }}
  .s-title {{
    font-size: 18pt;
    font-weight: 800;
    color: #ffffff;
    line-height: 1.18;
    margin-top: 2px;
  }}
  .s-sub {{
    font-size: 9.5pt;
    color: #94a3b8;
    margin-top: 2px;
  }}
  .s-num {{
    font-size: 9pt;
    font-weight: 700;
    color: #94a3b8;
    background: rgba(15,23,42,0.8);
    border: 1px solid rgba(56,189,248,0.3);
    padding: 4px 9px;
    border-radius: 6px;
    white-space: nowrap;
  }}

  .s-body {{
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 0;
  }}
  .s-ftr {{
    display: flex;
    justify-content: space-between;
    border-top: 1px solid rgba(148,163,184,0.16);
    padding-top: 5px;
    margin-top: 6px;
    font-size: 8pt;
    color: #64748b;
  }}

  .g2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
  .g2-wide {{ display: grid; grid-template-columns: 1.12fr 0.88fr; gap: 14px; }}
  .g2-img {{ display: grid; grid-template-columns: 0.92fr 1.08fr; gap: 14px; }}
  .g3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; }}
  .g4 {{ display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 10px; }}

  .card {{
    background: rgba(15, 23, 42, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 9px;
    padding: 9px 12px;
  }}
  .card-cyan {{
    background: rgba(14, 165, 233, 0.10);
    border-color: rgba(56, 189, 248, 0.50);
  }}
  .card-green {{
    background: rgba(16, 185, 129, 0.10);
    border-color: rgba(52, 211, 153, 0.45);
  }}
  .card-amber {{
    background: rgba(245, 158, 11, 0.10);
    border-color: rgba(251, 191, 36, 0.45);
  }}
  .c-title {{
    font-size: 10.6pt;
    font-weight: 700;
    color: #f8fafc;
    margin-bottom: 5px;
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  .badge {{
    font-size: 7.4pt;
    font-weight: 800;
    padding: 2px 7px;
    border-radius: 4px;
    background: #0284c7;
    color: #ffffff;
    white-space: nowrap;
    flex-shrink: 0;
  }}
  .badge-g {{ background: #059669; }}
  .badge-a {{ background: #d97706; }}
  .badge-p {{ background: #6366f1; }}

  p, li {{
    font-size: 9.0pt;
    line-height: 1.40;
    color: #cbd5e1;
  }}
  ul {{ margin-right: 15px; }}
  li {{ margin-bottom: 3.5px; }}
  strong {{ color: #ffffff; }}

  .banner {{
    background: linear-gradient(90deg, rgba(16,185,129,0.18), rgba(2,132,199,0.25));
    border: 1px solid rgba(56,189,248,0.45);
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 9.2pt;
    color: #e0f2fe;
    font-weight: 600;
  }}

  .img-box {{
    background: #040914;
    border: 1px solid rgba(56,189,248,0.35);
    border-radius: 9px;
    padding: 5px 6px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: space-between;
    overflow: hidden;
    position: relative;
  }}
  .img-box img {{
    width: 100%;
    flex: 1;
    min-height: 0;
    object-fit: contain;
    display: block;
    border-radius: 5px;
  }}
  .img-cap {{
    flex-shrink: 0;
    margin-top: 3px;
    padding-bottom: 1px;
    font-size: 7.8pt;
    line-height: 1.25;
    color: #94a3b8;
    text-align: center;
  }}

  .kpi {{
    text-align: center;
    padding: 9px 8px;
    border-radius: 8px;
    background: rgba(15,23,42,0.85);
    border: 1px solid rgba(56,189,248,0.28);
  }}
  .kpi-val {{
    font-size: 18.5pt;
    font-weight: 900;
    color: #38bdf8;
    line-height: 1.1;
  }}
  .kpi-lbl {{
    font-size: 8.2pt;
    color: #cbd5e1;
    margin-top: 3px;
  }}

  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8.6pt;
  }}
  th {{
    background: rgba(2,132,199,0.32);
    color: #e0f2fe;
    text-align: right;
    padding: 6px 8px;
    border-bottom: 1.5px solid #38bdf8;
  }}
  td {{
    padding: 5.5px 8px;
    border-bottom: 1px solid rgba(148,163,184,0.16);
    color: #cbd5e1;
    text-align: right;
  }}
  tr.hl td {{
    background: rgba(16,185,129,0.14);
    color: #ffffff;
    font-weight: 600;
  }}

  .callout-pill {{
    position: absolute;
    background: rgba(2, 132, 199, 0.94);
    color: #ffffff;
    font-size: 7.8pt;
    font-weight: 700;
    padding: 2.5px 8px;
    border-radius: 12px;
    border: 1px solid #bae6fd;
    box-shadow: 0 2px 6px rgba(0,0,0,0.65);
    white-space: nowrap;
  }}

  .layer-pill {{
    background: #0f172a;
    border: 1px solid rgba(56,189,248,0.45);
    border-radius: 6px;
    padding: 5.5px 8px;
    font-size: 8.3pt;
    color: #e2e8f0;
  }}

  /* 4-step pipeline RTL cards */
  .pipe-4 {{
    display: flex;
    align-items: stretch;
    gap: 6px;
    height: 33mm;
    flex-shrink: 0;
  }}
  .pipe-box {{
    flex: 1;
    background: rgba(15,23,42,0.92);
    border: 1.5px solid #38bdf8;
    border-radius: 8px;
    padding: 6px 8px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .pipe-t {{
    font-size: 8.8pt;
    font-weight: 800;
    text-align: center;
  }}
  .pipe-sub {{
    font-size: 7.9pt;
    font-weight: 600;
    color: #f1f5f9;
    text-align: center;
  }}
  .pipe-box ul {{
    margin-right: 13px;
  }}
  .pipe-box li {{
    font-size: 7.6pt;
    line-height: 1.25;
    color: #cbd5e1;
    margin-bottom: 1.5px;
  }}
  .pipe-f {{
    font-size: 7.7pt;
    font-weight: 700;
    text-align: center;
  }}
  .pipe-arr {{
    display: flex;
    align-items: center;
    font-size: 13pt;
    color: #38bdf8;
    font-weight: 900;
  }}
</style>
</head>
<body>

<!-- ==================== SLIDE 1: HERO COVER ==================== -->
<div class="slide">
  <div style="display:flex; justify-content:space-between; align-items:center;">
    <span class="badge" style="font-size:8.5pt; padding:4px 10px;">جامعة {ltr("НИТУ МИСИС")} • عرض تقديمي لمدير المعهد (نسخة المراجعة العربية)</span>
    <span style="font-size:8.5pt; color:#7dd3fc; font-weight:700;">{ltr("TRL / УГТ 3–4  •  ROBO I + ROBOSTUDIO V9")}</span>
  </div>

  <div class="g2-img" style="align-items:center; flex:1; margin:8px 0;">
    <div style="display:flex; flex-direction:column; gap:10px;">
      <div style="font-size:22pt; font-weight:900; line-height:1.18; color:#ffffff;">
        منصة <span style="color:#38bdf8;">{ltr("Robo I")}</span> و <span style="color:#34d399;">{ltr("RoboStudio V9")}</span>
      </div>
      <div style="font-size:11.6pt; font-weight:600; color:#e2e8f0; line-height:1.38;">
        ذراع روبوتية معيارية بـ 6 محاور، ومختبر سحابي للتحكم بالروبوتات الحقيقية عن بُعد، وتحديث آلات المصانع بالذكاء الاصطناعي
      </div>
      <div class="card card-cyan" style="padding:10px 12px;">
        <ul>
          <li><strong>للمعهد والجامعة:</strong> 10 محطات ذكاء اصطناعي حقيقية بسعر روبوت واحد + منصة أونلاين عالمية للتدريب على روبوتات فعلية ({ltr("ROS / Python / AI")}).</li>
          <li><strong>للمصانع:</strong> بوردة ووحدات <strong>{ltr("Smart Retrofit")}</strong> لتحويل الآلات اليدوية أو «المبرمجة بثبات» إلى خلايا ذكية توفر أكثر من {ltr("85%")}.</li>
          <li><strong>الجاهزية:</strong> نموذج فعلي عامل، بوردة {ltr("V4 (KiCad)")}، برنامج {ltr("RoboStudio V9")} بكلستر {ltr("Raspberry Pi")}، وخطابا اهتمام من شركات صناعية.</li>
        </ul>
      </div>
      <div style="font-size:8.8pt; color:#94a3b8; line-height:1.4;">
        <strong>المطور:</strong> عوض فتحي عبد المنعم محمد أحمد &nbsp;|&nbsp; الفرقة الرابعة، بكالوريوس، معهد علوم الحاسب (قسم {ltr("ИКТ")})
      </div>
    </div>

    <div class="img-box" style="height:112mm;">
      <img src="{img_hero}" alt="Robo I 3D Arm">
      <div class="img-cap">الذراع الروبوتية المعيارية {ltr("Robo I (6-DOF)")} بهيكل مطبوع ثلاثي الأبعاد وماسك ثنائي</div>
    </div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 2: 3 STRATEGIC PILLARS ==================== -->
<div class="slide">
  {hdr(2, "الرؤية الاستراتيجية", f"ثلاثة مستويات للقيمة لجامعة {ltr('НИТУ МИСИС')} والصناعة", f"كيف تجمع منصة {ltr('Robo I + RoboStudio V9')} بين معمل الجامعة، والتعليم العالمي أونلاين، وتطوير المصانع")}
  <div class="s-body">
    <div class="g3" style="flex:1; margin-bottom:8px;">
      <div class="card card-cyan" style="display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div class="c-title"><span class="badge">المستوى 1</span> معمل تعليمي داخل الجامعة</div>
          <p style="margin-bottom:6px;">يحل أزمة نقص الأجهزة الحقيقية: {ltr("90%")} من الطلاب يتعلمون على شاشات المحاكاة فقط بسبب غلاء الروبوتات ({ltr("0.5–2+ млн ₽")}).</p>
          <ul>
            <li><strong>{ltr("15–100 тыс. ₽")} للذراع الواحدة</strong> (حسب نوع وقوة المواتير) — أرخص بكثير من ذراع صناعية مغلقة واحدة.</li>
            <li><strong>شفافية هندسية كاملة:</strong> الطالب يدرس الـ {ltr("3D CAD")}، ولحام بوردة {ltr("V4 (KiCad)")}، وفيرموير {ltr("ESP32")}، والشبكات العصبية.</li>
            <li><strong>صيانة في 15 دقيقة:</strong> قطع الغيار تُطبع مباشرة داخل المعمل.</li>
          </ul>
        </div>
        <div style="font-size:8pt; color:#7dd3fc; font-weight:700; margin-top:6px;">✓ جاهز ويعمل حالياً ({ltr("УГТ 3–4")})</div>
      </div>

      <div class="card card-green" style="display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div class="c-title"><span class="badge badge-g">المستوى 2</span> معمل أونلاين عالمي ({ltr("Cloud Lab")})</div>
          <p style="margin-bottom:6px;"><strong>الانطلاق لخارج جدران المعمل:</strong> طلاب من جامعات أخرى في روسيا والعالم يتصلون بروبوتاتنا في {ltr("МИСИС")} أونلاين.</p>
          <ul>
            <li><strong>محاكاة على الهاردوير الحقيقي:</strong> كود {ltr("Python / ROS")} ونماذج الـ {ltr("AI")} تعمل فعلياً على الذراع عبر كلستر {ltr("Raspberry Pi")}.</li>
            <li><strong>فيزياء واقعية بدون فجوة {ltr("Sim-to-Real")}:</strong> إضاءة وضوضاء واحتكاك حقيقي مع بث حي بـ 3 كاميرات.</li>
            <li><strong>شراكات جامعية:</strong> حصص وصول مخصصة للجامعات التي لا تمتلك روبوتات.</li>
          </ul>
        </div>
        <div style="font-size:8pt; color:#6ee7b7; font-weight:700; margin-top:6px;">★ الأساس البرمجي مدمج بالفعل في {ltr("RoboStudio V9 (Dual-Pi)")}</div>
      </div>

      <div class="card card-amber" style="display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div class="c-title"><span class="badge badge-a">المستوى 3</span> تحديث ذكي للمصانع ({ltr("Retrofit")})</div>
          <p style="margin-bottom:6px;">تطوير الروبوتات والماكينات الموجودة بالفعل في المصانع والتي تعمل بتحكم يدوي أو «بغباء» وفق مسار ثابت.</p>
          <ul>
            <li><strong>طقم «بوردة + إنكودرز + كاميرات»:</strong> يركب على الذراع القديمة بدل شراء روبوت جديد.</li>
            <li><strong>تدريب «بالعرض» في 15–30 دقيقة:</strong> بدون إعادة كتابة أكواد {ltr("PLC")} أو مهندسي تكامل مكلفين.</li>
            <li><strong>توفير أكثر من {ltr("85%")}</strong> من الوقت وتكلفة أتمتة خطوط الإنتاج.</li>
          </ul>
        </div>
        <div style="font-size:8pt; color:#fde68a; font-weight:700; margin-top:6px;">★ قابل للتوسع لمختلف خطوط الإنتاج وأنواع المحركات</div>
      </div>
    </div>

    <div class="g4">
      <div class="kpi"><div class="kpi-val">{ltr("6–10×")}</div><div class="kpi-lbl">أوفر من الروبوتات المغلقة</div></div>
      <div class="kpi"><div class="kpi-val">45 دقيقة</div><div class="kpi-lbl">من المعايرة حتى تشغيل الذكاء الاصطناعي</div></div>
      <div class="kpi"><div class="kpi-val">{ltr("30 FPS")}</div><div class="kpi-lbl">مزامنة 3 كاميرات ({ltr("MJPG")})</div></div>
      <div class="kpi"><div class="kpi-val">{ltr("Dual-Pi")}</div><div class="kpi-lbl">كلستر تحكم عن بُعد في {ltr("V9")}</div></div>
    </div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 3: 6-DOF EXPLODED MECHANICS ==================== -->
<div class="slide">
  {hdr(3, "الأساس العتادي (Hardware)", f"الميكانيكا المفككة بـ 6 محاور {ltr('Robo I (Open Hardware)')}", "تصميم معياري شفاف بدون أجزاء مغلقة — بيئة مثالية لتعليم الهندسة والـ CAD")}
  <div class="s-body">
    <div class="g2-img" style="height:108mm;">
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="card">
          <div class="c-title"><span class="badge">{ltr("6 DOF")}</span> السلسلة الحركية الكاملة</div>
          <ul>
            <li><strong>{ltr("J1")} القاعدة ({ltr("360°")}):</strong> دوران كامل مع قاعدة تثبيت قوية للطاولة.</li>
            <li><strong>{ltr("J2")} الكتف + {ltr("J3")} الكوع:</strong> عزم دوران عالٍ ({ltr("30 кг·см, STS3215")}) لمد الذراع وحمل الأوزان.</li>
            <li><strong>{ltr("J4")} ميل المعصم + {ltr("J5")} دورانه:</strong> توجيه دقيق للأداة أو الماسك.</li>
            <li><strong>{ltr("J6")} الماسك + حامل {ltr("Wrist Cam")}:</strong> فكّان قابلان للتبديل مع قاعدة كاميرا المعصم.</li>
          </ul>
        </div>
        <div class="card card-cyan">
          <div class="c-title"><span class="badge">التصنيع</span> جاهز للطباعة 3D في المعمل</div>
          <ul>
            <li><strong>الخامة:</strong> {ltr("PETG / CF-PETG")} (مقوى بألياف الكربون) مع مسامير {ltr("M3")} قياسية.</li>
            <li><strong>13 قطعة {ltr("STL")}:</strong> الطالب يطبع القطع بنفسه ويفهم الأحمال الميكانيكية.</li>
            <li><strong>قابلية التكييف:</strong> يتعدل بسهولة للمسابقات أو التقاط قطع مصانع مختلفة.</li>
          </ul>
        </div>
      </div>
      <div class="img-box">
        <img src="{img_exp}" alt="Exploded CAD">
        <div class="img-cap">تجميع تفكيكي {ltr("3D")} حقيقي لملفات الـ {ltr("STL")} الفعلية للذراع: 6 مواتير والمفاصل الحاملة</div>
      </div>
    </div>
    <div class="banner">الأثر التعليمي والهندسي: الطلاب يدرسون التصميم الميكانيكي والكينماتيكا على آلة حقيقية قابلة للفك والتركيب.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 4: JOINT SENSING & 6 LAYERS ==================== -->
<div class="slide">
  {hdr(4, "الحساسات والدقة", f"التشريح الداخلي للمفصل والإنكودرز المغناطيسية {ltr('AS5600')}", f"كيف نحقق نعومة حركة بتردد {ltr('100 Гц')} بدون احتكاك أو تآكل أثناء تدريب الروبوت بالعرض")}
  <div class="s-body">
    <div class="g2" style="height:108mm;">
      <div style="height:108mm;">
        {motor_6layer_visual_ar()}
      </div>
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="img-box" style="height:64mm;">
          <img src="{img_enc}" alt="AS5600 Macro">
          <div class="img-cap">الإنكودر المغناطيسي اللا تلامسي {ltr("AS5600")} داخل مفصل ذراع القائد ({ltr("Leader")})</div>
        </div>
        <div class="card card-cyan" style="flex:1;">
          <div class="c-title"><span class="badge">الابتكار في {ltr("Leader")}</span> تغذية راجعة بلا خلوص (Backlash)</div>
          <ul>
            <li><strong>دقة 12-بت (4096 نبضة/دورة):</strong> دقة زاوية {ltr("0.088°")} بسرعة قراءة {ltr("100 Гц")} عبر {ltr("ESP32-C3")}.</li>
            <li><strong>مقاومة حركة تساوي صفراً ليد المشغل:</strong> ذراع القيادة خالية من التروس الثقيلة — حركة طبيعية ناعمة.</li>
            <li><strong>فلترة {ltr("OneEuro + EMA")}:</strong> تمتص اهتزاز اليد وتحدّ الخطوة ({ltr("≤45 ticks/cycle")}) لحماية المواتير.</li>
          </ul>
        </div>
      </div>
    </div>
    <div class="banner">تشخيص المغناطيس المدمج ({ltr("AGC")}) في {ltr("RoboStudio V9")} يرشد الطالب فوراً للمسافة المثالية عند تركيب المفصل.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 5: CUSTOM V4 PCB ==================== -->
<div class="slide">
  {hdr(5, "الإلكترونيات والدوائر", f"بوردة الطاقة والتحكم المطبوعة {ltr('V4')} (4 طبقات في {ltr('KiCad')})", "إلكترونيات مفتوحة ومصممة بالكامل: أساس لمعامل الجامعة وأساس لطقم تحديث المصانع")}
  <div class="s-body">
    <div class="g2-img" style="height:108mm;">
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="card">
          <div class="c-title"><span class="badge">دائرة القدرة</span> استقرار تحت أقصى حمل</div>
          <ul>
            <li><strong>محول طاقة {ltr("Buck 5V / 8A")}:</strong> يغذي المواتير الستة معاً بثبات تام بدون هبوط فولت لحظة الإمساك.</li>
            <li><strong>فلاتر {ltr("LC")} وتأريض نجمي:</strong> فصل أرضي القدرة عن الأرضي الرقمي يمنع تشويش الإشارات وانهيار البيانات.</li>
            <li><strong>حماية متكاملة:</strong> دايودات {ltr("TVS")}، وحماية من عكس القطبية والتيارات المرتدة عند التوقف.</li>
          </ul>
        </div>
        <div class="card card-green">
          <div class="c-title"><span class="badge badge-g">قلب التحديث الصناعي</span> متحكم شامل</div>
          <ul>
            <li><strong>معالج {ltr("ESP32-S3 (Wi-Fi / USB / UART / I2C)")}:</strong> نقطة ربط موحدة للإنكودرز {ltr("AS5600")} وناقل المواتير {ltr("1 Мбод")} والحاسب.</li>
            <li><strong>الجسر للبوردة الصناعية:</strong> النسخة القادمة تضيف {ltr("CAN-FD / RS485")} للتركيب المباشر على مواتير وماكينات المصانع القائمة.</li>
          </ul>
        </div>
      </div>
      <div class="img-box">
        <img src="{img_pcb}" alt="V4 KiCad PCB">
        <div class="img-cap">رندر {ltr("3D")} حقيقي من {ltr("KiCad")} لبوردتنا المطورة {ltr("V4 (ESP32-S3 + 5V/8A)")}</div>
      </div>
    </div>
    <div class="banner">يتعلم طلاب معهد علوم الحاسب التصميم الفعلي للـ {ltr("PCB")} وإدارة الطاقة وحماية الخطوط على مشروع حقيقي مفتوح.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 6: WORKBENCH & 3-CAM VISION ==================== -->
<div class="slide">
  {hdr(6, "طاولة الاختبار والرؤية", f"التوأمة الحركية {ltr('Leader–Follower')} ومزامنة 3 كاميرات", "النموذج الفيزيائي العامل في المختبر: جمع بيانات متعددة الكاميرات بدون تأخير")}
  <div class="s-body">
    <div class="g2-wide" style="height:108mm;">
      <div style="display:flex; flex-direction:column; gap:8px;">
        <div class="img-box" style="height:76mm;">
          <img src="{img_bench}" alt="Dual Arm Workbench">
          <div class="img-cap">النموذج الفعلي: ذراع القائد {ltr("Leader")}، وذراع التابع {ltr("Follower")}، والتقاط المكعب الأزرق إلى الطبق</div>
        </div>
        <div class="card card-cyan" style="flex:1;">
          <div class="c-title"><span class="badge">التحكم المباشر</span> معايرة الصفر بضغطة واحدة</div>
          <p>مواءمة تلقائية فورية بين زوايا القائد والتابع وتسجيل المسارات بتردد يصل إلى <strong>{ltr("100 Гц")}</strong> بدون أي لاج أو انحراف.</p>
        </div>
      </div>

      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:7px;">
        <div class="img-box" style="height:34mm;">
          <img src="{img_top}" alt="Top Cam">
          <div class="callout-pill" style="top:6px; right:6px;">1. {ltr("Top Cam")} — رؤية شاملة للطاولة</div>
        </div>
        <div class="img-box" style="height:34mm;">
          <img src="{img_wrist}" alt="Wrist Cam">
          <div class="callout-pill" style="top:6px; right:6px;">2. {ltr("Wrist Cam")} — دقة الإمساك المليمترية</div>
        </div>
        <div class="img-box" style="height:34mm;">
          <img src="{img_front}" alt="Front Cam">
          <div class="callout-pill" style="top:6px; right:6px;">3. {ltr("Front Cam")} — تقدير العمق والارتفاع</div>
        </div>
      </div>
    </div>
    <div class="banner">تُدمج إطارات الكاميرات الثلاث المتزامنة ({ltr("640×480 @ 30 FPS")}) مع زوايا المفاصل الستة لتكوين داتاسيت جاهز لتدريب الذكاء الاصطناعي.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 7: ROBOSTUDIO V9 SOFTWARE + LEROBOT ==================== -->
<div class="slide">
  {hdr(7, "منصة السوفتوير", f"مركز التحكم الموحد {ltr('RoboStudio V9')} ومنظومة {ltr('LeRobot')}", f"تطبيق {ltr('Python')} متكامل صممناه من الصفر: من برمجة السيرفو حتى تدريب موديلات {ltr('ACT')} و {ltr('Diffusion')}")}
  <div class="s-body">
    <div class="g2" style="height:108mm;">
      <div style="display:flex; flex-direction:column; gap:6px;">
        <div class="img-box" style="height:82mm;">
          <img src="{img_v9_main}" alt="RoboStudio V9 Main">
          <div class="callout-pill" style="top:8px; right:10px;">① واجهة {ltr("RoboStudio V9")} — تحكم و {ltr("E-STOP")}</div>
          <div class="callout-pill" style="bottom:8px; right:10px;">② مؤشرات حية {ltr("12-bit")} للمفاصل {ltr("J1–J6")}</div>
        </div>
        <div class="card">
          <p><strong>دورة عمل كاملة في مكان واحد:</strong> مبرمج معرفات {ltr("STS3215")}، رفع كود {ltr("ESP32")}، معايرة حدود {ltr("EEPROM")}، وتسجيل المسارات.</p>
        </div>
      </div>

      <div style="display:flex; flex-direction:column; gap:6px;">
        <div class="img-box" style="height:82mm;">
          <img src="{img_lerobot}" alt="LeRobot Tab">
          <div class="callout-pill" style="top:8px; right:10px;">③ تسجيل الداتاسيت + فحص 3 كاميرات</div>
          <div class="callout-pill" style="bottom:8px; left:10px;">④ تدريب {ltr("ACT")} والتشغيل الذاتي {ltr("Rollout")}</div>
        </div>
        <div class="card card-green">
          <p><strong>إضافة {ltr("esp32_as5600_leader")} المطورة خصيصاً:</strong> ربط مباشر مع {ltr("LeRobot")}، وإعدادات جاهزة ({ltr("5k–25k")} خطوة)، وتشغيل ذاتي بضغطة زر.</p>
        </div>
      </div>
    </div>
    <div class="banner">أهم إنجاز في {ltr("V9")}: الطالب أو العامل يدرّب موديل ذكاء اصطناعي فعلي بضغطة زر بدون تعقيدات التيرمنال.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 8: NEW IN V9 — REMOTE DUAL-PI CLUSTER ==================== -->
<div class="slide">
  {hdr(8, "تطوير V9 رقم 1", f"وحدة كلستر الـ {ltr('Raspberry Pi')} للتحكم عن بُعد (منفذة فعلياً)", "الجسر التقني نحو المعمل السحابي وخطوط المصانع: تشغيل لاسلكي لعدة أذرع من نافذة واحدة")}
  <div class="s-body">
    <div class="g2-img" style="height:108mm;">
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="card card-cyan">
          <div class="c-title"><span class="badge">يعمل بالفعل في {ltr("V9")}</span> {ltr("Dual-Pi AI Cluster")}</div>
          <ul>
            <li><strong>عقدتان مستقلتان {ltr("Pi 1 & Pi 2 (SSH / Wi-Fi)")}:</strong> تحكم متزامن في ذراعين أو أكثر عبر الشبكة ({ltr("192.168.1.x")}).</li>
            <li><strong>استدلال موزع بسرعة {ltr("30 Hz")}:</strong> الـ {ltr("Raspberry Pi")} عند الروبوت يصور الكاميرات ويحرك المواتير، وسيرفر الـ {ltr("GPU")} يحسب قرارات الذكاء الاصطناعي لحظياً!</li>
          </ul>
        </div>
        <div class="card">
          <div class="c-title"><span class="badge badge-p">أتمتة كاملة</span> نشر وتشغيل بضغطة زر</div>
          <ul>
            <li>بحث تلقائي عن الأجهزة في الشبكة، وفحص حالة الطاقة والحرارة.</li>
            <li>معاينة حية لـ 2–3 كاميرات من كل ذراع بعيدة داخل نفس الشاشة.</li>
            <li>رفع الموديلات المدربة وملفات المعايرة عن بُعد، وتشغيل/إيقاف الذراعين معاً.</li>
          </ul>
        </div>
      </div>

      <div class="img-box">
        <img src="{img_v9_pi}" alt="RoboStudio V9 Dual Pi">
        <div class="callout-pill" style="top:10px; right:10px;">① عقدة {ltr("Pi 1 (Arm A)")} عبر {ltr("Wi-Fi")}</div>
        <div class="callout-pill" style="top:10px; left:10px;">② عقدة {ltr("Pi 2 (Arm B)")} عبر {ltr("Wi-Fi")}</div>
        <div class="callout-pill" style="bottom:32px; right:10px;">③ بث الكاميرات + رفع الموديلات وتشغيلها</div>
        <div class="img-cap">لقطة شاشة حقيقية لتبويب «{ltr("Remote Dual-Pi AI Cluster")}» داخل {ltr("RoboStudio V9")}</div>
      </div>
    </div>
    <div class="banner">هذه الوحدة في {ltr("V9")} تثبت الجاهزية التقنية الفورية لتحويل روبوتات المعهد إلى معمل متاح عن بُعد عبر الإنترنت.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 9: NEW IDEA #1 — GLOBAL CLOUD PHYSICAL LAB ==================== -->
<div class="slide">
  {hdr(9, "تطوير V9 رقم 2 (فكرة توسعية)", f"مختبر سحابي عالمي للأجهزة الحقيقية في {ltr('НИТУ МИСИС')}", f"ليست مجرد محاكاة افتراضية — تشغيل أكواد {ltr('ROS / Python')} وموديلات الـ {ltr('AI')} على روبوتات حقيقية {ltr('24/7')}")}
  <div class="s-body" style="gap:7px;">
    <div class="g2-img" style="height:75mm;">
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:6px;">
        <div class="card card-green" style="padding:7px 10px;">
          <div class="c-title" style="font-size:10pt;"><span class="badge badge-g">الفكرة الجوهرية</span> فيزياء واقعية بدل المحاكاة النظرية</div>
          <ul>
            <li style="font-size:8.4pt; margin-bottom:2px;"><strong>القضاء على فجوة {ltr("Sim-to-Real")}:</strong> برامج المحاكاة ({ltr("Gazebo/Isaac")}) تخلو من انعكاسات الضوء والاحتكاك وتشويش الحساسات — هنا الطالب يختبر كوده على <strong>روبوت حقيقي داخل {ltr("МИСИС")}!</strong></li>
            <li style="font-size:8.4pt; margin-bottom:0;"><strong>يدرّب في المحاكاة ➔ ينفّذ على الواقع:</strong> يدرب الطالب الموديل على لابتوبه ثم يشغّله فوراً عبر الإنترنت على الروبوت الفعلي.</li>
          </ul>
        </div>
        <div class="card card-cyan" style="padding:7px 10px;">
          <div class="c-title" style="font-size:10pt;"><span class="badge">الانتشار والمكانة</span> جذب جامعات روسيا والعالم</div>
          <ul>
            <li style="font-size:8.4pt; margin-bottom:2px;">صلاحيات دخول مخصصة للجامعات التي لا تملك معامل روبوتات مكلفة (مسارات تعليمية، هاكاثونات، برامج تبادل).</li>
            <li style="font-size:8.4pt; margin-bottom:0;">دعم كامل للبرمجة بـ <strong>{ltr("Python")}</strong> و <strong>{ltr("ROS / ROS 2")}</strong> مع بث فيديو حي لـ 3 كاميرات.</li>
          </ul>
        </div>
      </div>

      <div class="img-box" style="height:75mm;">
        <img src="{img_cloud}" alt="Remote Cloud Robotics Lab">
        <div class="img-cap">تصور منصة {ltr("МИСИС")} السحابية: طلاب من أنحاء العالم يبرمجون ويدرّبون الروبوتات الحقيقية أونلاين</div>
      </div>
    </div>

    {cloud_pipeline_ar()}
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 10: NEW IDEA #2 — SMART INDUSTRIAL RETROFIT ==================== -->
<div class="slide">
  {hdr(10, "تطوير V9 رقم 3 (فكرة صناعية)", "التحديث الذكي للآلات الموجودة بالفعل في المصانع (Smart Retrofit)", "بوردتنا المطورة + الحساسات + الكاميرات تحول أي ذراع مصنع يدوية أو «غبية» إلى خلية ذكاء اصطناعي")}
  <div class="s-body" style="gap:7px;">
    <div class="g2-img" style="height:72mm;">
      <div class="img-box" style="height:72mm;">
        <img src="{img_retrofit}" alt="Industrial Smart Retrofit">
        <div class="img-cap">التحويل الذكي: ذراع مصنع قديمة ➔ طقم الترقية (بوردة + إنكودرز + كاميرات) ➔ فرز ذاتي بالذكاء الاصطناعي</div>
      </div>

      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:7px;">
        <div class="card card-amber">
          <div class="c-title"><span class="badge badge-a">المشكلة في المصانع</span> لماذا سيطلبون هذا الحل؟</div>
          <p>توجد في المصانع آلاف الأذرع والمناولات الميكانيكية السليمة التي تعمل بتحكم يدوي أو حركة مبرمجة ثابتة. أي تغيّر في مكان القطعة يسبب عطلاً، وشراء روبوت ذكي جديد يكلف <strong>{ltr("1.5–2+ млн ₽")}</strong>.</p>
        </div>
        <div class="card card-cyan">
          <div class="c-title"><span class="badge">الحل البسيط والذكي</span> عقل {ltr("AI")} لأي ماكينة قائمة</div>
          <ul>
            <li>نركب <strong>بوردتنا المطورة {ltr("V4+")}</strong>، وإنكودرز {ltr("AS5600")} على المفاصل، و2–3 كاميرات رؤية.</li>
            <li>العامل يعرض المهمة يدوياً لمدة <strong>15–30 دقيقة</strong> — فتستبدل الشبكة العصبية الأكواد الجامدة وتتكيف تلقائياً مع موقع القطع، موفرة مئات ساعات الضبط!</li>
          </ul>
        </div>
      </div>
    </div>

    {retrofit_pipeline_ar()}
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 11: 3-TIER ACTUATOR SCALABILITY ==================== -->
<div class="slide">
  {hdr(11, "مرونة المعمارية", "نفس عقل الذكاء الاصطناعي لـ 3 مستويات من المحركات: من المعمل للمصنع", f"سوفتوير {ltr('RoboStudio V9')} مستقل عن نوع الماتور — الخوارزميات تنتقل من طاولة الطالب لخط الإنتاج")}
  <div class="s-body">
    <div class="g3" style="flex:1; margin-bottom:10px;">
      <div class="card card-cyan">
        <div class="c-title"><span class="badge">المستوى 1 (الحالي)</span> سيرفوهات الناقل</div>
        <p style="color:#7dd3fc; font-weight:700; margin-bottom:6px;">{ltr("Feetech STS3215 • UART 1 Мбод")}</p>
        <ul>
          <li><strong>الحمولة:</strong> حتى {ltr("0.5–1 кг")}، جهد آمن {ltr("5–12В")}.</li>
          <li><strong>الاستخدام:</strong> فصول الجامعات والمدارس التقنية، ومعمل الإنترنت السحابي، والفرز الخفيف.</li>
          <li><strong>الميزة:</strong> أقل تكلفة وأمان تام للطلاب ({ltr("УГТ 3–4")} يعمل حالياً).</li>
        </ul>
      </div>

      <div class="card">
        <div class="c-title"><span class="badge badge-p">المستوى 2 (الورش)</span> ستبر مع إنكودرز</div>
        <p style="color:#a5b4fc; font-weight:700; margin-bottom:6px;">{ltr("Closed-Loop Stepper • CAN / RS485")}</p>
        <ul>
          <li><strong>الحمولة:</strong> {ltr("2–5 кг")}، دقة عالية وعمر تشغيلي طويل.</li>
          <li><strong>الاستخدام:</strong> تغذية ماكينات {ltr("CNC")}، وخطوط التجميع المتوسطة.</li>
          <li><strong>التحويل:</strong> بوردة الربط تترجم إشارات {ltr("Step/Dir")} و {ltr("CANopen")} لبروتوكول {ltr("RoboStudio")}.</li>
        </ul>
      </div>

      <div class="card card-green">
        <div class="c-title"><span class="badge badge-g">المستوى 3 (المصانع)</span> محركات {ltr("BLDC FOC")}</div>
        <p style="color:#6ee7b7; font-weight:700; margin-bottom:6px;">{ltr("QDD / Волновые • CAN-FD / EtherCAT")}</p>
        <ul>
          <li><strong>الحمولة:</strong> {ltr("5–15+ кг")}، معايير حماية صناعية.</li>
          <li><strong>الاستخدام:</strong> طقم التحديث الذكي <strong>{ltr("Smart Retrofit")}</strong> لأذرع المصانع الموجودة.</li>
          <li><strong>الأثر:</strong> نفس الموديل المدرب ينتقل للماكينة الصناعية بدون تغيير البرمجيات.</li>
        </ul>
      </div>
    </div>

    <div class="card">
      <table>
        <thead>
          <tr><th>المعيار</th><th>المستوى 1 (المعمل الجامعي)</th><th>المستوى 2 (الأتمتة الخفيفة)</th><th>المستوى 3 (تحديث المصانع {ltr("Retrofit")})</th></tr>
        </thead>
        <tbody>
          <tr class="hl"><td>نظام الذكاء والتحكم</td><td colspan="3" style="text-align:center;">منصة {ltr("RoboStudio V9")} موحدة ({ltr("LeRobot ACT / Diffusion / ROS / Raspberry Pi")})</td></tr>
          <tr><td>الإلكترونيات</td><td>بوردة {ltr("V4 (ESP32-S3, 5V/8A)")}</td><td>بوردة {ltr("V4+")} بعزل {ltr("RS485/CAN")}</td><td>متحكم صناعي {ltr("V5 (CAN-FD / EtherCAT + 24–48В)")}</td></tr>
          <tr><td>التكلفة</td><td>{ltr("14.5–58 тыс. ₽")} (جاهز الآن)</td><td>{ltr("120–250 тыс. ₽")}</td><td>أرخص بـ {ltr("5–10×")} من شراء روبوت صناعي جديد</td></tr>
        </tbody>
      </table>
    </div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 12: VALUE FOR INSTITUTE & PARTNERS ==================== -->
<div class="slide">
  {hdr(12, f"التطبيق في {ltr('НИТУ МИСИС')}", "القيمة المضافة لمدير المعهد وإثبات الجاهزية في السوق", "معمل جاهز + واجهة دولية أونلاين + خطابات اهتمام حقيقية من شركات الصناعة")}
  <div class="s-body">
    <div class="g2" style="flex:1; margin-bottom:10px;">
      <div class="card card-cyan">
        <div class="c-title"><span class="badge">عائد الاستثمار لمعهد علوم الحاسب ({ltr("KPI")})</span></div>
        <ul>
          <li><strong>مختبر روبوتات و{ltr("AI")} محلي:</strong> تجهيز معمل كامل من 10 محطات بدون شراء أجهزة مستوردة باهظة ومغلقة.</li>
          <li><strong>مركز جذب دولي ({ltr("Remote Cloud Lab")}):</strong> طلاب {ltr("МИСИС")} والجامعات الشريكة حول العالم يطبقون {ltr("Python / ROS / AI")} عملياً على روبوتاتنا {ltr("24/7")}.</li>
          <li><strong>أبحاث ومنح وجوائز:</strong> منصة مثالية لمشاريع التخرج («الشركة الناشئة كرسالة تخرج»)، ومسابقة {ltr("ВИК 26/27")}، ومنحة {ltr("Старт-1")} (5 مليون روبل)، وأبحاث {ltr("ВАК/Scopus")}.</li>
          <li><strong>أمان تام في المعمل:</strong> جهد منخفض آمن، توثيق مفتوح، وصيانة خلال 15 دقيقة.</li>
        </ul>
      </div>

      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="card card-green">
          <div class="c-title"><span class="badge badge-g">طلب صناعي مؤكد</span> خطابات اهتمام رسمية</div>
          <ul>
            <li><strong>شركة {ltr("ООО «ЭСКПМ ИНЖИНИРИНГ»")}</strong> (سانت بطرسبرغ): مهتمة باستخدام المنظومة في نمذجة العمليات الروبوتية والأتمتة وتدريب المهندسين.</li>
            <li><strong>شركة {ltr("ООО «АЕРИС»")}:</strong> مهتمة بدمج الذراع الـ 6 محاور كوحدة تنفيذية في أنظمة التأهيل والمساعدة الحركية.</li>
            <li><strong>قسم {ltr("ИКТ")} في {ltr("НИТУ МИСИС")}:</strong> دعم رسمي لمشاركة المشروع في المسابقات الفيدرالية.</li>
          </ul>
        </div>

        <div class="card card-amber">
          <div class="c-title"><span class="badge badge-a">مقترح تجربة فورية</span> الإطلاق خلال 30 يوماً</div>
          <p>نحن مستعدون لتجهيز محطة تجربة داخل قسم {ltr("ИКТ")} (<strong>منصتا عمل + كلستر {ltr("Raspberry Pi")} + وصول ويب تجريبي</strong>) لتجربتها من قِبل طلاب المعهد وإطلاق النسخة الأولى من المعمل عن بُعد.</p>
        </div>
      </div>
    </div>
    <div class="banner">جسر «الجامعة — المصنع»: المعهد يخرّج مهندسين متمرسين على منظومة مفتوحة، والمصانع تحصل على أرخص حل لتحديث خطوطها بالذكاء الاصطناعي.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 13: ROADMAP & LIVE DEMO ==================== -->
<div class="slide">
  {hdr(13, "خارطة الطريق والعرض الحي", f"خطة التطوير {ltr('2026–2027')} والجاهزية للتجربة المباشرة", f"من النموذج العامل الحالي {ltr('V9 (УГТ 3–4)')} إلى وحدات تحديث المصانع والمنصة السحابية")}
  <div class="s-body">
    <div class="g3" style="flex:1; margin-bottom:10px;">
      <div class="card card-cyan">
        <div class="c-title"><span class="badge">المرحلة 1 • شتاء {ltr("2026–2027")}</span></div>
        <p style="font-weight:700; color:#7dd3fc; margin-bottom:5px;">بوابة {ltr("МИСИС")} السحابية وجسر {ltr("ROS")}</p>
        <ul>
          <li>إضافة بوابة ويب وجدولة مهام و{ltr("ROS bridge")} فوق كلستر {ltr("Raspberry Pi")} الجاهز في {ltr("V9")}.</li>
          <li>فتح تجربة الوصول عن بُعد لذراعين حقيقيين لطلاب المعهد.</li>
          <li>تسجيل السوفتوير في {ltr("Роспатент")}، والمنافسة في {ltr("ВИК 26/27")} و«{ltr("Академия инноваторов")}».</li>
        </ul>
      </div>

      <div class="card card-green">
        <div class="c-title"><span class="badge badge-g">المرحلة 2 • ربيع 2027</span></div>
        <p style="font-weight:700; color:#6ee7b7; margin-bottom:5px;">بوردة التحديث {ltr("V5")} والوصول لـ {ltr("УГТ 5")}</p>
        <ul>
          <li>تصميم النسخة الصناعية من البوردة ({ltr("CAN / RS485")} وعزل ضوئي) للربط مع أذرع المصانع القائمة.</li>
          <li>اختبارات ميدانية مع <strong>{ltr("ООО «ЭСКПМ ИНЖИНИРИНГ»")}</strong> و<strong>{ltr("ООО «АЕРИС»")}</strong>.</li>
          <li>التقديم على منح {ltr("Старт-1 / Новатор Москвы")} ومناقشة مشروع التخرج.</li>
        </ul>
      </div>

      <div class="card card-amber">
        <div class="c-title"><span class="badge badge-a">المرحلة 3 • {ltr("2027+")}</span></div>
        <p style="font-weight:700; color:#fde68a; margin-bottom:5px;">شبكة الجامعات والانتشار الصناعي</p>
        <ul>
          <li>توسيع المعمل السحابي ليشمل جامعات شريكة في روسيا والعالم.</li>
          <li>إنتاج دفعات صغيرة من أطقم المعامل {ltr("Robo I")} وأطقم تحديث المصانع {ltr("Smart Retrofit")}.</li>
          <li>دمج موديلات {ltr("VLA")} والتوجيه الصوتي المباشر لعامل المصنع.</li>
        </ul>
      </div>
    </div>

    <div class="card card-cyan" style="display:flex; justify-content:space-between; align-items:center; padding:11px 16px;">
      <div>
        <div style="font-size:12pt; font-weight:800; color:#ffffff;">جاهزون لعرض حي مدته 15 دقيقة داخل المعمل أو في مكتب مدير المعهد</div>
        <div style="font-size:9pt; color:#cbd5e1; margin-top:3px;">
          سنعرض عملياً: ① التوأمة الحية {ltr("Leader–Follower")} &nbsp;•&nbsp; ② الالتقاط الذاتي بالـ {ltr("AI (ACT + 3 cams)")} &nbsp;•&nbsp; ③ التشغيل اللاسلكي عبر {ltr("Raspberry Pi")}
        </div>
      </div>
      <div style="text-align:left; font-size:9pt; color:#7dd3fc; font-weight:700; white-space:nowrap;" dir="ltr">
        Авад Фатхи А.М.А.<br/>НИТУ МИСИС • 4 курс ИКН<br/>FAmohamed2003@gmail.com
      </div>
    </div>
  </div>
  {ftr()}
</div>

</body>
</html>
"""


def main():
    html = build_html()
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote HTML: {OUT_HTML}")

    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        str(OUT_HTML.resolve().as_uri()),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        print("Chrome stderr:", res.stderr)
        raise RuntimeError(f"Chrome failed with code {res.returncode}")

    doc = pymupdf.open(str(OUT_PDF))
    print(f"Generated PDF: {OUT_PDF} | Pages: {len(doc)} | Size: {OUT_PDF.stat().st_size} bytes")


if __name__ == "__main__":
    main()
