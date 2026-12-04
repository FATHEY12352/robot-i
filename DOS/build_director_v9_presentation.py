# -*- coding: utf-8 -*-
r"""
FLAGSHIP DIRECTOR PRESENTATION BUILDER — Robo I & RoboStudio V9 (RU)
Target Audience: Директор Института компьютерных наук НИТУ МИСИС и партнёры.

Outputs:
  - D:\projekt\ARM\DOS\Robo_I_Director_V9_Showcase_RU.html
  - D:\projekt\ARM\DOS\Robo_I_Director_V9_Showcase_RU.pdf

Key Highlights:
  1. Authentic 3D STL renders, KiCad V4 PCB, dual-arm workbench, and real 3-cam frames.
  2. Real RoboStudio V9 screenshots (Teleop/Calibration + Remote Dual-Pi AI Cluster + LeRobot).
  3. Custom Visuals & Vector Diagrams for the two flagship strategic pillars:
     - Global Online Remote Physical Robotics Lab (ROS / Python / Sim-to-Real on Real Hardware).
     - Smart Industrial Retrofit Kit (upgrading existing legacy factory arms to AI control).
"""

import os
import base64
import subprocess
from pathlib import Path
import pymupdf

DOS_DIR = Path(r"D:\projekt\ARM\DOS")
IMG_DIR = DOS_DIR / "images_authentic"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

OUT_HTML = DOS_DIR / "Robo_I_Director_V9_Showcase_RU.html"
OUT_PDF = DOS_DIR / "Robo_I_Director_V9_Showcase_RU.pdf"


def b64(name: str) -> str:
    p = IMG_DIR / name
    return f"data:image/png;base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"


def svg_6layer_motor() -> str:
    return """
    <svg viewBox="0 0 560 440" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" style="background:#060c1a; display:block;">
      <defs>
        <pattern id="grid4" width="22" height="22" patternUnits="userSpaceOnUse">
          <path d="M 22 0 L 0 0 0 22" fill="none" stroke="rgba(56,189,248,0.07)" stroke-width="1"/>
        </pattern>
        <linearGradient id="steelG" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#64748b"/>
          <stop offset="50%" stop-color="#f1f5f9"/>
          <stop offset="100%" stop-color="#475569"/>
        </linearGradient>
        <linearGradient id="magG" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#0284c7"/>
          <stop offset="50%" stop-color="#38bdf8"/>
          <stop offset="100%" stop-color="#6366f1"/>
        </linearGradient>
      </defs>
      <rect width="560" height="440" fill="url(#grid4)"/>
      <text x="16" y="24" fill="#38bdf8" font-size="11" font-weight="700">6-СЛОЙНАЯ СБОРКА ШАРНИРА И ПРИВОДА (В РАЗРЕЗЕ)</text>
      <line x1="250" y1="45" x2="250" y2="425" stroke="#38bdf8" stroke-width="1.4" stroke-dasharray="6,5" opacity="0.65"/>

      <!-- L1 -->
      <path d="M168 58 L332 58 L345 72 L345 96 L325 96 L325 78 L175 78 L175 96 L155 96 L155 72 Z" fill="#334155" stroke="#94a3b8" stroke-width="1.3"/>
      <rect x="358" y="64" width="186" height="28" rx="5" fill="#0f172a" stroke="#38bdf8" stroke-width="1"/>
      <text x="368" y="82" fill="#e2e8f0" font-size="10.5" font-weight="700">L1. Корпус PETG / CF-PETG</text>

      <!-- L2 -->
      <rect x="200" y="114" width="100" height="40" rx="5" fill="#1e293b" stroke="#38bdf8" stroke-width="1.6"/>
      <rect x="214" y="122" width="72" height="24" rx="3" fill="#0284c7" opacity="0.35"/>
      <text x="250" y="138" fill="#e0f2fe" font-size="9.5" font-weight="700" text-anchor="middle">STS3215</text>
      <rect x="358" y="120" width="186" height="28" rx="5" fill="#0f172a" stroke="#38bdf8" stroke-width="1"/>
      <text x="368" y="138" fill="#e2e8f0" font-size="10.5" font-weight="700">L2. Привод 30 кг·см (1 Мбод)</text>

      <!-- L3 -->
      <ellipse cx="250" cy="184" rx="56" ry="11" fill="#475569" stroke="#cbd5e1" stroke-width="1.3"/>
      <rect x="358" y="170" width="186" height="28" rx="5" fill="#0f172a" stroke="#38bdf8" stroke-width="1"/>
      <text x="368" y="188" fill="#e2e8f0" font-size="10.5" font-weight="700">L3. Редуктор (метал. шестерни)</text>

      <!-- L4 -->
      <rect x="208" y="216" width="84" height="24" rx="3" fill="#334155" stroke="#94a3b8" stroke-width="1.3"/>
      <circle cx="222" cy="228" r="7" fill="url(#steelG)"/>
      <circle cx="278" cy="228" r="7" fill="url(#steelG)"/>
      <rect x="234" y="212" width="32" height="32" rx="3" fill="url(#steelG)"/>
      <rect x="358" y="214" width="186" height="28" rx="5" fill="#0f172a" stroke="#38bdf8" stroke-width="1"/>
      <text x="368" y="232" fill="#e2e8f0" font-size="10.5" font-weight="700">L4. Вал и радиальный подшипник</text>

      <!-- L5 -->
      <rect x="218" y="266" width="64" height="20" rx="4" fill="url(#magG)" stroke="#bae6fd" stroke-width="1.5"/>
      <text x="231" y="280" fill="#082f49" font-size="10" font-weight="900">N</text>
      <text x="262" y="280" fill="#082f49" font-size="10" font-weight="900">S</text>
      <path d="M224 290 Q250 314 276 290" fill="none" stroke="#38bdf8" stroke-width="1.4" stroke-dasharray="3,2"/>
      <rect x="358" y="262" width="186" height="28" rx="5" fill="#0f172a" stroke="#38bdf8" stroke-width="1"/>
      <text x="368" y="280" fill="#e2e8f0" font-size="10.5" font-weight="700">L5. Диаметр. магнит (без трения)</text>

      <!-- L6 -->
      <circle cx="250" cy="348" r="34" fill="#065f46" stroke="#34d399" stroke-width="1.8"/>
      <rect x="236" y="334" width="28" height="28" rx="3" fill="#0f172a" stroke="#34d399" stroke-width="1.2"/>
      <text x="250" y="352" fill="#34d399" font-size="8.5" font-weight="800" text-anchor="middle">AS5600</text>
      <rect x="358" y="332" width="186" height="34" rx="5" fill="#0f172a" stroke="#10b981" stroke-width="1.2"/>
      <text x="368" y="347" fill="#6ee7b7" font-size="10.5" font-weight="700">L6. Плата энкодера 12-бит</text>
      <text x="368" y="361" fill="#a7f3d0" font-size="9">4096 шагов (0.088°)</text>

      <!-- Connectors -->
      <line x1="345" y1="78" x2="358" y2="78" stroke="#38bdf8" stroke-width="1.2"/>
      <line x1="300" y1="134" x2="358" y2="134" stroke="#38bdf8" stroke-width="1.2"/>
      <line x1="306" y1="184" x2="358" y2="184" stroke="#38bdf8" stroke-width="1.2"/>
      <line x1="292" y1="228" x2="358" y2="228" stroke="#38bdf8" stroke-width="1.2"/>
      <line x1="282" y1="276" x2="358" y2="276" stroke="#38bdf8" stroke-width="1.2"/>
      <line x1="284" y1="348" x2="358" y2="348" stroke="#10b981" stroke-width="1.2"/>
    </svg>
    """


def svg_cloud_pipeline() -> str:
    return """
    <svg viewBox="0 0 1120 144" width="100%" height="122" xmlns="http://www.w3.org/2000/svg" style="display:block; flex-shrink:0;">
      <rect x="4" y="4" width="235" height="134" rx="10" fill="rgba(15,23,42,0.9)" stroke="#38bdf8" stroke-width="1.6"/>
      <text x="121" y="25" fill="#38bdf8" font-size="11.5" font-weight="800" text-anchor="middle">1. УДАЛЁННЫЙ СТУДЕНТ / ВУЗ</text>
      <text x="121" y="47" fill="#f1f5f9" font-size="10.5" font-weight="600" text-anchor="middle">РФ и зарубежные университеты</text>
      <text x="121" y="68" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Пишет код на Python / ROS</text>
      <text x="121" y="86" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Обучает модель ИИ в симуляторе</text>
      <text x="121" y="104" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Бронирует временной слот</text>
      <text x="121" y="124" fill="#7dd3fc" font-size="9.2" font-weight="700" text-anchor="middle">Без покупки дорогого робота</text>

      <path d="M245 71 L282 71" stroke="#38bdf8" stroke-width="2.5" marker-end="url(#arr)"/>
      <defs><marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#38bdf8"/></marker></defs>

      <rect x="288" y="4" width="248" height="134" rx="10" fill="rgba(15,23,42,0.9)" stroke="#818cf8" stroke-width="1.6"/>
      <text x="412" y="25" fill="#a5b4fc" font-size="11.5" font-weight="800" text-anchor="middle">2. ВЕБ-ШЛЮЗ И ПЕСОЧНИЦА</text>
      <text x="412" y="47" fill="#f1f5f9" font-size="10.5" font-weight="600" text-anchor="middle">Платформа RoboStudio Cloud</text>
      <text x="412" y="68" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Проверка лимитов безопасности</text>
      <text x="412" y="86" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Мониторинг углов EEPROM</text>
      <text x="412" y="104" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Очередь задач и ROS-бридж</text>
      <text x="412" y="124" fill="#c7d2fe" font-size="9.2" font-weight="700" text-anchor="middle">Безопасное исполнение кода</text>

      <path d="M542 71 L579 71" stroke="#38bdf8" stroke-width="2.5" marker-end="url(#arr)"/>

      <rect x="585" y="4" width="250" height="134" rx="10" fill="rgba(15,23,42,0.9)" stroke="#10b981" stroke-width="1.6"/>
      <text x="710" y="25" fill="#34d399" font-size="11.5" font-weight="800" text-anchor="middle">3. КЛАСТЕР В ЛАБОРАТОРИИ</text>
      <text x="710" y="47" fill="#f1f5f9" font-size="10.5" font-weight="600" text-anchor="middle">Dual Raspberry Pi + Robo I</text>
      <text x="710" y="68" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Запуск ROS / ACT на реальном</text>
      <text x="710" y="86" fill="#94a3b8" font-size="9.8" text-anchor="middle">  6-DOF манипуляторе в МИСИС</text>
      <text x="710" y="104" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Реальные шумы, трение, свет</text>
      <text x="710" y="124" fill="#6ee7b7" font-size="9.2" font-weight="700" text-anchor="middle">Ноль разрыва Sim-to-Real!</text>

      <path d="M841 71 L878 71" stroke="#38bdf8" stroke-width="2.5" marker-end="url(#arr)"/>

      <rect x="884" y="4" width="232" height="134" rx="10" fill="rgba(15,23,42,0.9)" stroke="#f59e0b" stroke-width="1.6"/>
      <text x="1000" y="25" fill="#fbbf24" font-size="11.5" font-weight="800" text-anchor="middle">4. ВИДЕО И ТЕЛЕМЕТРИЯ</text>
      <text x="1000" y="47" fill="#f1f5f9" font-size="10.5" font-weight="600" text-anchor="middle">Обратная связь 30 FPS</text>
      <text x="1000" y="68" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Живой поток Top + Wrist камер</text>
      <text x="1000" y="86" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Графики токов и энкодеров</text>
      <text x="1000" y="104" fill="#94a3b8" font-size="9.8" text-anchor="middle">• Выгрузка датасета и отчёта</text>
      <text x="1000" y="124" fill="#fde68a" font-size="9.2" font-weight="700" text-anchor="middle">МИСИС — мировой хаб Physical AI</text>
    </svg>
    """


def svg_retrofit_pipeline() -> str:
    return """
    <svg viewBox="0 0 1120 142" width="100%" height="136" xmlns="http://www.w3.org/2000/svg" style="display:block;">
      <rect x="4" y="6" width="250" height="130" rx="10" fill="rgba(30,41,59,0.75)" stroke="#64748b" stroke-width="1.5"/>
      <text x="129" y="28" fill="#cbd5e1" font-size="12" font-weight="800" text-anchor="middle">БЫЛО: Старая машина на заводе</text>
      <text x="129" y="52" fill="#94a3b8" font-size="10" text-anchor="middle">• Ручное управление или жёсткий</text>
      <text x="129" y="69" fill="#94a3b8" font-size="10" text-anchor="middle">  цикл без адаптации («слепая»)</text>
      <text x="129" y="88" fill="#94a3b8" font-size="10" text-anchor="middle">• Смещение детали = сбой/брак</text>
      <text x="129" y="108" fill="#fca5a5" font-size="10" font-weight="700" text-anchor="middle">Замена на кобота: 1,5–2+ млн ₽</text>

      <path d="M260 71 L292 71" stroke="#38bdf8" stroke-width="2.5" marker-end="url(#arr)"/>

      <rect x="298" y="6" width="275" height="130" rx="10" fill="rgba(14,116,144,0.22)" stroke="#38bdf8" stroke-width="1.8"/>
      <text x="435" y="28" fill="#38bdf8" font-size="12" font-weight="800" text-anchor="middle">КОМПЛЕКТ РЕТРОФИТА ROBO I</text>
      <text x="435" y="52" fill="#e2e8f0" font-size="10" text-anchor="middle">1. Авторская плата V4 (ESP32-S3 / CAN)</text>
      <text x="435" y="70" fill="#e2e8f0" font-size="10" text-anchor="middle">2. Энкодеры AS5600 на оси машины</text>
      <text x="435" y="88" fill="#e2e8f0" font-size="10" text-anchor="middle">3. 2–3 USB-камеры зрения (Top+Wrist)</text>
      <text x="435" y="110" fill="#7dd3fc" font-size="10" font-weight="700" text-anchor="middle">Монтаж без замены механики!</text>

      <path d="M579 71 L611 71" stroke="#38bdf8" stroke-width="2.5" marker-end="url(#arr)"/>

      <rect x="617" y="6" width="245" height="130" rx="10" fill="rgba(67,56,202,0.22)" stroke="#818cf8" stroke-width="1.6"/>
      <text x="739" y="28" fill="#a5b4fc" font-size="12" font-weight="800" text-anchor="middle">ОБУЧЕНИЕ «ПОКАЗОМ» 15–30 МИН</text>
      <text x="739" y="52" fill="#e2e8f0" font-size="10" text-anchor="middle">• Оператор без знания кода</text>
      <text x="739" y="70" fill="#e2e8f0" font-size="10" text-anchor="middle">  показывает операцию 30–50 раз</text>
      <text x="739" y="88" fill="#e2e8f0" font-size="10" text-anchor="middle">• Локальное обучение ACT в RoboStudio</text>
      <text x="739" y="110" fill="#c7d2fe" font-size="10" font-weight="700" text-anchor="middle">Полностью автономно, без облака</text>

      <path d="M868 71 L900 71" stroke="#10b981" stroke-width="2.5" marker-end="url(#arr)"/>

      <rect x="906" y="6" width="210" height="130" rx="10" fill="rgba(6,95,70,0.28)" stroke="#10b981" stroke-width="1.8"/>
      <text x="1011" y="28" fill="#34d399" font-size="12" font-weight="800" text-anchor="middle">СТАЛО: ИИ-ЯЧЕЙКА</text>
      <text x="1011" y="52" fill="#e2e8f0" font-size="10" text-anchor="middle">• Сама находит деталь по камерам</text>
      <text x="1011" y="70" fill="#e2e8f0" font-size="10" text-anchor="middle">• Работает в потоке 24/7</text>
      <text x="1011" y="88" fill="#e2e8f0" font-size="10" text-anchor="middle">• Переналадка на новую деталь за 30м</text>
      <text x="1011" y="110" fill="#6ee7b7" font-size="10.5" font-weight="800" text-anchor="middle">Экономия &gt;85% бюджета!</text>
    </svg>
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
          <div class="s-num">СЛАЙД {num:02d} / 13</div>
        </div>"""

    def ftr():
        return """
        <div class="s-ftr">
          <span>НИТУ МИСИС (ИКН, кафедра ИКТ) • Платформа «Robo I» &amp; RoboStudio V9</span>
          <span>Авад Фатхи Абделмонем Мохамед Ахмед • 2026–2027</span>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Robo I &amp; RoboStudio V9 — Презентация для Директора Института (НИТУ МИСИС)</title>
<style>
  @page {{
    size: 297mm 167mm;
    margin: 0;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'Segoe UI', 'Calibri', 'Arial', sans-serif;
    background: #060c1a;
    color: #f8fafc;
  }}
  .slide {{
    width: 297mm;
    height: 167mm;
    page-break-after: always;
    padding: 11mm 14mm 9mm 14mm;
    background: radial-gradient(circle at 85% 15%, rgba(14,165,233,0.12), transparent 45%),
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
    font-size: 8.2pt;
    font-weight: 800;
    letter-spacing: 1.4px;
    color: #38bdf8;
    text-transform: uppercase;
  }}
  .s-title {{
    font-size: 18.5pt;
    font-weight: 800;
    color: #ffffff;
    line-height: 1.15;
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
    font-size: 7.1pt;
    font-weight: 800;
    padding: 2px 6px;
    border-radius: 4px;
    background: #0284c7;
    color: #ffffff;
    text-transform: uppercase;
    white-space: nowrap;
    flex-shrink: 0;
  }}
  .badge-g {{ background: #059669; }}
  .badge-a {{ background: #d97706; }}
  .badge-p {{ background: #6366f1; }}

  p, li {{
    font-size: 8.9pt;
    line-height: 1.36;
    color: #cbd5e1;
  }}
  ul {{ margin-left: 15px; }}
  li {{ margin-bottom: 3.5px; }}
  strong {{ color: #ffffff; }}

  .banner {{
    background: linear-gradient(90deg, rgba(2,132,199,0.25), rgba(16,185,129,0.18));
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
    font-size: 7.7pt;
    line-height: 1.2;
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
    font-size: 19pt;
    font-weight: 900;
    color: #38bdf8;
    line-height: 1.1;
  }}
  .kpi-lbl {{
    font-size: 8pt;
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
    text-align: left;
    padding: 6px 8px;
    border-bottom: 1.5px solid #38bdf8;
  }}
  td {{
    padding: 5.5px 8px;
    border-bottom: 1px solid rgba(148,163,184,0.16);
    color: #cbd5e1;
  }}
  tr.hl td {{
    background: rgba(16,185,129,0.14);
    color: #ffffff;
    font-weight: 600;
  }}

  /* Overlay numbered callouts on screenshots */
  .callout-pill {{
    position: absolute;
    background: rgba(2, 132, 199, 0.94);
    color: #ffffff;
    font-size: 7.6pt;
    font-weight: 700;
    padding: 2.5px 7px;
    border-radius: 12px;
    border: 1px solid #bae6fd;
    box-shadow: 0 2px 6px rgba(0,0,0,0.65);
    white-space: nowrap;
  }}
</style>
</head>
<body>

<!-- ==================== SLIDE 1: HERO COVER ==================== -->
<div class="slide">
  <div style="display:flex; justify-content:space-between; align-items:center;">
    <span class="badge" style="font-size:8.5pt; padding:4px 10px;">НИТУ МИСИС • ПРЕЗЕНТАЦИЯ ДЛЯ ДИРЕКТОРА ИНСТИТУТА</span>
    <span style="font-size:8.5pt; color:#7dd3fc; font-weight:700;">TRL / УГТ 3–4  •  ROBO I + ROBOSTUDIO V9</span>
  </div>

  <div class="g2-img" style="align-items:center; flex:1; margin:8px 0;">
    <div style="display:flex; flex-direction:column; gap:10px;">
      <div style="font-size:23pt; font-weight:900; line-height:1.15; color:#ffffff;">
        Платформа <span style="color:#38bdf8;">Robo I</span> &amp; <span style="color:#34d399;">RoboStudio V9</span>
      </div>
      <div style="font-size:12pt; font-weight:600; color:#e2e8f0; line-height:1.32;">
        Модульный 6-осевой робот-манипулятор, облачная лаборатория удалённого доступа к реальному «железу» и ИИ-модернизация производств
      </div>
      <div class="card card-cyan" style="padding:10px 12px;">
        <ul style="margin-left:14px;">
          <li><strong>Для института:</strong> 10 реальных ИИ-стендов по цене 1 кобота + глобальная онлайн-платформа обучения на физических роботах (ROS / Python / AI).</li>
          <li><strong>Для заводов:</strong> плата и модули <strong>Smart Retrofit</strong> — превращение старых ручных станков/роботов в ИИ-ячейки с экономией &gt;85%.</li>
          <li><strong>Готовность:</strong> действующий стенд, своя плата V4 (KiCad), ПО RoboStudio V9 с кластером Raspberry Pi и 2 письма от индустрии.</li>
        </ul>
      </div>
      <div style="font-size:8.8pt; color:#94a3b8; line-height:1.4;">
        <strong>Автор:</strong> Авад Фатхи Абделмонем Мохамед Ахмед &nbsp;|&nbsp; 4 курс, бакалавриат, ИКН (каф. ИКТ)
      </div>
    </div>

    <div class="img-box" style="height:112mm;">
      <img src="{img_hero}" alt="Robo I 3D Arm">
      <div class="img-cap">Модульный 6-DOF манипулятор Robo I с 3D-печатной кинематикой и схватом</div>
    </div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 2: 3 STRATEGIC PILLARS ==================== -->
<div class="slide">
  {hdr(2, "СТРАТЕГИЧЕСКОЕ ВИДЕНИЕ", "Три уровня ценности проекта для НИТУ МИСИС и индустрии", "Почему платформа Robo I + RoboStudio V9 объединяет лабораторию, онлайн-образование и реальный завод")}
  <div class="s-body">
    <div class="g3" style="flex:1; margin-bottom:8px;">
      <div class="card card-cyan" style="display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div class="c-title"><span class="badge">УРОВЕНЬ 1</span> Учебная лаборатория в вузе</div>
          <p style="margin-bottom:6px;">Решает проблему дефицита «железа»: 90% студентов учатся только на виртуальных экранах из-за цены коботов (0,5–2+ млн ₽).</p>
          <ul>
            <li><strong>15–100 тыс. ₽ за 1 манипулятор</strong> (в зависимости от типа и мощности приводов) — значительно дешевле одного закрытого промышленного робота.</li>
            <li><strong>Полная открытость:</strong> студенты изучают 3D CAD, пайку платы V4 (KiCad), прошивку ESP32 и нейросети.</li>
            <li><strong>Ремонт за 15 минут:</strong> ЗИП-детали печатаются прямо в аудитории.</li>
          </ul>
        </div>
        <div style="font-size:8pt; color:#7dd3fc; font-weight:700; margin-top:6px;">✓ Уже работает на кафедре (УГТ 3–4)</div>
      </div>

      <div class="card card-green" style="display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div class="c-title"><span class="badge badge-g">УРОВЕНЬ 2</span> Онлайн-лаборатория мира (Cloud Lab)</div>
          <p style="margin-bottom:6px;"><strong>Выход за стены аудитории:</strong> студенты из других городов РФ и стран мира подключаются к нашим роботам в МИСИС онлайн.</p>
          <ul>
            <li><strong>Симуляция на реальном железе:</strong> код на <strong>Python / ROS</strong> и обученные модели запускаются на физическом роботе через кластер Raspberry Pi.</li>
            <li><strong>Реальная физика без Sim-to-Real разрыва:</strong> настоящий шум, освещение, люфты и живое видео с 3 камер.</li>
            <li><strong>Сетевое партнёрство:</strong> выделенные квоты доступа для дружественных вузов.</li>
          </ul>
        </div>
        <div style="font-size:8pt; color:#6ee7b7; font-weight:700; margin-top:6px;">★ Фундамент уже встроен в RoboStudio V9 (Dual-Pi)</div>
      </div>

      <div class="card card-amber" style="display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div class="c-title"><span class="badge badge-a">УРОВЕНЬ 3</span> Умный ретрофит заводов</div>
          <p style="margin-bottom:6px;">Модернизация уже стоящих на заводах роботов с ручным или жёстким шаблонным управлением.</p>
          <ul>
            <li><strong>Комплект «плата + энкодеры + камеры»:</strong> надевается на старый манипулятор вместо покупки нового.</li>
            <li><strong>Обучение «показом» за 15–30 минут:</strong> без переписывания кода ПЛК и вызова дорогих интеграторов.</li>
            <li><strong>Экономия &gt;85% времени и бюджета</strong> предприятия на автоматизацию участков.</li>
          </ul>
        </div>
        <div style="font-size:8pt; color:#fde68a; font-weight:700; margin-top:6px;">★ Масштабируется под любые промышленные линии и приводы</div>
      </div>
    </div>

    <div class="g4">
      <div class="kpi"><div class="kpi-val">6–10×</div><div class="kpi-lbl">Дешевле закрытых коботов</div></div>
      <div class="kpi"><div class="kpi-val">45 мин</div><div class="kpi-lbl">От калибровки до запуска ИИ</div></div>
      <div class="kpi"><div class="kpi-val">30 FPS</div><div class="kpi-lbl">Синхронизация 3 камер (MJPG)</div></div>
      <div class="kpi"><div class="kpi-val">Dual-Pi</div><div class="kpi-lbl">Удалённый кластер в V9</div></div>
    </div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 3: 6-DOF EXPLODED MECHANICS ==================== -->
<div class="slide">
  {hdr(3, "АППАРАТНАЯ ОСНОВА", "Разборная 6-осевая механика Robo I (Open Hardware)", "Прозрачная модульная конструкция без скрытых узлов — идеальный объект для инженерии и CAD")}
  <div class="s-body">
    <div class="g2-img" style="height:108mm;">
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="card">
          <div class="c-title"><span class="badge">6 DOF</span> Полная кинематическая цепь</div>
          <ul>
            <li><strong>J1 Основание (360°):</strong> поворот турели, опора с крепежом к столу.</li>
            <li><strong>J2 Плечо + J3 Локоть:</strong> высокий крутящий момент (30 кг·см, STS3215), силовой вылет.</li>
            <li><strong>J4 Тангаж + J5 Крен кисти:</strong> точное позиционирование инструмента/захвата.</li>
            <li><strong>J6 Захват + крепление Wrist Cam:</strong> сменный 2-пальцевый схват и кронштейн камеры.</li>
          </ul>
        </div>
        <div class="card card-cyan">
          <div class="c-title"><span class="badge">ПРОИЗВОДСТВО</span> Готово к 3D-печати на кафедре</div>
          <ul>
            <li><strong>Материал:</strong> PETG / CF-PETG (усиленный углеволокном), стандартный крепёж M3.</li>
            <li><strong>13 STL-деталей:</strong> студент сам печатает запчасти и понимает нагрузки на узлы.</li>
            <li><strong>Адаптивность:</strong> легко модифицируется под учебные задания или захват заводских деталей.</li>
          </ul>
        </div>
      </div>
      <div class="img-box">
        <img src="{img_exp}" alt="Exploded CAD">
        <div class="img-cap">Разнесённая 3D-сборка реальных STL-моделей манипулятора: 6 приводов и силовые звенья</div>
      </div>
    </div>
    <div class="banner">Педагогический и инженерный эффект: студенты изучают конструирование узлов и кинематику на живой разборной машине.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 4: JOINT SENSING & 6 LAYERS ==================== -->
<div class="slide">
  {hdr(4, "СЕНСОРИКА И ТОЧНОСТЬ", "Внутренняя архитектура шарнира и бесконтактные энкодеры AS5600", "Как достигается плавность 100 Гц и защита от износа при обучении роботов показом")}
  <div class="s-body">
    <div class="g2" style="height:108mm;">
      <div class="img-box" style="padding:0;">
        {svg_6layer_motor()}
      </div>
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="img-box" style="height:66mm;">
          <img src="{img_enc}" alt="AS5600 Macro">
          <div class="img-cap">Бесконтактный магнитный энкодер AS5600 внутри задающего шарнира (Leader)</div>
        </div>
        <div class="card card-cyan" style="flex:1;">
          <div class="c-title"><span class="badge">НОВОЕ В LEADER</span> Безлюфтовая обратная связь</div>
          <ul>
            <li><strong>12-битное разрешение (4096 тиков/оборот):</strong> точность 0.088° на частоте 100 Гц по <code>ESP32-C3</code>.</li>
            <li><strong>Нулевое сопротивление руки оператора:</strong> задающий манипулятор (Leader) не имеет редукторов — движение лёгкое и естественное.</li>
            <li><strong>Фильтрация OneEuro + EMA:</strong> программно гасит дрожь рук и ограничивает шаг (&le;45 тиков/цикл), защищая приводы.</li>
          </ul>
        </div>
      </div>
    </div>
    <div class="banner">Встроенная диагностика магнита (AGC) в RoboStudio V9 мгновенно подсказывает студенту точный зазор при сборке.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 5: CUSTOM V4 PCB ==================== -->
<div class="slide">
  {hdr(5, "СХЕМОТЕХНИКА", "Авторская 4-слойная плата питания и управления V4 (KiCad)", "Отечественная открытая электроника: база как для учебных роботов, так и для заводского ретрофита")}
  <div class="s-body">
    <div class="g2-img" style="height:108mm;">
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="card">
          <div class="c-title"><span class="badge">СИЛОВАЯ ЧАСТЬ</span> Стабильность под нагрузкой</div>
          <ul>
            <li><strong>Силовой Buck-преобразователь 5V / 8A:</strong> уверенно питает все 6 сервоприводов одновременно без просадок при пиковых захватах.</li>
            <li><strong>LC-фильтрация и звёздная земля:</strong> разделение силовой и цифровой «земли» полностью убирает помехи АЦП и срывы пакетов.</li>
            <li><strong>Защита по питанию и шине:</strong> TVS-диоды, защита от переполюсовки и обратных токов при торможении.</li>
          </ul>
        </div>
        <div class="card card-green">
          <div class="c-title"><span class="badge badge-g">СЕРДЦЕ РЕТРОФИТА</span> Универсальный контроллер</div>
          <ul>
            <li><strong>МК ESP32-S3 (Wi-Fi / USB / UART / I2C):</strong> единая точка подключения энкодеров AS5600, шины приводов 1 Мбод и ПК.</li>
            <li><strong>Трамплин к промышленной плате:</strong> следующая ревизия добавляет интерфейсы CAN-FD / RS485 для подключения к действующим заводским приводам и станкам.</li>
          </ul>
        </div>
      </div>
      <div class="img-box">
        <img src="{img_pcb}" alt="V4 KiCad PCB">
        <div class="img-cap">Реальный 3D-рендер разработанной в KiCad печатной платы V4 (ESP32-S3 + 5V/8A)</div>
      </div>
    </div>
    <div class="banner">Студенты ИКН изучают реальную трассировку, разводку питания и защиту интерфейсов по открытому проекту в KiCad.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 6: WORKBENCH & 3-CAM VISION ==================== -->
<div class="slide">
  {hdr(6, "ЖИВОЙ СТЕНД И ЗРЕНИЕ", "Телеуправление Leader–Follower и синхронизация 3 камер", "Реальный действующий стенд в работе: сбор мультимодальных датасетов без задержки")}
  <div class="s-body">
    <div class="g2-wide" style="height:108mm;">
      <div style="display:flex; flex-direction:column; gap:8px;">
        <div class="img-box" style="height:76mm;">
          <img src="{img_bench}" alt="Dual Arm Workbench">
          <div class="img-cap">Реальный прототип: Leader-манипулятор, Follower-робот, захват синего куба и тестовая тарелка</div>
        </div>
        <div class="card card-cyan" style="flex:1;">
          <div class="c-title"><span class="badge">ТЕЛЕУПРАВЛЕНИЕ</span> Калибровка нуля в 1 клик</div>
          <p>Автоматическое выравнивание осей Leader ↔ Follower и запись траекторий с частотой до <strong>100 Гц</strong> без лагов и рассинхрона.</p>
        </div>
      </div>

      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:7px;">
        <div class="img-box" style="height:34mm;">
          <img src="{img_top}" alt="Top Cam">
          <div class="callout-pill" style="top:6px; left:6px;">1. Top Cam — обзор сцены</div>
        </div>
        <div class="img-box" style="height:34mm;">
          <img src="{img_wrist}" alt="Wrist Cam">
          <div class="callout-pill" style="top:6px; left:6px;">2. Wrist Cam — точное наведение схвата</div>
        </div>
        <div class="img-box" style="height:34mm;">
          <img src="{img_front}" alt="Front Cam">
          <div class="callout-pill" style="top:6px; left:6px;">3. Front Cam — глубина и контроль высоты</div>
        </div>
      </div>
    </div>
    <div class="banner">Синхронные кадры с 3 камер (640×480 @ 30 FPS MJPG) и углы 6 осей формируют готовый датасет для нейросети.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 7: ROBOSTUDIO V9 SOFTWARE + LEROBOT ==================== -->
<div class="slide">
  {hdr(7, "ПРОГРАММНОЕ ОБЕСПЕЧЕНИЕ", "Единый центр управления RoboStudio V9 & конвейер ИИ LeRobot", "Собственная десктоп-среда на Python: от настройки сервоприводов до обучения моделей ACT и Diffusion")}
  <div class="s-body">
    <div class="g2" style="height:108mm;">
      <div style="display:flex; flex-direction:column; gap:6px;">
        <div class="img-box" style="height:82mm;">
          <img src="{img_v9_main}" alt="RoboStudio V9 Main">
          <div class="callout-pill" style="top:8px; left:10px;">① RoboStudio V9 — Управление и E-STOP</div>
          <div class="callout-pill" style="bottom:8px; left:10px;">② Живые 12-бит шкалы осей J1–J6</div>
        </div>
        <div class="card">
          <p><strong>Полный цикл без сторонних утилит:</strong> ID-программатор STS3215, прошивка ESP32, калибровка Min/Max в EEPROM и запись траекторий.</p>
        </div>
      </div>

      <div style="display:flex; flex-direction:column; gap:6px;">
        <div class="img-box" style="height:82mm;">
          <img src="{img_lerobot}" alt="LeRobot Tab">
          <div class="callout-pill" style="top:8px; left:10px;">③ Сбор датасетов + тест 3 камер</div>
          <div class="callout-pill" style="bottom:8px; right:10px;">④ Обучение ACT и Run Autonomous Policy</div>
        </div>
        <div class="card card-green">
          <p><strong>Собственный плагин <code>esp32_as5600_leader</code>:</strong> встроенная интеграция с <code>LeRobot</code>, пресеты обучения (5k–25k шагов) и автозапуск политики.</p>
        </div>
      </div>
    </div>
    <div class="banner">Ключевой результат V9: студент или рабочий запускает обучение реальной ИИ-модели по нажатию кнопки, без ручной борьбы с консолью.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 8: NEW IN V9 — REMOTE DUAL-PI CLUSTER ==================== -->
<div class="slide">
  {hdr(8, "ПРОРЫВ ВЕРСИИ V9 #1", "Реализованный модуль удалённого кластера Raspberry Pi", "Мост к онлайн-лаборатории и цеховым ячейкам: беспроводное управление несколькими роботами из одного окна")}
  <div class="s-body">
    <div class="g2-img" style="height:108mm;">
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="card card-cyan">
          <div class="c-title"><span class="badge">УЖЕ РАБОТАЕТ В V9</span> Dual-Pi AI Cluster</div>
          <ul>
            <li><strong>Независимые узлы Pi 1 &amp; Pi 2 (SSH / Wi-Fi):</strong> одновременное управление двумя и более манипуляторами по сети (<code>192.168.1.x</code>).</li>
            <li><strong>Распределённый инференс 30 Hz:</strong> лёгкий Raspberry Pi на роботе снимает камеры и крутит моторы, а GPU-сервер мгновенно считает действия нейросети!</li>
          </ul>
        </div>
        <div class="card">
          <div class="c-title"><span class="badge badge-p">АВТОМАТИЗАЦИЯ</span> Деплой в 1 клик</div>
          <ul>
            <li>Автоматический поиск устройств в локальной сети, проверка питания и троттлинга.</li>
            <li>Предпросмотр 2–3 живых камер с каждого удалённого узла прямо в интерфейсе.</li>
            <li>Удалённая загрузка обученных моделей и файлов калибровки, старт/стоп обоих роботов одновременно.</li>
          </ul>
        </div>
      </div>

      <div class="img-box">
        <img src="{img_v9_pi}" alt="RoboStudio V9 Dual Pi">
        <div class="callout-pill" style="top:10px; left:10px;">① Узел Pi 1 (Arm A) по Wi-Fi</div>
        <div class="callout-pill" style="top:10px; right:10px;">② Узел Pi 2 (Arm B) по Wi-Fi</div>
        <div class="callout-pill" style="bottom:32px; left:10px;">③ Живой видеопоток с камер + деплой моделей</div>
        <div class="img-cap">Реальный скриншот новой вкладки «Remote Dual-Pi AI Cluster» в RoboStudio V9</div>
      </div>
    </div>
    <div class="banner">Этот модуль V9 уже доказывает техническую готовность к удалённому интернет-управлению парком роботов института.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 9: NEW IDEA #1 — GLOBAL CLOUD PHYSICAL LAB ==================== -->
<div class="slide">
  {hdr(9, "ПРОРЫВ ВЕРСИИ V9 #2 (НОВАЯ ИДЕЯ)", "Глобальная онлайн-лаборатория реального «железа» (НИТУ МИСИС)", "Не просто виртуальный симулятор — удалённое тестирование кода (ROS / Python) и ИИ на настоящих роботах 24/7")}
  <div class="s-body" style="gap:7px;">
    <div class="g2-img" style="height:75mm;">
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:6px;">
        <div class="card card-green" style="padding:7px 10px;">
          <div class="c-title" style="font-size:10pt;"><span class="badge badge-g">ГЛАВНАЯ ИДЕЯ</span> Реальная физика вместо симуляции</div>
          <ul style="font-size:8.4pt;">
            <li style="font-size:8.4pt; margin-bottom:2px;"><strong>Без разрыва Sim-to-Real:</strong> в симуляторе нет реальных бликов, трения и шума энкодеров — здесь код работает на <strong>физическом роботе в МИСИС!</strong></li>
            <li style="font-size:8.4pt; margin-bottom:0;"><strong>Обучил в симуляции ➔ проверил вживую:</strong> студент тренирует ИИ на ноутбуке и запускает его онлайн на стенде через веб-шлюз.</li>
          </ul>
        </div>
        <div class="card card-cyan" style="padding:7px 10px;">
          <div class="c-title" style="font-size:10pt;"><span class="badge">МАСШТАБ</span> Магнит для вузов РФ и мира</div>
          <ul style="font-size:8.4pt;">
            <li style="font-size:8.4pt; margin-bottom:2px;">Выделенный доступ для университетов без собственных робо-классов (сетевые программы, хакатоны, международные квоты).</li>
            <li style="font-size:8.4pt; margin-bottom:0;">Поддержка <strong>Python</strong> и <strong>ROS / ROS 2</strong> с трансляцией 3 камер и телеметрией.</li>
          </ul>
        </div>
      </div>

      <div class="img-box" style="height:75mm;">
        <img src="{img_cloud}" alt="Remote Cloud Robotics Lab">
        <div class="img-cap">Онлайн-доступ к реальным физическим роботам НИТУ МИСИС 24/7 для студентов со всего мира</div>
      </div>
    </div>

    {svg_cloud_pipeline()}
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 10: NEW IDEA #2 — SMART INDUSTRIAL RETROFIT ==================== -->
<div class="slide">
  {hdr(10, "ПРОРЫВ ВЕРСИИ V9 #3 (НОВАЯ ИДЕЯ)", "Интеллектуальный ретрофит действующих машин на заводах", "Собственная плата + датчики + камеры превращают старые ручные и «глупые» манипуляторы в ИИ-ячейки")}
  <div class="s-body" style="gap:7px;">
    <div class="g2-img" style="height:72mm;">
      <div class="img-box" style="height:72mm;">
        <img src="{img_retrofit}" alt="Industrial Smart Retrofit">
        <div class="img-cap">Ретрофит: старый манипулятор ➔ наш комплект (плата + энкодеры + камеры) ➔ ИИ-ячейка</div>
      </div>

      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:7px;">
        <div class="card card-amber">
          <div class="c-title"><span class="badge badge-a">РЕАЛЬНАЯ БОЛЬ ЗАВОДОВ</span> Почему это купят?</div>
          <p>На заводах РФ работают тысячи исправных механических рук, погрузчиков и конвейеров с ручным или жёстким шаблонным управлением. Смещённая деталь вызывает брак, а покупка нового ИИ-кобота стоит <strong>1,5–2+ млн ₽</strong>.</p>
        </div>
        <div class="card card-cyan">
          <div class="c-title"><span class="badge">НАШЕ РЕШЕНИЕ</span> Мозг ИИ на любую старую руку</div>
          <ul>
            <li>Устанавливаем <strong>нашу плату сопряжения V4+</strong>, энкодеры обратной связи <code>AS5600</code> и 2–3 промышленные камеры.</li>
            <li>Оператор за <strong>15–30 минут</strong> показывает операцию — нейросеть <code>ACT/VLA</code> заменяет жёсткий скрипт и сама находит детали, экономя сотни часов переналадки!</li>
          </ul>
        </div>
      </div>
    </div>

    {svg_retrofit_pipeline()}
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 11: 3-TIER ACTUATOR SCALABILITY ==================== -->
<div class="slide">
  {hdr(11, "АРХИТЕКТУРНАЯ ГИБКОСТЬ", "Единый ИИ-стек для 3 уровней приводов: от парты до цеха", "ПО RoboStudio V9 аппаратно независимо — алгоритмы переносятся с учебного стенда на мощный станок")}
  <div class="s-body">
    <div class="g3" style="flex:1; margin-bottom:10px;">
      <div class="card card-cyan">
        <div class="c-title"><span class="badge">УРОВЕНЬ 1 (ТЕКУЩИЙ)</span> Шинные сервоприводы</div>
        <p style="color:#7dd3fc; font-weight:700; margin-bottom:6px;">Feetech STS3215 • UART 1 Мбод</p>
        <ul>
          <li><strong>Полезная нагрузка:</strong> до 0.5–1 кг, питание 5–12В.</li>
          <li><strong>Сценарий:</strong> учебные классы вузов и колледжей, лабораторные стенды, онлайн Cloud Lab, лёгкая настольная сортировка.</li>
          <li><strong>Преимущество:</strong> минимальная себестоимость и полная безопасность в аудитории (УГТ 3–4 уже готов).</li>
        </ul>
      </div>

      <div class="card">
        <div class="c-title"><span class="badge badge-p">УРОВЕНЬ 2 (ЦЕХОВОЙ)</span> Шаговые + энкодеры</div>
        <p style="color:#a5b4fc; font-weight:700; margin-bottom:6px;">Closed-Loop Stepper • CAN / RS485</p>
        <ul>
          <li><strong>Полезная нагрузка:</strong> 2–5 кг, высокая точность и ресурс.</li>
          <li><strong>Сценарий:</strong> станочные погрузчики, сборочные линии малых серий и лабораторные полупромышленные ячейки.</li>
          <li><strong>Переход:</strong> наша интерфейсная плата адаптирует сигналы Step/Dir или CANopen под единый протокол RoboStudio.</li>
        </ul>
      </div>

      <div class="card card-green">
        <div class="c-title"><span class="badge badge-g">УРОВЕНЬ 3 (ИНДУСТРИЯ)</span> BLDC FOC + редукторы</div>
        <p style="color:#6ee7b7; font-weight:700; margin-bottom:6px;">QDD / Волновые • CAN-FD / EtherCAT</p>
        <ul>
          <li><strong>Полезная нагрузка:</strong> 5–15+ кг, промышленный класс защиты.</li>
          <li><strong>Сценарий:</strong> комплект <strong>Smart Retrofit</strong> на существующие заводские манипуляторы и коботы.</li>
          <li><strong>Эффект:</strong> обученная в лаборатории или симуляции модель ИИ переносится на заводской привод без смены логики.</li>
        </ul>
      </div>
    </div>

    <div class="card">
      <table>
        <thead>
          <tr><th>Критерий</th><th>Уровень 1 (Учебный стенд)</th><th>Уровень 2 (Малая автоматизация)</th><th>Уровень 3 (Заводской Smart Retrofit)</th></tr>
        </thead>
        <tbody>
          <tr class="hl"><td>ИИ-мозг и сбор данных</td><td colspan="3" style="text-align:center;">Единая платформа RoboStudio V9 (LeRobot ACT / Diffusion / ROS-бридж / Raspberry Pi кластер)</td></tr>
          <tr><td>Электроника</td><td>Плата V4 (ESP32-S3, 5V/8A)</td><td>Плата V4+ (Изолированный RS485/CAN)</td><td>Пром-контроллер V5 (CAN-FD / EtherCAT + 24–48В)</td></tr>
          <tr><td>Стоимость развёртывания</td><td>14,5–58 тыс. ₽ (готов сейчас)</td><td>120–250 тыс. ₽</td><td>В 5–10× дешевле нового промышленного кобота</td></tr>
        </tbody>
      </table>
    </div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 12: VALUE FOR INSTITUTE & PARTNERS ==================== -->
<div class="slide">
  {hdr(12, "ВНЕДРЕНИЕ В НИТУ МИСИС", "Ценность для Института компьютерных наук и подтверждение рынка", "Готовый практикум + международная онлайн-витрина + действующие индустриальные партнёры")}
  <div class="s-body">
    <div class="g2" style="flex:1; margin-bottom:10px;">
      <div class="card card-cyan">
        <div class="c-title"><span class="badge">ДЛЯ ДИРЕКТОРА ИНСТИТУТА (KPI)</span></div>
        <ul>
          <li><strong>Импортонезависимая лаборатория ИИ и робототехники:</strong> оснащение класса на 10 рабочих постов без закупки дорогого закрытого импорта.</li>
          <li><strong>Новый центр притяжения (Remote Cloud Lab):</strong> студенты МИСИС, других вузов РФ и мира получают 24/7 онлайн-доступ к реальным физическим роботам (Python / ROS / AI).</li>
          <li><strong>Рост публикаций и побед в конкурсах:</strong> база для выпускных квалификационных работ («Стартап как диплом»), ВИК 26/27, ФСИ «Старт-1» (до 5 млн ₽) и статей ВАК/Scopus.</li>
          <li><strong>Отсутствие рисков для вуза:</strong> безопасное питание, открытая документация, ремонт деталей за 15 минут.</li>
        </ul>
      </div>

      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="card card-green">
          <div class="c-title"><span class="badge badge-g">ПОДТВЕРЖДЁННЫЙ СПРОС</span> Реальные письма о заинтересованности</div>
          <ul>
            <li><strong>ООО «ЭСКПМ ИНЖИНИРИНГ»</strong> (Санкт-Петербург): заинтересовано в применении комплекса для прототипирования роботизированных операций, автоматизации процессов и обучения инженеров.</li>
            <li><strong>ООО «АЕРИС»</strong>: заинтересовано в интеграции 6-осевого манипулятора в ассистивные и реабилитационные комплексы.</li>
            <li><strong>Кафедра ИКТ (НИТУ МИСИС):</strong> официальная поддержка участия проекта в федеральных конкурсах.</li>
          </ul>
        </div>

        <div class="card card-amber">
          <div class="c-title"><span class="badge badge-a">ПРЕДЛОЖЕНИЕ О ПИЛОТЕ</span> Запуск за 30 дней</div>
          <p>Готовы развернуть пилотный демонстрационный пост (<strong>2 стенда + кластер Raspberry Pi + веб-доступ</strong>) на кафедре ИКТ для апробации студентами и запуска удалённой лаборатории.</p>
        </div>
      </div>
    </div>
    <div class="banner">Мост «Университет — Индустрия»: МИСИС готовит инженеров на открытом стеке, а компании получают дешёвый путь к ИИ-модернизации линий.</div>
  </div>
  {ftr()}
</div>

<!-- ==================== SLIDE 13: ROADMAP & LIVE DEMO ==================== -->
<div class="slide">
  {hdr(13, "ДОРОЖНАЯ КАРТА И ДЕМОНСТРАЦИЯ", "План развития 2026–2027 и готовность к живому показу", "От действующего прототипа V9 (УГТ 3–4) к серийным ретрофит-модулям и онлайн-платформе")}
  <div class="s-body">
    <div class="g3" style="flex:1; margin-bottom:10px;">
      <div class="card card-cyan">
        <div class="c-title"><span class="badge">ЭТАП 1 • ЗИМА 2026–2027</span></div>
        <p style="font-weight:700; color:#7dd3fc; margin-bottom:5px;">Облачный шлюз МИСИС и ROS-мост</p>
        <ul>
          <li>Добавление веб-очереди и ROS-бриджа поверх готового кластера <code>Raspberry Pi</code> в RoboStudio V9.</li>
          <li>Запуск тестового удалённого доступа к 2 физическим роботам для студентов института.</li>
          <li>Подача заявки на регистрацию ПО в Роспатенте и участие в полуфинале <strong>ВИК 26/27</strong> и программе <strong>«Академия инноваторов»</strong>.</li>
        </ul>
      </div>

      <div class="card card-green">
        <div class="c-title"><span class="badge badge-g">ЭТАП 2 • ВЕСНА 2027</span></div>
        <p style="font-weight:700; color:#6ee7b7; margin-bottom:5px;">Плата ретрофита V5 и УГТ 5</p>
        <ul>
          <li>Проектирование промышленной версии платы (CAN / RS485, оптоизоляция) для подключения к существующим старым манипуляторам.</li>
          <li>Полевое тестирование с <strong>ООО «ЭСКПМ ИНЖИНИРИНГ»</strong> и <strong>ООО «АЕРИС»</strong>.</li>
          <li>Подготовка заявки на гранты <strong>«Старт-1» / «Новатор Москвы»</strong> и защита ВКР.</li>
        </ul>
      </div>

      <div class="card card-amber">
        <div class="c-title"><span class="badge badge-a">ЭТАП 3 • 2027+</span></div>
        <p style="font-weight:700; color:#fde68a; margin-bottom:5px;">Межвузовская сеть и индустрия</p>
        <ul>
          <li>Масштабирование онлайн-лаборатории МИСИС на российские и зарубежные вузы-партнёры.</li>
          <li>Мелкосерийный выпуск лабораторных наборов <strong>Robo I</strong> и коммерческих комплектов <strong>Smart Retrofit</strong>.</li>
          <li>Интеграция мультимодальных VLA-моделей и голосовых инструкций для оператора цеха.</li>
        </ul>
      </div>
    </div>

    <div class="card card-cyan" style="display:flex; justify-content:space-between; align-items:center; padding:11px 16px;">
      <div>
        <div style="font-size:12pt; font-weight:800; color:#ffffff;">Готовы к 15-минутной живой демонстрации прямо в лаборатории или кабинете</div>
        <div style="font-size:9pt; color:#cbd5e1; margin-top:3px;">
          Покажем: ① Телеуправление Leader–Follower &nbsp;•&nbsp; ② Автономный захват ИИ (ACT + 3 камеры) &nbsp;•&nbsp; ③ Удалённый запуск на кластере Raspberry Pi
        </div>
      </div>
      <div style="text-align:right; font-size:9pt; color:#7dd3fc; font-weight:700; white-space:nowrap;">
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
