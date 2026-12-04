# -*- coding: utf-8 -*-
r"""
PRESENTATION UPGRADE V3 — Authentic, Industrial-Grade 14-Slide 16:9 Trilingual Builder (EN / RU / AR)
Outputs:
  - D:\projekt\ARM\DOS\Robo_I_Presentation_EN_V3.pdf
  - D:\projekt\ARM\DOS\Robo_I_Presentation_RU_V3.pdf
  - D:\projekt\ARM\DOS\Robo_I_Presentation_AR_V3.pdf

All 5 Mandatory V3 Upgrades Implemented:
1. Slide 1 & 3: Re-rendered 01_real_arm_hero_v3.png with wide-open gripper jaws, zero mesh clipping (15.9 mm verified 3D clearance), lighter charcoal/gunmetal link shading & cyan/white rim lighting.
2. Slide 4: High-contrast 6-Layer Motor & Joint Exploded Breakdown (Vector SVG blueprint L1..L6 + 6 matched explanation cards).
3. Kept Beloved Authentic Assets:
   - Slide 6: Real KiCad 10 3D render of V4.kicad_pcb (ESP32-S3 + TPS54560 5V/8A Buck + Star Grounding).
   - Slide 7: Real dual-arm workbench photo.
   - Slide 8: Real 3-camera synchronized frames (Top, Wrist with blue cube, Front).
   - Slide 9: Real Robo_I_Studio_V7.2 screenshot with 4 sleek translated numbered callout overlays (①..④).
4. Slide 11: Heavily upgraded Industrial Deployment Blueprint (Lab-to-Factory 15-min retasking bridge + 4 concrete industrial verticals + 4 ROI KPIs).
5. Slide 12 (NEW): Hardware-Agnostic Drive Scalability across 3 Actuator Tiers (STS3215 UART -> Closed-Loop Stepper NEMA 17/23 CAN/RS485 -> BLDC QDD/Harmonic FOC CAN-FD/EtherCAT) + comparison matrix.
"""

import os
import shutil
import subprocess
import pymupdf

DOS_DIR = r"D:\projekt\ARM\DOS"
AUTH_DIR = os.path.join(DOS_DIR, "images_authentic")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

src_top_cube = r"D:\projekt\ARM\Robo_I_Studio_V7.2\exports\dataset_preview\so101_pick_place_v3_clean_top_preview.png"
if os.path.exists(src_top_cube):
    shutil.copy2(src_top_cube, os.path.join(AUTH_DIR, "real_cam_top_cube.png"))


def ltr(s):
    return f'<span class="ltr" dir="ltr">{s}</span>'


def make_6layer_motor_svg():
    """
    UPGRADE 2: Crystal-clear engineering Vector SVG showing a Joint & Actuator Assembly
    opened layer-by-layer along a central exploded axis (L1 through L6).
    Uses pure technical blueprint labels inside SVG so zero RTL/BiDi issues ever occur.
    """
    return """
    <svg viewBox="0 0 560 468" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" style="direction:ltr; background:#060c1a; display:block;">
      <defs>
        <pattern id="grid4" width="22" height="22" patternUnits="userSpaceOnUse">
          <path d="M 22 0 L 0 0 0 22" fill="none" stroke="rgba(56,189,248,0.07)" stroke-width="1"/>
        </pattern>
        <linearGradient id="hsgG" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#1e293b"/>
          <stop offset="50%" stop-color="#334155"/>
          <stop offset="100%" stop-color="#1e293b"/>
        </linearGradient>
        <linearGradient id="steelG" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#64748b"/>
          <stop offset="48%" stop-color="#f1f5f9"/>
          <stop offset="100%" stop-color="#475569"/>
        </linearGradient>
        <linearGradient id="gearG" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#92400e"/>
          <stop offset="50%" stop-color="#fbbf24"/>
          <stop offset="100%" stop-color="#b45309"/>
        </linearGradient>
        <linearGradient id="copperG" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#9a3412"/>
          <stop offset="50%" stop-color="#fb923c"/>
          <stop offset="100%" stop-color="#7c2d12"/>
        </linearGradient>
      </defs>

      <rect width="560" height="468" fill="url(#grid4)"/>

      <!-- Header Blueprint Tag -->
      <rect x="14" y="10" width="532" height="24" rx="5" fill="rgba(15,23,42,0.9)" stroke="rgba(56,189,248,0.35)" stroke-width="1"/>
      <text x="280" y="26" text-anchor="middle" fill="#38bdf8" font-family="Inter,sans-serif" font-size="10.5" font-weight="800" letter-spacing="0.8">EXPLODED JOINT &amp; ACTUATOR ARCHITECTURE — 6 INTERNAL LAYERS (L1 → L6)</text>

      <!-- Exploded Center Axis & Alignment Rails -->
      <line x1="215" y1="40" x2="215" y2="456" stroke="#38bdf8" stroke-width="1.5" stroke-dasharray="6,4" opacity="0.7"/>
      <line x1="135" y1="68" x2="135" y2="425" stroke="#64748b" stroke-width="1" stroke-dasharray="3,4" opacity="0.45"/>
      <line x1="295" y1="68" x2="295" y2="425" stroke="#64748b" stroke-width="1" stroke-dasharray="3,4" opacity="0.45"/>

      <!-- ==================== LAYER 1: OUTER STRUCTURAL HOUSING ==================== -->
      <g>
        <path d="M 118 48 L 312 48 L 324 62 L 324 94 L 286 94 L 286 74 L 144 74 L 144 94 L 106 94 L 106 62 Z"
              fill="url(#hsgG)" stroke="#38bdf8" stroke-width="1.8"/>
        <!-- M3 Bolt Bosses & Spline Horn Seat -->
        <circle cx="124" cy="64" r="4" fill="#0f172a" stroke="#94a3b8" stroke-width="1.2"/>
        <circle cx="306" cy="64" r="4" fill="#0f172a" stroke="#94a3b8" stroke-width="1.2"/>
        <ellipse cx="215" cy="58" rx="34" ry="7" fill="#0f172a" stroke="#38bdf8" stroke-width="1.4"/>
        <!-- Callout L1 -->
        <line x1="324" y1="70" x2="358" y2="70" stroke="#38bdf8" stroke-width="1.6"/>
        <rect x="358" y="54" width="188" height="32" rx="6" fill="rgba(6,182,212,0.16)" stroke="#38bdf8" stroke-width="1.4"/>
        <text x="370" y="68" fill="#38bdf8" font-family="Inter,sans-serif" font-size="10.5" font-weight="900">L1 • STRUCTURAL HOUSING</text>
        <text x="370" y="80" fill="#cbd5e1" font-family="Inter,sans-serif" font-size="9" font-weight="600">CF-PETG / CNC Aluminum Shell</text>
      </g>

      <!-- ==================== LAYER 2: PRECISION BALL BEARINGS ==================== -->
      <g>
        <!-- Outer & Inner Steel Races -->
        <ellipse cx="215" cy="128" rx="74" ry="18" fill="url(#steelG)" stroke="#e2e8f0" stroke-width="1.6"/>
        <ellipse cx="215" cy="128" rx="52" ry="12" fill="#091122" stroke="#cbd5e1" stroke-width="1.4"/>
        <ellipse cx="215" cy="128" rx="32" ry="7.5" fill="url(#steelG)" stroke="#f8fafc" stroke-width="1.3"/>
        <!-- Steel Balls around raceway -->
        <circle cx="154" cy="128" r="4.5" fill="#f8fafc" stroke="#334155" stroke-width="1"/>
        <circle cx="174" cy="117" r="4.5" fill="#f8fafc" stroke="#334155" stroke-width="1"/>
        <circle cx="215" cy="113" r="4.5" fill="#f8fafc" stroke="#334155" stroke-width="1"/>
        <circle cx="256" cy="117" r="4.5" fill="#f8fafc" stroke="#334155" stroke-width="1"/>
        <circle cx="276" cy="128" r="4.5" fill="#f8fafc" stroke="#334155" stroke-width="1"/>
        <circle cx="256" cy="139" r="4.5" fill="#e2e8f0" stroke="#334155" stroke-width="1"/>
        <circle cx="215" cy="143" r="4.5" fill="#e2e8f0" stroke="#334155" stroke-width="1"/>
        <circle cx="174" cy="139" r="4.5" fill="#e2e8f0" stroke="#334155" stroke-width="1"/>
        <!-- Callout L2 -->
        <line x1="289" y1="128" x2="358" y2="128" stroke="#e2e8f0" stroke-width="1.6"/>
        <rect x="358" y="112" width="188" height="32" rx="6" fill="rgba(148,163,184,0.16)" stroke="#cbd5e1" stroke-width="1.4"/>
        <text x="370" y="126" fill="#f8fafc" font-family="Inter,sans-serif" font-size="10.5" font-weight="900">L2 • STEEL BALL BEARINGS</text>
        <text x="370" y="138" fill="#cbd5e1" font-family="Inter,sans-serif" font-size="9" font-weight="600">Radial &amp; Axial Load • Zero Play</text>
      </g>

      <!-- ==================== LAYER 3: REDUCTION GEARBOX ==================== -->
      <g>
        <!-- Outer Ring Gear Housing -->
        <rect x="136" y="172" width="158" height="44" rx="8" fill="#1e293b" stroke="#fbbf24" stroke-width="1.7"/>
        <!-- 3 Planetary / Spur Metal Gears Inside -->
        <circle cx="170" cy="194" r="16" fill="url(#gearG)" stroke="#fde68a" stroke-width="1.4" stroke-dasharray="4,2"/>
        <circle cx="170" cy="194" r="5" fill="#0f172a"/>
        <circle cx="215" cy="194" r="19" fill="url(#gearG)" stroke="#fef3c7" stroke-width="1.6" stroke-dasharray="5,2"/>
        <circle cx="215" cy="194" r="6" fill="#0f172a"/>
        <circle cx="260" cy="194" r="16" fill="url(#gearG)" stroke="#fde68a" stroke-width="1.4" stroke-dasharray="4,2"/>
        <circle cx="260" cy="194" r="5" fill="#0f172a"/>
        <!-- Output Spline Shaft -->
        <rect x="206" y="158" width="18" height="14" rx="2" fill="url(#gearG)" stroke="#fde68a" stroke-width="1.2"/>
        <!-- Callout L3 -->
        <line x1="294" y1="194" x2="358" y2="194" stroke="#fbbf24" stroke-width="1.6"/>
        <rect x="358" y="178" width="188" height="32" rx="6" fill="rgba(245,158,11,0.16)" stroke="#fbbf24" stroke-width="1.4"/>
        <text x="370" y="192" fill="#fbbf24" font-family="Inter,sans-serif" font-size="10.5" font-weight="900">L3 • REDUCTION GEARBOX</text>
        <text x="370" y="204" fill="#fde68a" font-family="Inter,sans-serif" font-size="9" font-weight="600">Metal Spur / Planetary / Cycloidal</text>
      </g>

      <!-- ==================== LAYER 4: CORE ELECTRIC MOTOR (STATOR & ROTOR) ==================== -->
      <g>
        <!-- Stator Lamination Stack -->
        <rect x="132" y="240" width="166" height="62" rx="9" fill="#1f2937" stroke="#fb7185" stroke-width="1.8"/>
        <!-- Copper Electromagnetic Stator Windings (Left & Right Coils) -->
        <rect x="144" y="248" width="36" height="46" rx="5" fill="url(#copperG)" stroke="#fdba74" stroke-width="1.3"/>
        <line x1="150" y1="254" x2="174" y2="254" stroke="#fed7aa" stroke-width="1.2"/>
        <line x1="150" y1="264" x2="174" y2="264" stroke="#fed7aa" stroke-width="1.2"/>
        <line x1="150" y1="274" x2="174" y2="274" stroke="#fed7aa" stroke-width="1.2"/>
        <line x1="150" y1="284" x2="174" y2="284" stroke="#fed7aa" stroke-width="1.2"/>

        <rect x="250" y="248" width="36" height="46" rx="5" fill="url(#copperG)" stroke="#fdba74" stroke-width="1.3"/>
        <line x1="256" y1="254" x2="280" y2="254" stroke="#fed7aa" stroke-width="1.2"/>
        <line x1="256" y1="264" x2="280" y2="264" stroke="#fed7aa" stroke-width="1.2"/>
        <line x1="256" y1="274" x2="280" y2="274" stroke="#fed7aa" stroke-width="1.2"/>
        <line x1="256" y1="284" x2="280" y2="284" stroke="#fed7aa" stroke-width="1.2"/>

        <!-- Central Rotor & Shaft -->
        <rect x="188" y="246" width="54" height="50" rx="4" fill="url(#steelG)" stroke="#f8fafc" stroke-width="1.4"/>
        <rect x="209" y="232" width="12" height="78" fill="#cbd5e1" stroke="#475569" stroke-width="1"/>
        <!-- Callout L4 -->
        <line x1="298" y1="271" x2="358" y2="271" stroke="#fb7185" stroke-width="1.6"/>
        <rect x="358" y="255" width="188" height="32" rx="6" fill="rgba(244,63,94,0.16)" stroke="#fb7185" stroke-width="1.4"/>
        <text x="370" y="269" fill="#fda4af" font-family="Inter,sans-serif" font-size="10.5" font-weight="900">L4 • CORE ELECTRIC MOTOR</text>
        <text x="370" y="281" fill="#fecdd3" font-family="Inter,sans-serif" font-size="9" font-weight="600">DC / Closed-Loop Stepper / BLDC</text>
      </g>

      <!-- ==================== LAYER 5: CONTROL & POWER DRIVER PCB ==================== -->
      <g>
        <!-- Driver PCB -->
        <rect x="126" y="328" width="178" height="34" rx="6" fill="#134e4a" stroke="#c084fc" stroke-width="1.8"/>
        <!-- MOSFET H-Bridge / FOC Driver IC + MCU + Bus Port -->
        <rect x="144" y="335" width="32" height="20" rx="3" fill="#090d16" stroke="#c084fc" stroke-width="1.2"/>
        <text x="160" y="348" text-anchor="middle" fill="#e9d5ff" font-family="Inter,sans-serif" font-size="8" font-weight="800">DRV</text>
        <rect x="192" y="335" width="46" height="20" rx="3" fill="#090d16" stroke="#38bdf8" stroke-width="1.2"/>
        <text x="215" y="348" text-anchor="middle" fill="#7dd3fc" font-family="Inter,sans-serif" font-size="8" font-weight="800">MCU/FOC</text>
        <!-- Bus Header Pins (UART / CAN) -->
        <rect x="252" y="336" width="38" height="18" rx="3" fill="#f8fafc" stroke="#94a3b8" stroke-width="1"/>
        <circle cx="261" cy="345" r="2.2" fill="#d97706"/>
        <circle cx="271" cy="345" r="2.2" fill="#d97706"/>
        <circle cx="281" cy="345" r="2.2" fill="#d97706"/>
        <!-- Callout L5 -->
        <line x1="304" y1="345" x2="358" y2="345" stroke="#c084fc" stroke-width="1.6"/>
        <rect x="358" y="329" width="188" height="32" rx="6" fill="rgba(168,85,247,0.16)" stroke="#c084fc" stroke-width="1.4"/>
        <text x="370" y="343" fill="#d8b4fe" font-family="Inter,sans-serif" font-size="10.5" font-weight="900">L5 • POWER &amp; BUS DRIVER</text>
        <text x="370" y="355" fill="#e9d5ff" font-family="Inter,sans-serif" font-size="9" font-weight="600">MOSFET Stage • UART / CAN Bus</text>
      </g>

      <!-- ==================== LAYER 6: CONTACTLESS MAGNETIC ENCODER (AS5600) ==================== -->
      <g>
        <!-- Diametric N | S Magnet on Rear Shaft -->
        <rect x="185" y="382" width="30" height="18" rx="2" fill="#e11d48" stroke="#fda4af" stroke-width="1.3"/>
        <text x="200" y="395" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="10.5" font-weight="900">N</text>
        <rect x="215" y="382" width="30" height="18" rx="2" fill="#0284c7" stroke="#7dd3fc" stroke-width="1.3"/>
        <text x="230" y="395" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="10.5" font-weight="900">S</text>

        <!-- 1.5mm Air Gap Flux Arcs -->
        <path d="M 196 402 C 190 414, 202 420, 212 418" fill="none" stroke="#34d399" stroke-width="1.5" stroke-dasharray="3,2"/>
        <path d="M 234 402 C 240 414, 228 420, 218 418" fill="none" stroke="#34d399" stroke-width="1.5" stroke-dasharray="3,2"/>
        <text x="116" y="413" text-anchor="middle" fill="#fbbf24" font-family="Inter,sans-serif" font-size="9.5" font-weight="800">1.5 mm Air Gap</text>
        <line x1="154" y1="409" x2="188" y2="409" stroke="#fbbf24" stroke-width="1.1" stroke-dasharray="2,2"/>

        <!-- AS5600 Sensor Carrier Board & Hall Chip -->
        <rect x="148" y="424" width="134" height="14" rx="4" fill="#065f46" stroke="#34d399" stroke-width="1.7"/>
        <rect x="191" y="416" width="48" height="12" rx="2" fill="#090d16" stroke="#6ee7b7" stroke-width="1.2"/>
        <text x="215" y="425" text-anchor="middle" fill="#34d399" font-family="Inter,sans-serif" font-size="8.5" font-weight="900">AS5600</text>

        <!-- Callout L6 -->
        <line x1="282" y1="426" x2="358" y2="426" stroke="#34d399" stroke-width="1.6"/>
        <rect x="358" y="408" width="188" height="34" rx="6" fill="rgba(16,185,129,0.16)" stroke="#34d399" stroke-width="1.4"/>
        <text x="370" y="422" fill="#34d399" font-family="Inter,sans-serif" font-size="10.5" font-weight="900">L6 • MAGNETIC ENCODER</text>
        <text x="370" y="435" fill="#d1fae5" font-family="Inter,sans-serif" font-size="9" font-weight="600">AS5600 • 12-Bit (4096 Steps/Rev)</text>
      </g>
    </svg>
    """


def make_as5600_svg(labels):
    """Engineering-grade axial cross-section SVG of 3D-printed Leader joint + N|S magnet + 1.5mm air gap + flat AS5600 PCB."""
    return f"""
    <svg viewBox="0 0 560 420" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" style="direction:ltr; background:#070d1c; display:block;">
      <defs>
        <pattern id="grid5" width="24" height="24" patternUnits="userSpaceOnUse">
          <path d="M 24 0 L 0 0 0 24" fill="none" stroke="rgba(56,189,248,0.08)" stroke-width="1"/>
        </pattern>
        <linearGradient id="petgGrad" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#141c2b"/>
          <stop offset="50%" stop-color="#1e293b"/>
          <stop offset="100%" stop-color="#111827"/>
        </linearGradient>
        <linearGradient id="shaftGrad" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#475569"/>
          <stop offset="45%" stop-color="#cbd5e1"/>
          <stop offset="100%" stop-color="#334155"/>
        </linearGradient>
        <marker id="dimArr" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#fbbf24"/>
        </marker>
      </defs>

      <rect width="560" height="420" fill="url(#grid5)"/>

      <line x1="280" y1="18" x2="280" y2="402" stroke="rgba(148,163,184,0.35)" stroke-width="1.2" stroke-dasharray="7,5"/>
      <text x="288" y="30" fill="#94a3b8" font-family="Inter,Cairo,sans-serif" font-size="10" font-weight="700">{labels['axis']}</text>

      <path d="M 105 56 L 455 56 L 455 142 L 392 142 L 392 112 L 168 112 L 168 142 L 105 142 Z"
            fill="url(#petgGrad)" stroke="#475569" stroke-width="2"/>
      <rect x="176" y="112" width="12" height="22" fill="#d97706" stroke="#fbbf24" stroke-width="1"/>
      <rect x="372" y="112" width="12" height="22" fill="#d97706" stroke="#fbbf24" stroke-width="1"/>

      <path d="M 105 162 L 168 162 L 168 232 L 218 232 L 218 378 L 105 378 Z"
            fill="url(#petgGrad)" stroke="#475569" stroke-width="2"/>
      <path d="M 455 162 L 392 162 L 392 232 L 342 232 L 342 378 L 455 378 Z"
            fill="url(#petgGrad)" stroke="#475569" stroke-width="2"/>

      <path d="M 382 136 C 430 136, 465 95, 535 95" fill="none" stroke="#38bdf8" stroke-width="2.2"/>
      <path d="M 382 139 C 432 139, 465 101, 535 101" fill="none" stroke="#34d399" stroke-width="2.2"/>
      <path d="M 382 142 C 434 142, 465 107, 535 107" fill="none" stroke="#fbbf24" stroke-width="2.2"/>
      <path d="M 382 145 C 436 145, 465 113, 535 113" fill="none" stroke="#f43f5e" stroke-width="2.2"/>
      <rect x="424" y="64" width="124" height="24" rx="5" fill="rgba(15,23,42,0.92)" stroke="#38bdf8" stroke-width="1.2"/>
      <text x="486" y="80" text-anchor="middle" fill="#e0f2fe" font-family="Inter,sans-serif" font-size="10" font-weight="800">I2C → ESP32-C3</text>

      <rect x="172" y="134" width="216" height="12" rx="3" fill="#0f766e" stroke="#2dd4bf" stroke-width="1.6"/>
      <rect x="246" y="146" width="68" height="3" fill="#fbbf24"/>
      <rect x="252" y="148" width="56" height="14" rx="2" fill="#090d16" stroke="#94a3b8" stroke-width="1.4"/>
      <text x="280" y="158" text-anchor="middle" fill="#38bdf8" font-family="Inter,sans-serif" font-size="9.5" font-weight="800">AS5600</text>

      <path d="M 255 188 C 242 168, 254 156, 272 158" fill="none" stroke="#38bdf8" stroke-width="1.8" stroke-dasharray="3,2" opacity="0.95"/>
      <path d="M 242 192 C 218 164, 240 148, 266 154" fill="none" stroke="#06b6d4" stroke-width="1.4" opacity="0.75"/>
      <path d="M 305 188 C 318 168, 306 156, 288 158" fill="none" stroke="#38bdf8" stroke-width="1.8" stroke-dasharray="3,2" opacity="0.95"/>
      <path d="M 318 192 C 342 164, 320 148, 294 154" fill="none" stroke="#06b6d4" stroke-width="1.4" opacity="0.75"/>

      <line x1="150" y1="162" x2="250" y2="162" stroke="#fbbf24" stroke-width="1.2" stroke-dasharray="3,3"/>
      <line x1="150" y1="188" x2="236" y2="188" stroke="#fbbf24" stroke-width="1.2" stroke-dasharray="3,3"/>
      <line x1="158" y1="165" x2="158" y2="185" stroke="#fbbf24" stroke-width="1.8" marker-start="url(#dimArr)" marker-end="url(#dimArr)"/>
      <rect x="24" y="161" width="122" height="28" rx="6" fill="rgba(245,158,11,0.18)" stroke="#fbbf24" stroke-width="1.4"/>
      <text x="85" y="179" text-anchor="middle" fill="#fde68a" font-family="Inter,sans-serif" font-size="11" font-weight="800">1.5 mm Air Gap</text>

      <rect x="236" y="188" width="44" height="26" rx="2" fill="#e11d48" stroke="#fda4af" stroke-width="1.5"/>
      <text x="258" y="206" text-anchor="middle" fill="#ffffff" font-family="Inter,sans-serif" font-size="14" font-weight="900">N</text>
      <rect x="280" y="188" width="44" height="26" rx="2" fill="#0284c7" stroke="#7dd3fc" stroke-width="1.5"/>
      <text x="302" y="206" text-anchor="middle" fill="#ffffff" font-family="Inter,sans-serif" font-size="14" font-weight="900">S</text>

      <path d="M 228 214 L 332 214 L 332 226 L 314 226 L 314 382 L 246 382 L 246 226 L 228 226 Z"
            fill="url(#shaftGrad)" stroke="#94a3b8" stroke-width="1.6"/>
      <path d="M 256 336 Q 280 350 304 336" fill="none" stroke="#0f172a" stroke-width="2.5" marker-end="url(#dimArr)"/>
      <text x="280" y="364" text-anchor="middle" fill="#0f172a" font-family="Inter,sans-serif" font-size="10.5" font-weight="900">360°</text>

      <rect x="218" y="244" width="28" height="58" rx="3" fill="#334155" stroke="#cbd5e1" stroke-width="1.5"/>
      <circle cx="232" cy="259" r="8" fill="#e2e8f0" stroke="#475569" stroke-width="1.2"/>
      <circle cx="232" cy="287" r="8" fill="#e2e8f0" stroke="#475569" stroke-width="1.2"/>
      <rect x="314" y="244" width="28" height="58" rx="3" fill="#334155" stroke="#cbd5e1" stroke-width="1.5"/>
      <circle cx="328" cy="259" r="8" fill="#e2e8f0" stroke="#475569" stroke-width="1.2"/>
      <circle cx="328" cy="287" r="8" fill="#e2e8f0" stroke="#475569" stroke-width="1.2"/>

      <line x1="205" y1="138" x2="128" y2="108" stroke="#2dd4bf" stroke-width="1.4"/>
      <rect x="16" y="88" width="136" height="24" rx="5" fill="rgba(15,118,110,0.35)" stroke="#2dd4bf" stroke-width="1.2"/>
      <text x="84" y="104" text-anchor="middle" fill="#ccfbf1" font-family="Inter,Cairo,sans-serif" font-size="10" font-weight="800">{labels['pcb']}</text>

      <line x1="324" y1="201" x2="400" y2="201" stroke="#38bdf8" stroke-width="1.4"/>
      <rect x="400" y="187" width="148" height="28" rx="5" fill="rgba(15,23,42,0.92)" stroke="#38bdf8" stroke-width="1.2"/>
      <text x="474" y="205" text-anchor="middle" fill="#e0f2fe" font-family="Inter,Cairo,sans-serif" font-size="10" font-weight="800">{labels['mag']}</text>

      <line x1="342" y1="273" x2="400" y2="273" stroke="#cbd5e1" stroke-width="1.4"/>
      <rect x="400" y="260" width="148" height="26" rx="5" fill="rgba(15,23,42,0.92)" stroke="#94a3b8" stroke-width="1.2"/>
      <text x="474" y="277" text-anchor="middle" fill="#f1f5f9" font-family="Inter,Cairo,sans-serif" font-size="10" font-weight="800">{labels['brg']}</text>

      <rect x="16" y="305" width="148" height="26" rx="5" fill="rgba(15,23,42,0.92)" stroke="#64748b" stroke-width="1.2"/>
      <text x="90" y="322" text-anchor="middle" fill="#cbd5e1" font-family="Inter,Cairo,sans-serif" font-size="10" font-weight="800">{labels['hsg']}</text>
      <line x1="135" y1="305" x2="150" y2="280" stroke="#64748b" stroke-width="1.4"/>
    </svg>
    """


CONTENT = {
    "EN": {
        "lang": "en",
        "dir": "ltr",
        "title": "Robo I — V3 Engineering & Industrial Presentation | Robo_I_Studio_V7.2",
        "brand_top": "Robo I — Modular Robotics & Industrial AI Platform",
        "tag_top": "ROBO I PLATFORM  |  ROBO_I_STUDIO_V7.2  |  STEM TO FACTORY",
        "slide_word": "Slide",
        "of_word": "of",
        "footer_right": "Robo I Platform  |  Robo_I_Studio_V7.2  |  100% In-House Hardware & Offline AI",
        # Slide 1
        "s1_pill": "V3 Technical & Industrial Showcase — Academic & Manufacturing Evaluation",
        "s1_h1": 'The <span class="accent">Robo I</span> Robotics Platform',
        "s1_h2": "Modular 6-DOF Manipulator + Robo_I_Studio_V7.2 Bridging University Labs & Industrial Automation",
        "s1_card_t": "One Sovereign Stack — From STEM Engineering to Factory Workcells",
        "s1_bullets": [
            "<strong>100% In-House Engineered:</strong> 3D-printed / CNC mechanics, V4 ESP32-S3 power PCB, AS5600 encoder DSP, 3-camera vision, and offline AI Studio built by our team.",
            "<strong>Hardware-Agnostic Brain:</strong> The exact same Leader arm and ACT AI studio drive desktop STS3215 servos, closed-loop NEMA steppers, and industrial FOC BLDC actuators.",
            "<strong>15-Minute Offline AI Retasking:</strong> Teach complex manipulation by hand locally on a standard PC—zero PLC coding, zero cloud lock-in, 100% factory IP security.",
        ],
        "s1_img_cap": "Exact 3D CAD Render from Our Actual SO-101 / Robo I STL & URDF Files (Open Gripper • Zero Clipping)",
        "s1_badges": [
            ("100% In-House", "Mechanics, V4 PCB & Studio"),
            ("12-Bit Encoders", "AS5600 • 4096 Steps/Rev"),
            ("3 Actuator Tiers", "Servo → Stepper → BLDC FOC"),
            ("15-Min Retasking", "100% Offline Factory AI"),
        ],
        # Slide 2
        "s2_top": "Engineering Vision & Market Comparison",
        "s2_kicker": "BREAKING CLOSED BLACK-BOX & VENDOR LOCK-IN BARRIERS",
        "s2_title": "Problem vs. Solution: Why We Built Robo I From Scratch",
        "s2_sub": "Comparing closed imported manipulators (350,000+ RUB) against our open, industrially scalable platform",
        "s2_th": ["Evaluation Criterion", "Closed Commercial Arms (350k+ RUB)", "Robo I + Robo_I_Studio_V7.2 (100% In-House)"],
        "s2_rows": [
            ("Engineering Transparency", "Sealed 'black box': proprietary boards and locked firmware; students and factory engineers cannot inspect or customize layers.", "100% open stack: inspectable 6-layer joints, custom V4 ESP32-S3 KiCad PCB, and full firmware/AI transparency."),
            ("Cost & Rapid Maintenance", "Prohibitive CapEx (350,000+ RUB); any broken gearbox or bracket halts operations awaiting imported spare parts.", "Up to 85% lower cost: modular 3D-printed CF-PETG / CNC parts, standard bearings, and 5-minute swap repairs."),
            ("AI Retasking & IP Security", "Requires days of expert PLC / G-code programming or foreign cloud APIs that expose sensitive factory camera data.", "15-minute hand demonstration: 100% local offline ACT training & 3-camera visual rollout inside Robo_I_Studio_V7.2."),
            ("Drive & Payload Scaling", "Locked into a single fixed motor type; university prototypes cannot scale to factory payloads.", "Hardware-agnostic control: scales seamlessly from STS3215 servos to Closed-Loop Steppers (CAN) and BLDC FOC cobots."),
        ],
        "s2_banner": "Result: Engineers master one open hardware + AI architecture in the lab and deploy it directly onto factory floors.",
        # Slide 3
        "s3_top": "Mechanical Anatomy (6-DOF)",
        "s3_kicker": "EXACT CAD GEOMETRY FROM OUR REAL STL / URDF ASSEMBLY",
        "s3_title": "Mechanical Anatomy of the 6-DOF Robo I Manipulator",
        "s3_sub": "Six articulated axes, CF-PETG structure, gunmetal STS3215 bus actuators, steel ball bearings, and open 2-finger gripper",
        "s3_axes": [
            ("1. Base", "J1 • 360°", "Full horizontal rotation scanning the entire workcell on a wide steel bearing race."),
            ("2. Shoulder", "J2 • High Torque", "Primary lifting joint driven by a high-torque serial-bus actuator."),
            ("3. Elbow", "J3 • 0..4095", "Wide reach articulation with hardware EEPROM Min/Max angle protection."),
            ("4. Wrist Pitch", "J4 • Pitch", "Vertical tilt alignment for top-down bin picking and angled machine tending."),
            ("5. Wrist Roll", "J5 • Roll", "Continuous axial wrist alignment matching part orientation prior to grasp."),
            ("6. Gripper", "J6 • Open 2-Jaw", "Wide-opening parallel/angular 2-finger gripper with live current/torque limiting."),
        ],
        "s3_mat_t": "High-Contrast Structural Rigidity & Zero-Backlash Mounting",
        "s3_mat_p": "Precision-printed in carbon-fiber reinforced PETG (CF-PETG) with steel ball bearings and aluminum servo horns—eliminating shaft play while keeping every link lightweight and replaceable in minutes.",
        "s3_img_cap": "Upgraded V3 Studio CAD Render: Open 2-Finger Gripper Poised Over Calibration Cube",
        # Slide 4 (UPGRADE 2: 6-Layer Motor & Joint Breakdown)
        "s4_top": "6-Layer Motor & Joint Internal Architecture",
        "s4_kicker": "OUTSIDE-IN MECHANICAL & ELECTROMAGNETIC ACTUATOR BREAKDOWN",
        "s4_title": "Layered Joint & Actuator Architecture (6 Internal Layers)",
        "s4_sub": "Every Robo I joint—from desktop servos to industrial drives—integrates six modular engineering layers along one axis",
        "s4_img_cap": "Exploded Axial Engineering Blueprint: L1 Housing → L2 Bearings → L3 Gearbox → L4 Motor → L5 Driver → L6 AS5600",
        "s4_layers": [
            ("L1 • Outer Structural Housing", "3D-printed CF-PETG bracket (or CNC-machined aluminum shell in industrial tiers) providing rigid M3 mounting and thermal ventilation."),
            ("L2 • Precision Steel Ball Bearings", "Dual radial/axial steel ball bearings isolate bending loads from the motor shaft, ensuring zero mechanical play and smooth motion."),
            ("L3 • High-Torque Reduction Gearbox", "Hardened metal spur, planetary, or cycloidal gear train multiplying motor torque while maintaining compact joint dimensions."),
            ("L4 • Core Electric Motor (Stator & Rotor)", "High-density electromagnetic copper stator & permanent-magnet rotor (scales across DC Coreless, Closed-Loop Stepper, and BLDC)."),
            ("L5 • Integrated Control & Bus Driver", "On-joint MOSFET H-Bridge / FOC inverter with current/thermal protection and high-speed daisy-chained bus (UART 1 Mbps / CAN)."),
            ("L6 • Contactless AS5600 12-Bit Encoder", "Diametric N | S magnet across a 1.5 mm air gap providing 4096 steps/rev (0.087°) absolute feedback with zero friction or wear."),
        ],
        # Slide 5
        "s5_top": "Joint Sensing Secret (AS5600 & 1€ Filter)",
        "s5_kicker": "CONTACTLESS MAGNETIC TELEMETRY CROSS-SECTION",
        "s5_title": "Inside the Leader Joint: AS5600 Encoder & 1€ Adaptive Filter",
        "s5_sub": "Axially centered circular AS5600 PCB across a 1.5 mm air gap over a diametrically magnetized N | S neodymium magnet",
        "s5_kpis": [("4096", "Steps / Rev (12-Bit)"), ("0.087°", "Angular Resolution"), ("0%", "Mechanical Friction")],
        "s5_c1_t": "Contactless Axial Magnetic Sensing (AS5600)",
        "s5_c1_b": [
            "A flat, axially centered AS5600 PCB sits 1.5 mm above a diametrically magnetized (N | S) neodymium magnet on the rotating shaft.",
            "Eliminates potentiometer wear, dead-zones, and friction—delivering infinite mechanical life and featherlight hand guidance.",
        ],
        "s5_c2_t": "Custom ESP32-C3 Firmware DSP Pipeline",
        "s5_c2_b": [
            "<strong>Continuous Angle Unwrapping:</strong> Seamless multi-turn tracking across the 0 ↔ 4095 wrap boundary without jumps.",
            "<strong>Adaptive 1€ Filter:</strong> Suppresses micro-jitter when stationary while preserving instant zero-lag response at high speed.",
            "<strong>Live Magnet Health Diagnostics:</strong> Streams AGC/status flags (Optimal / Too Close / Too Far) per joint directly to the GUI.",
        ],
        "s5_svg_labels": {
            "axis": "ROTATION AXIS",
            "pcb": "Flat AS5600 PCB",
            "mag": "N | S Magnet (Diametric)",
            "brg": "Steel Ball Bearing",
            "hsg": "3D-Printed PETG Housing",
        },
        "s5_img_cap": "Engineering Cross-Section: Flat AS5600 PCB, 1.5 mm Air Gap & N | S Magnet",
        # Slide 6 (KEPT!)
        "s6_top": "Power Electronics & Custom ESP32-S3 PCB",
        "s6_kicker": "OUR ACTUAL V4 KICAD 3D RENDER (ESP32-S3 + DUAL BUCK)",
        "s6_title": "Power Electronics & Custom ESP32-S3 PCB Architecture",
        "s6_sub": "Real V4 KiCad board featuring ESP32-S3-WROOM-1, 5V/8A TPS54560 Buck, LC/Pi anti-brownout filter, USB-C & Star Grounding",
        "s6_img_cap": "Raytraced 3D Render of Our Actual V4.kicad_pcb (ESP32-S3 + 6x Servo Bus Headers)",
        "s6_c1_t": "5V / 8A High-Efficiency Buck Rail (TPS54560)",
        "s6_c1_p": "Steps down 8–12V DC input to a high-current 5V servo bus rail capable of driving all 6 actuators under peak load without thermal throttling.",
        "s6_c2_t": "LC / Pi Anti-Brownout Filtering",
        "s6_c2_p": "Power inductor + bulk electrolytic + ceramic decoupling absorbs sudden servo current spikes and prevents ESP32-S3 brown-out resets.",
        "s6_c3_t": "Star Grounding & Isolated Logic Rail",
        "s6_c3_p": "Dedicated 3.3V logic regulation with Net-Tie Star Grounding keeps high motor return currents completely out of sensitive I2C/UART signals.",
        # Slide 7 (KEPT!)
        "s7_top": "Real-Time Leader-Follower Teleoperation",
        "s7_kicker": "REAL WORKBENCH DUAL-ARM TELEOPERATION SHOT",
        "s7_title": "Real-Time Leader-Follower Teleoperation (&lt;10 ms Latency)",
        "s7_sub": "Zero-resistance ESP32 + AS5600 Leader arm mirrors human motion to the Follower arm over a 1 Mbps bus",
        "s7_img_cap": "Real Workbench Photo: Follower Approaching Blue Cube with Leader Arm on Right",
        "s7_kpis": [("&lt;10 ms", "End-to-End Latency"), ("1 Mbps", "Serial Bus Speed"), ("1-Click", "Relative Zero Calib.")],
        "s7_c1_t": "Featherlight Kinematic Twin (Leader Arm)",
        "s7_c1_p": "By replacing heavy gearmotors with contactless AS5600 encoders polled at ~100 Hz on COM41, the operator guides the Leader arm effortlessly with zero back-driving resistance.",
        "s7_c2_t": "One-Click Relative Zero Calibration",
        "s7_c2_p": "Place both arms in any matching pose and click Calibrate Zero: the studio stores Offset = Follower − Leader for all 6 joints with Torque OFF on connect for total safety.",
        # Slide 8 (KEPT!)
        "s8_top": "3-Camera Computer Vision System",
        "s8_kicker": "ACTUAL SYNCHRONIZED FRAMES FROM OUR DATASET",
        "s8_title": "3-Camera Computer Vision (Top, Wrist & Front Fusion)",
        "s8_sub": "Global workspace context (Top), close-up blue-cube grasp alignment (Wrist), and elevation/placement verification (Front)",
        "s8_cams": [
            ("Top Camera (Global Context)", "Overhead view locating the blue cube inside the workspace boundary and the white target plate."),
            ("Wrist Camera (Close-Up Grasp)", "Gripper-mounted camera capturing the blue ribbed cube centered directly between the two black jaws!"),
            ("Front Camera (Elevation & Place)", "Angled view verifying vertical clearance and accurate placement over the white target plate."),
        ],
        "s8_pipe": ["3× USB CAMERAS", "VISION & MJPG 30 FPS", "12-BIT JOINT FUSION", "ACT AI POLICY"],
        "s8_pipe_sub": ["Top + Wrist + Front", "Synchronized Capture", "Frames + 6-DOF State", "Autonomous Grasp"],
        # Slide 9 (KEPT + UPGRADE 5.1 CALLOUT OVERLAYS!)
        "s9_top": "Robo_I_Studio_V7.2 Control Center",
        "s9_kicker": "AUTHENTIC DESKTOP SUITE WITH TRANSLATED PANEL CALLOUTS",
        "s9_title": "Robo_I_Studio_V7.2 — Teleop, Calibration & Offline AI Suite",
        "s9_sub": "Unified control center for Leader/Follower sync, 3-camera MJPG check, dataset recording, and local CUDA ACT rollout",
        "s9_callouts": [
            "① Arms & Zero Sync",
            "② 3-Cam MJPG Setup",
            "③ Dataset Recorder",
            "④ Offline ACT Train & Rollout",
        ],
        "s9_img_cap": "Real Robo_I_Studio_V7.2 Screenshot with Numbered Panel Guide (① Arms • ② 3-Cam • ③ Recorder • ④ Offline ACT)",
        "s9_cards": [
            ("① Arms & 1-Click Zero Sync", "Configures Follower (COM42) & ESP32 AS5600 Leader (COM41), 1-click relative zero sync, live check, and E-STOP torque cutoff."),
            ("② 3-Camera MJPG Validator", "Assigns Top, Wrist, and Front USB cameras at 640×480 @ 30 FPS (MJPG FourCC) with live multi-feed preview verification."),
            ("③ Synchronized Episode Recorder", "Records 12-bit joint trajectories + 3 camera streams into clean local datasets with keyboard/GUI episode controls."),
            ("④ Local CUDA ACT Train & Rollout", "One-click offline Transformer training (Fast 5k / Balanced 15k / High 25k) and closed-loop autonomous policy execution."),
        ],
        # Slide 10
        "s10_top": "Effortless AI for Operators & Engineers",
        "s10_kicker": "ZERO PLC OR PATH CODING — TEACH BY HAND IN 15 MINUTES",
        "s10_title": "Effortless AI Training in 3 Intuitive Steps (ACT Policy)",
        "s10_sub": "Replacing 3–5 days of rigid G-code/PLC programming with a 15-minute hand demonstration workflow",
        "s10_steps": [
            ("Demonstrate by Hand", "Record Leader + 3 Cameras", "An operator guides the featherlight Leader arm through the task (15–30 episodes). Robo_I_Studio_V7.2 records synchronized 12-bit joints and 3 camera views.", "15 minutes vs. days of PLC coding!"),
            ("One-Click Local Training", "100% Offline ACT Policy", "Click Launch Local Training. Our Action Chunking with Transformers (ACT) neural policy trains locally on GPU (TF32 optimized) with zero cloud uploads.", "100% Factory IP & Data Sovereignty"),
            ("Autonomous Execution", "Closed-Loop Visual Rollout", "Click Run Autonomous Policy. The Follower arm adapts dynamically to part position shifts via its 3 cameras and executes smooth autonomous cycles.", "Deployable on Servo, Stepper or BLDC"),
        ],
        "s10_banner": "Lab-to-Factory Advantage: Train a technician or student in 45 minutes to re-task robotic workcells for high-mix, low-volume production.",
        # Slide 11 (UPGRADE 4: Heavily Strengthened Industrial Deployment Blueprint)
        "s11_top": "Industrial Deployment Blueprint & ROI",
        "s11_kicker": "BRIDGING UNIVERSITY R&D DIRECTLY TO MODERN MANUFACTURING",
        "s11_title": "Industrial Showcase: 4 High-ROI Manufacturing & Lab Verticals",
        "s11_sub": "Teach a new SKU by hand in 15 minutes and run 100% offline autonomous workcells without PLC reprogramming",
        "s11_kpis": [
            ("15-Min", "Hand Retasking (vs. 3–5d PLC)"),
            ("Zero PLC", "No G-Code / Vendor Lock-In"),
            ("100% Offline", "Factory Camera & IP Security"),
            ("Up to 85%", "CapEx Savings via Retrofit"),
        ],
        "s11_verts": [
            ("1. Electronics Manufacturing & Visual QC", "Automated PCB & Component Sorting", "Picks, kits, and inspects PCBs, connectors, and SMD trays using Top + Wrist cameras for real-time Pass/Reject visual quality control."),
            ("2. CNC, Laser & 3D-Farm Machine Tending", "Unattended Part Loading & Unloading", "Loads raw blanks and unloads finished parts across desktop CNC mills, fiber laser markers, and 3D-printer farms with 15-minute batch changeover."),
            ("3. Chemical & Medical Lab Automation", "Torque-Limited Sample & Vial Handling", "Safely transfers glass vials, centrifuge tubes, and reagent plates with live current/grip limiting—eliminating human fatigue and contamination."),
            ("4. Smart Industrial Retrofit Kits", "Legacy Manipulator Modernization (>85% Savings)", "Upgrades existing 'dumb' industrial or educational arms with our AS5600 encoder pack + V4 ESP32-S3 PCB + Robo_I_Studio AI brain."),
        ],
        "s11_banner": "Academic + Industrial Synergy: Universities equip 10 full-stack AI stations for the price of 1 imported cobot—graduating engineers ready for immediate factory deployment.",
        # Slide 12 (UPGRADE 3: NEW Dedicated Slide — Future Industrial Actuators & Drive Scalability)
        "s12_top": "Hardware-Agnostic Actuator Scalability",
        "s12_kicker": "ONE UNIFIED ROBO_I_STUDIO BRAIN ACROSS THREE ACTUATOR TIERS",
        "s12_title": "Hardware-Agnostic Drive Scalability: Desktop to Heavy Industry",
        "s12_sub": "The exact same Leader arm, 3-camera vision pipeline, and ACT neural policies scale seamlessly across 3 motor classes",
        "s12_tiers": [
            ("TIER 1 • CURRENT PLATFORM", "Serial-Bus Smart Servos", "STS3215 • UART 1 Mbps", "Ultra-low cost, compact rectangular form factor, rapid 3D-printed assembly—ideal for university STEM labs, AI research, and light benchtop sorting."),
            ("TIER 2 • NEAR-TERM INDUSTRIAL", "Closed-Loop Stepper Drives", "NEMA 17 / 23 + AS5600 / MT6816 • CAN / RS485", "High holding torque, zero step loss under load, real-time stall detection, and 24/7 industrial reliability at a fraction of AC servo cost."),
            ("TIER 3 • HEAVY COBOTS", "BLDC FOC QDD / Harmonic", "Quasi-Direct / Cycloidal + Dual Encoders • CAN-FD / EtherCAT", "High payload (5–12+ kg), near-zero backlash, and FOC current/torque sensing for safe human-robot collaboration on factory lines."),
        ],
        "s12_th": ["Engineering Spec", "Tier 1: STS3215 Bus Servo", "Tier 2: Closed-Loop Stepper", "Tier 3: BLDC + FOC Actuator"],
        "s12_rows": [
            ("Payload & Repeatability", "0.3–0.5 kg  |  ±0.5 mm", "1.5–3.5 kg  |  ±0.1 mm (Zero Step Loss)", "5.0–12+ kg  |  ±0.02–0.05 mm"),
            ("Communication Bus", "UART Half-Duplex (1 Mbps)", "Industrial CAN 2.0B / RS485", "Real-Time CAN-FD / EtherCAT (1 kHz)"),
            ("Feedback & Control", "12-Bit Hall + EEPROM Limits", "Integrated AS5600 / MT6816 + StallGuard", "Field-Oriented Control (FOC) + Dual Encoders"),
        ],
        # Slide 13 (Roadmap)
        "s13_top": "Future Technical & Industrial Roadmap",
        "s13_kicker": "NEXT-GENERATION INTELLIGENCE & INDUSTRIAL SCALING",
        "s13_title": "Execution Roadmap: Offline Voice AI, VLA & Industrial Rollout",
        "s13_sub": "Phased engineering milestones taking Robo I from university labs to Tier-2/3 industrial workcells",
        "s13_phases": [
            ("PHASE Q1–Q2", "Offline Voice + Tier-2 Stepper Arm", "Speech-to-Action & NEMA Closed-Loop", [
                "100% local offline voice task routing ('Sort faulty PCBs into bin B') with zero internet dependency.",
                "Release of Tier-2 Closed-Loop NEMA 17/23 CAN-bus manipulator prototype for 24/7 machine tending.",
            ]),
            ("PHASE Q3–Q4", "Vision-Language-Action (VLA)", "Zero-Shot Industrial Generalization", [
                "Compact local VLA models adapting to novel parts, reflective metal surfaces, and dynamic factory lighting.",
                "Closed-loop collision recovery and multi-arm coordination from natural operator instructions.",
            ]),
            ("SCALE-UP", "Turnkey Retrofit & Cobot Cells", "Tier-3 BLDC FOC & Factory Kits", [
                "Commercial rollout of Smart Retrofit Kits upgrading legacy factory arms at >85% CapEx savings.",
                "Tier-3 BLDC QDD / Harmonic cobot actuators running native EtherCAT / CAN-FD inside Robo_I_Studio.",
            ]),
        ],
        "s13_banner": "Core Moat: Hardware-agnostic AI software + sovereign open electronics protect customers from obsolescence and vendor lock-in.",
        # Slide 14 (Live Demo & Q&A)
        "s14_top": "Live Demo Readiness & Q&A",
        "s14_kicker": "OPERATIONAL IN OUR LAB TODAY — READY FOR HANDS-ON EVALUATION",
        "s14_title": "Summary & Live Demonstration Readiness",
        "s14_sub": "We invite professors and industrial evaluators to test Leader-Follower teleoperation and Robo_I_Studio_V7.2 live right now",
        "s14_cards": [
            ("1. 100% Sovereign Full-Stack Engineering", "6-layer modular joints, V4 ESP32-S3 power PCB, AS5600 1€ DSP firmware, 3-camera fusion, and Robo_I_Studio_V7.2 built in-house."),
            ("2. Verified & Operational on the Bench", "Dual arms, 1-click 12-bit zero sync, 3-camera MJPG vision, E-STOP safety, and trained offline ACT policies ready today."),
            ("3. Clear Industrial & Academic Scale", "Immediate turnkey lab station for universities + clear 3-tier actuator scaling (STS3215 → Closed-Loop Stepper → BLDC FOC) for industry."),
        ],
        "s14_cta_t": "Thank You — Welcome to the Live Robo I Demonstration",
        "s14_cta_s": "Guide the featherlight Leader Arm yourself, inspect Robo_I_Studio_V7.2 live, and ask any technical questions (Live Demo & Q&A)",
    },

    "RU": {
        "lang": "ru",
        "dir": "ltr",
        "title": "Robo I — V3 Инженерная и промышленная презентация | Robo_I_Studio_V7.2",
        "brand_top": "Robo I — модульная платформа робототехники и промышленного ИИ",
        "tag_top": "ROBO I PLATFORM  |  ROBO_I_STUDIO_V7.2  |  ОТ ВУЗА ДО ЗАВОДА",
        "slide_word": "Слайд",
        "of_word": "из",
        "footer_right": "Платформа Robo I  |  Robo_I_Studio_V7.2  |  100% собственная разработка и офлайн-ИИ",
        # Slide 1
        "s1_pill": "Техническая и промышленная презентация V3 — для вузов и индустрии",
        "s1_h1": 'Робототехническая платформа <span class="accent" style="white-space:nowrap;">Robo&nbsp;I</span>',
        "s1_h2": "Модульный 6-DOF манипулятор + ПО Robo_I_Studio_V7.2: мост между лабораторией вуза и производством",
        "s1_card_t": "Единый отечественный стек — от инженерного практикума до заводской ячейки",
        "s1_bullets": [
            "<strong>100% собственная разработка:</strong> механика (CF-PETG / ЧПУ), силовая плата V4 ESP32-S3, прошивка энкодеров AS5600, 3-камерное зрение и офлайн-студия ИИ.",
            "<strong>Аппаратно-независимое ядро:</strong> одна ведущая рука Leader и студия ИИ управляют сервоприводами STS3215, замкнутыми шаговыми приводами NEMA и промышленными BLDC FOC.",
            "<strong>Переналадка за 15 минут без ПЛК:</strong> обучение операциям показом руки на локальном ПК — без облаков, без утечки видеоданных цеха.",
        ],
        "s1_img_cap": "Точный 3D-рендер V3 по нашим реальным файлам STL и URDF (раскрытый схват • без пересечений геометрии)",
        "s1_badges": [
            ("100% своя разработка", "Механика, плата V4 и ПО"),
            ("12-бит энкодеры", "AS5600 • 4096 шагов/об"),
            ("3 класса приводов", "Серво → Stepper → BLDC FOC"),
            ("15 мин переналадка", "100% локальный офлайн-ИИ"),
        ],
        # Slide 2
        "s2_top": "Инженерное видение и сравнение",
        "s2_kicker": "ПРЕОДОЛЕНИЕ ЗАКРЫТЫХ «ЧЁРНЫХ ЯЩИКОВ» И ИМПОРТОЗАВИСИМОСТИ",
        "s2_title": "Проблема и решение: зачем мы создали платформу Robo I с нуля",
        "s2_sub": "Сравнение закрытых импортных манипуляторов (350 000+ ₽) с нашей открытой масштабируемой архитектурой",
        "s2_th": ["Критерий оценки", "Закрытые коммерческие аналоги (350+ тыс. ₽)", "Robo I + Robo_I_Studio_V7.2 (100% наша разработка)"],
        "s2_rows": [
            ("Инженерная прозрачность", "Закрытый «чёрный ящик»: проприетарные платы и прошивки — ни студент, ни заводской инженер не могут изучить или доработать узлы.", "Полностью открытый стек: 6-слойная разборная механика шарниров, своя плата V4 ESP32-S3 в KiCad и открытый код."),
            ("Капитальные затраты и ремонт", "Высокая цена (от 350 000 ₽); поломка редуктора останавливает ячейку на недели в ожидании импортных запчастей.", "Экономия до 85%: модульные детали из CF-PETG / алюминия, стандартные подшипники и замена любого узла за 5 минут."),
            ("Переналадка ИИ и защита IP", "Требует 3–5 дней программирования ПЛК / G-кода либо зарубежных облачных сервисов с риском утечки данных предприятия.", "Переобучение показом руки за 15 минут: 100% локальное обучение политики ACT и запуск по 3 камерам без интернета."),
            ("Масштабируемость приводов", "Жёсткая привязка к одному типу моторов; учебный стенд невозможно масштабировать под цеховые нагрузки.", "Единое ПО для 3 уровней приводов: шинные STS3215 → замкнутые шаговые NEMA (CAN) → промышленные BLDC с FOC."),
        ],
        "s2_banner": "Результат: инженеры осваивают открытую архитектуру в вузе и переносят те же алгоритмы ИИ прямо на производственную линию.",
        # Slide 3
        "s3_top": "Механическая анатомия (6-DOF)",
        "s3_kicker": "ТОЧНАЯ ГЕОМЕТРИЯ ИЗ НАШЕЙ РЕАЛЬНОЙ СБОРКИ STL / URDF",
        "s3_title": "Механическая анатомия 6-DOF манипулятора Robo I",
        "s3_sub": "Шесть осей вращения, конструкционный CF-PETG, шинные приводы STS3215, стальные подшипники и раскрытый 2-пальцевый схват",
        "s3_axes": [
            ("1. Основание (Base)", "J1 • 360°", "Полный горизонтальный разворот для охвата всей рабочей ячейки на опорном подшипнике."),
            ("2. Плечо (Shoulder)", "J2 • High Torque", "Силовое звено подъёма на базе шинного привода высокого крутящего момента."),
            ("3. Локоть (Elbow)", "J3 • 0..4095", "Широкий вылет с аппаратной защитой границ угла Min/Max в памяти EEPROM."),
            ("4. Наклон кисти", "J4 • Pitch", "Вертикальная ориентация схвата для выборки из тары и обслуживания станков."),
            ("5. Вращение кисти", "J5 • Roll", "Осевой доворот схвата под ориентацию детали перед точным захватом."),
            ("6. Схват (Gripper)", "J6 • Open 2-Jaw", "Двухпальцевый схват с широким раскрытием и контролем тока/усилия зажима."),
        ],
        "s3_mat_t": "Конструкционная жёсткость и отсутствие люфтов",
        "s3_mat_p": "Звенья из угленаполненного PETG (CF-PETG) со стальными шарикоподшипниками и алюминиевыми качалками сервоприводов обеспечивают высокую повторяемость и замену деталей за минуты.",
        "s3_img_cap": "Обновлённый 3D-рендер V3: широко раскрытый схват над калибровочным кубом на координатной сетке",
        # Slide 4 (UPGRADE 2)
        "s4_top": "6-слойная архитектура привода и шарнира",
        "s4_kicker": "ПОСЛОЙНЫЙ ИНЖЕНЕРНЫЙ РАЗБОР МЕХАНИКИ И ЭЛЕКТРОПРИВОДА",
        "s4_title": "Послойная архитектура шарнира и актуатора (6 внутренних слоёв)",
        "s4_sub": "Каждый узел Robo I — от настольного сервопривода до промышленного модуля — строится из 6 чётких функциональных слоёв",
        "s4_img_cap": "Инженерная разнесённая схема: L1 Корпус → L2 Подшипники → L3 Редуктор → L4 Электродвигатель → L5 Драйвер → L6 AS5600",
        "s4_layers": [
            ("L1 • Силовой внешний корпус", "Кронштейн из CF-PETG (или фрезерованный алюминий Д16Т в промверсии) с посадочными местами М3 и вентиляцией."),
            ("L2 • Прецизионные шарикоподшипники", "Стальные радиально-упорные подшипники разгружают вал мотора от изгибающих моментов и полностью убирают люфт."),
            ("L3 • Понижающий силовой редуктор", "Металлическая цилиндрическая, планетарная или циклоидальная передача, кратно умножающая крутящий момент на выходе."),
            ("L4 • Ядро электродвигателя (статор и ротор)", "Медные обмотки статора и магнитный ротор (масштабируется: коллекторный DC / замкнутый шаговый мотор / бесколлекторный BLDC)."),
            ("L5 • Встроенный драйвер и шинный контроллер", "Силовой каскад MOSFET / FOC-инвертор с защитой по току и температуре и скоростной шиной (UART 1 Мбод / CAN)."),
            ("L6 • Бесконтактный 12-бит энкодер AS5600", "Диаметральный магнит N | S через зазор 1.5 мм даёт абсолютную обратную связь 4096 шагов/об (0.087°) без трения и износа."),
        ],
        # Slide 5
        "s5_top": "Секрет точности: AS5600 и фильтр 1€",
        "s5_kicker": "ИНЖЕНЕРНЫЙ РАЗРЕЗ УЗЛА БЕСКОНТАКТНОГО ЭНКОДЕРА",
        "s5_title": "Внутри шарнира Leader: энкодер AS5600 и адаптивный фильтр 1€",
        "s5_sub": "Соосная круглая плата AS5600 с воздушным зазором 1.5 мм над диаметрально намагниченным магнитом N | S",
        "s5_kpis": [("4096", "Шагов / оборот (12-Bit)"), ("0.087°", "Угловое разрешение"), ("0%", "Механическое трение")],
        "s5_c1_t": "Соосное бесконтактное измерение (AS5600)",
        "s5_c1_b": [
            "Плоская соосная плата AS5600 установлена строго параллельно на высоте 1.5 мм над диаметральным (N | S) неодимовым магнитом на валу.",
            "Полное отсутствие трения, износа и мёртвых зон потенциометров — бесконечный ресурс и невесомый ход руки.",
        ],
        "s5_c2_t": "Цифровая фильтрация в прошивке ESP32-C3",
        "s5_c2_b": [
            "<strong>Непрерывный анвраппинг:</strong> Бесшовное отслеживание переходов через границу 0 ↔ 4095 без скачков угла.",
            "<strong>Адаптивный фильтр 1€:</strong> Убирает микродрожание в покое и сохраняет мгновенный отклик без задержки при резких движениях.",
            "<strong>Диагностика магнита:</strong> Контроль уровня поля и AGC (Норма / Близко / Далеко) в реальном времени для каждой оси.",
        ],
        "s5_svg_labels": {
            "axis": "ОСЬ ВРАЩЕНИЯ",
            "pcb": "Плата AS5600 (соосно)",
            "mag": "Магнит N | S (диаметр.)",
            "brg": "Шарикоподшипник",
            "hsg": "3D-корпус из PETG",
        },
        "s5_img_cap": "Инженерный разрез шарнира: соосная плата AS5600, зазор 1.5 мм и магнит N | S",
        # Slide 6
        "s6_top": "Силовая электроника и плата ESP32-S3",
        "s6_kicker": "РЕАЛЬНЫЙ 3D-РЕНДЕР НАШЕЙ ПЛАТЫ V4 В KICAD 10",
        "s6_title": "Силовая электроника и собственная плата на базе ESP32-S3",
        "s6_sub": "Реальная плата V4.kicad_pcb: модуль ESP32-S3-WROOM-1, Buck 5V/8A (TPS54560), LC/Pi-фильтр, USB-C и Star Grounding",
        "s6_img_cap": "Трассированный 3D-рендер нашей реальной платы V4.kicad_pcb (ESP32-S3 + 6 разъёмов шины)",
        "s6_c1_t": "Импульсный канал 5V / 8A (TPS54560)",
        "s6_c1_p": "Высокоэффективный понижающий преобразователь из 8–12 В DC питает все 6 сервоприводов под пиковой нагрузкой без перегрева.",
        "s6_c2_t": "LC / Pi-фильтр защиты от просадок",
        "s6_c2_p": "Силовой дроссель + буферный электролит + керамика подавляют броски тока приводов и исключают сброс ESP32-S3 (Brown-out).",
        "s6_c3_t": "Звезда заземления (Star Grounding) и 3.3 В",
        "s6_c3_p": "Отдельный канал 3.3 В и соединение силовой и сигнальной земель в единой точке (Net-Tie) защищают линии I2C и UART от помех.",
        # Slide 7
        "s7_top": "Телеуправление Leader-Follower",
        "s7_kicker": "РЕАЛЬНОЕ ФОТО ДВУРУКОГО СТЕНДА В НАШЕЙ ЛАБОРАТОРИИ",
        "s7_title": "Синхронное телеуправление Leader-Follower (задержка &lt;10 мс)",
        "s7_sub": "Ведущая рука на энкодерах AS5600 (ESP32) мгновенно передаёт движение ведомой руке по шине 1 Мбод",
        "s7_img_cap": "Реальное фото в работе: захват синего куба ведомой рукой и ведущая рука справа",
        "s7_kpis": [("&lt;10 мс", "Сквозная задержка"), ("1 Мбод", "Скорость шины"), ("1 клик", "Калибровка нуля")],
        "s7_c1_t": "Невесомый кинематический двойник (Leader)",
        "s7_c1_p": "Замена редукторных моторов на бесконтактные энкодеры AS5600 с опросом ~100 Гц (COM41) позволяет вести руку легко и естественно без сопротивления.",
        "s7_c2_t": "Относительная калибровка нуля в 1 клик",
        "s7_c2_p": "Поставьте обе руки в совпадающую позу и нажмите Calibrate Zero: студия сохранит смещения Offset = Follower − Leader при отключённом моменте (Torque OFF).",
        # Slide 8
        "s8_top": "3-камерное компьютерное зрение",
        "s8_kicker": "РЕАЛЬНЫЕ СИНХРОННЫЕ КАДРЫ ИЗ НАШЕГО ДАТАСЕТА",
        "s8_title": "Система 3-камерного зрения (Top, Wrist и Front)",
        "s8_sub": "Глобальный контекст стола (Top), точное центрирование синего куба в губках схвата (Wrist) и контроль высоты (Front)",
        "s8_cams": [
            ("Верхняя камера (Top)", "Вид сверху: положение синего куба в рабочей рамке и белой целевой тарелки."),
            ("Кистевая камера (Wrist)", "Крупный план: ребристый синий 3D-печатный куб точно между чёрными пальцами схвата!"),
            ("Фронтальная камера (Front)", "Боковой ракурс: контроль вертикального зазора и точной укладки куба в тарелку."),
        ],
        "s8_pipe": ["3× USB-КАМЕРЫ", "MJPG 30 FPS ЗРЕНИЕ", "СЛИЯНИЕ С 12-BIT", "ПОЛИТИКА ACT"],
        "s8_pipe_sub": ["Top + Wrist + Front", "Синхронный захват", "Кадры + 6 осей", "Автономный перенос"],
        # Slide 9 (UPGRADE 5.1)
        "s9_top": "Центр управления Robo_I_Studio_V7.2",
        "s9_kicker": "РЕАЛЬНЫЙ СКРИНШОТ С ПЕРЕВЕДЁННЫМИ УКАЗАТЕЛЯМИ МОДУЛЕЙ",
        "s9_title": "Robo_I_Studio_V7.2 — телеуправление, калибровка и локальный ИИ",
        "s9_sub": "Единый интерфейс синхронизации рук, проверки 3 камер MJPG, записи датасета и офлайн-обучения ACT на GPU",
        "s9_callouts": [
            "① Руки и синхр. нуля",
            "② 3 камеры MJPG",
            "③ Запись датасета",
            "④ Офлайн ACT и запуск",
        ],
        "s9_img_cap": "Реальный скриншот Robo_I_Studio_V7.2 с навигацией по блокам (① Руки • ② 3 камеры • ③ Запись • ④ ИИ ACT)",
        "s9_cards": [
            ("① Руки и калибровка нуля (COM41/42)", "Настройка ведомой (COM42) и ведущей AS5600 (COM41) рук, синхронизация нуля в 1 клик и аварийный сброс момента E-STOP."),
            ("② Проверка 3 камер MJPG 30 FPS", "Привязка камер Top, Wrist и Front (640×480 @ 30 FPS MJPG) с мгновенным тестом видеопотоков в одном окне."),
            ("③ Рекордер синхронных эпизодов", "Синхронная запись 12-битных углов шарниров и 3 видеопотоков в локальный датасет с управлением с клавиатуры."),
            ("④ Локальное обучение и запуск ACT", "Обучение трансформера ACT на локальном GPU (Fast 5k / Balanced 15k / High 25k) и автономная работа без интернета."),
        ],
        # Slide 10
        "s10_top": "Обучение ИИ за 15 минут без ПЛК",
        "s10_kicker": "БЕЗ ПРОГРАММИРОВАНИЯ ПЛК И G-КОДА — ПОКАЗ РУКОЙ",
        "s10_title": "Обучение новой операции за 3 простых шага (политика ACT)",
        "s10_sub": "Замена 3–5 дней сложного программирования контроллеров 15-минутной демонстрацией движения оператором",
        "s10_steps": [
            ("Показ операции рукой", "Запись Leader + 3 камеры", "Оператор проводит лёгкую руку Leader по нужной траектории (15–30 повторов). Студия синхронно записывает 12-бит углы и 3 ракурса.", "15 минут вместо дней написания кода ПЛК!"),
            ("Локальное обучение в 1 клик", "100% офлайн-политика ACT", "Нажмите Launch Local Training. Модель Action Chunking with Transformers обучается локально на GPU (TF32) внутри периметра цеха.", "Полная защита коммерческой тайны завода"),
            ("Автономная работа ячейки", "Замкнутый цикл по 3 камерам", "Нажмите Run Autonomous Policy. Робот сам корректирует захват при смещении деталей по 3 камерам и стабильно выполняет цикл.", "Единый алгоритм для Серво, Stepper и BLDC"),
        ],
        "s10_banner": "Мост «Вуз — Завод»: оператор или студент за 45 минут осваивает быструю переналадку гибких мелкосерийных линий.",
        # Slide 11 (UPGRADE 4)
        "s11_top": "Промышленное внедрение и окупаемость",
        "s11_kicker": "ПЕРЕХОД ОТ УЧЕБНОГО СТЕНДА К РЕАЛЬНОМУ ПРОИЗВОДСТВУ",
        "s11_title": "Промышленный потенциал: 4 целевых направления автоматизации",
        "s11_sub": "Переобучение ячейки на новую деталь за 15 минут показом руки и 100% автономная работа в закрытом контуре предприятия",
        "s11_kpis": [
            ("15 мин", "Переналадка (вместо 3–5 дн. ПЛК)"),
            ("Без ПЛК", "Не нужен G-код и интеграторы"),
            ("100% Офлайн", "Безопасность данных цеха"),
            ("До 85%", "Экономия CapEx при ретрофите"),
        ],
        "s11_verts": [
            ("1. Производство электроники и Visual QC", "Сортировка плат, комплектация и видеоконтроль", "Автоматическая раскладка радиокомпонентов и визуальная разбраковка печатных плат (Годен / Брак) с помощью камер Top + Wrist."),
            ("2. Обслуживание станков ЧПУ, лазеров и 3D-ферм", "Непрерывная загрузка и выгрузка заготовок 24/7", "Подача заготовок и съём готовых деталей в настольные станки с ЧПУ, лазерные маркеры и 3D-принтеры с быстрой сменой номенклатуры."),
            ("3. Автоматизация хим- и медобследований", "Бережная работа с пробирками и реагентами", "Перестановка пробирок, виал и планшетов с контролем усилия схвата — без утомления лаборанта и риска контаминации."),
            ("4. Комплекты промышленного ретрофита", "Модернизация старых манипуляторов (>85% выгоды)", "Оснащение устаревших промышленных и учебных роботов нашими энкодерами AS5600, платой V4 ESP32-S3 и ИИ-мозгом Robo_I_Studio."),
        ],
        "s11_banner": "Двойной эффект: вуз получает 10 ИИ-станций по цене 1 закрытого кобота, а предприятие — готовых инженеров и недорогие гибкие ячейки.",
        # Slide 12 (UPGRADE 3: NEW Dedicated Industrial Actuators Slide)
        "s12_top": "Масштабируемость силовых приводов",
        "s12_kicker": "ЕДИНЫЙ МОЗГ ROBO_I_STUDIO ДЛЯ ТРЁХ КЛАССОВ ПРОМЫШЛЕННЫХ ПРИВОДОВ",
        "s12_title": "Аппаратно-независимое масштабирование: от серво до коботов",
        "s12_sub": "Та же ведущая рука Leader, система из 3 камер и нейросети ACT работают без переделки ПО на 3 уровнях актуаторов",
        "s12_tiers": [
            ("УРОВЕНЬ 1 • ТЕКУЩАЯ БАЗА", "Шинные сервоприводы", "STS3215 • UART 1 Мбод", "Минимальная стоимость, компактный прямоугольный корпус и быстрая 3D-печать — идеально для лабораторий вузов, НИОКР и лёгкой сортировки."),
            ("УРОВЕНЬ 2 • ПРОМЫШЛЕННЫЙ СРЕДНИЙ", "Замкнутые шаговые моторы", "NEMA 17 / 23 + AS5600 / MT6816 • CAN / RS485", "Высокий удерживающий момент, нулевая потеря шагов под нагрузкой, детекция упора и ресурс 24/7 в разы дешевле сервосистем."),
            ("УРОВЕНЬ 3 • ТЯЖЁЛЫЕ КОБОТЫ", "BLDC-актуаторы с FOC", "QDD / Циклоидальные / Волновые • CAN-FD / EtherCAT", "Грузоподъёмность 5–12+ кг, околонулевой люфт и векторное управление моментом (FOC) для безопасной коллаборативной работы."),
        ],
        "s12_th": ["Параметр / Уровень", "Уровень 1: Серво STS3215", "Уровень 2: Closed-Loop Stepper", "Уровень 3: BLDC + FOC Кобот"],
        "s12_rows": [
            ("Нагрузка и точность", "0.3–0.5 кг  |  ±0.5 мм", "1.5–3.5 кг  |  ±0.1 мм (без потери шагов)", "5.0–12+ кг  |  ±0.02–0.05 мм"),
            ("Промышленная шина", "UART полудуплекс (1 Мбод)", "Помехозащищённая CAN 2.0B / RS485", "Реалтайм CAN-FD / EtherCAT (1 кГц)"),
            ("Контур управления", "12-бит Холл + лимиты EEPROM", "Встроенный AS5600 / MT6816 + StallGuard", "Векторный FOC по току + 2 энкодера"),
        ],
        # Slide 13
        "s13_top": "Дорожная карта развития и внедрения",
        "s13_kicker": "ЭТАПЫ РАЗВИТИЯ ИНТЕЛЛЕКТА И ПРОМЫШЛЕННЫХ ПРИВОДОВ",
        "s13_title": "Дорожная карта: офлайн-голос, VLA и промышленные комплекты",
        "s13_sub": "Поэтапный переход от университетских практикумов к серийным цеховым ячейкам Уровней 2 и 3",
        "s13_phases": [
            ("ЭТАП Q1–Q2", "Офлайн-голос + рука на NEMA", "Speech-to-Action и Closed-Loop Stepper", [
                "Локальное голосовое управление задачами без интернета («Отсортируй бракованные платы в лоток Б»).",
                "Выпуск промышленного прототипа Уровня 2 на замкнутых шаговых двигателях NEMA 17/23 с шиной CAN.",
            ]),
            ("ЭТАП Q3–Q4", "Модели Vision-Language-Action", "Обобщение VLA в условиях цеха", [
                "Компактные локальные VLA-модели для захвата новых деталей, бликующего металла и переменного освещения.",
                "Автоматический обход препятствий и координация двух манипуляторов в реальном времени.",
            ]),
            ("МАСШТАБИРОВАНИЕ", "Ретрофит-комплекты и BLDC FOC", "Модернизация парков роботов", [
                "Серийные комплекты Smart Retrofit для перевода устаревших роботов на ИИ-управление с экономией >85%.",
                "Коллаборативные модули Уровня 3 (BLDC QDD / волновой редуктор + EtherCAT) под управлением Robo_I_Studio.",
            ]),
        ],
        "s13_banner": "Технологический задел: независимость от типа привода и 100% отечественная схемотехника защищают заказчика от санкций и блокировок.",
        # Slide 14
        "s14_top": "Готовность к живой демонстрации",
        "s14_kicker": "РАБОТАЮЩАЯ В ЛАБОРАТОРИИ СИСТЕМА — ГОТОВА К ИСПЫТАНИЯМ СЕГОДНЯ",
        "s14_title": "Итоги и готовность к живой демонстрации",
        "s14_sub": "Приглашаем преподавателей и индустриальных экспертов лично протестировать телеуправление и Robo_I_Studio_V7.2 прямо сейчас",
        "s14_cards": [
            ("1. 100% суверенный инженерный стек", "6-слойные модульные шарниры, плата V4 ESP32-S3, прошивка AS5600 с фильтром 1€, 3 камеры и Robo_I_Studio_V7.2 созданы нами."),
            ("2. Полная готовность на стенде", "Двурукий комплекс, калибровка нуля в 1 клик, 3-камерный захват MJPG, защита E-STOP и обученные модели ACT готовы к тесту."),
            ("3. Прямой путь в индустрию", "Готовый практикум для вузов сегодня + прозрачное масштабирование приводов (STS3215 → Closed-Loop Stepper → BLDC FOC) для заводов."),
        ],
        "s14_cta_t": "Спасибо за внимание — приглашаем протестировать Robo I вживую",
        "s14_cta_s": "Возьмите в руку ведущий манипулятор Leader Arm, проверьте отклик и интерфейс Robo_I_Studio_V7.2 и задайте вопросы!",
    },

    "AR": {
        "lang": "ar",
        "dir": "rtl",
        "title": "Robo I — العرض الهندسي والصناعي المطور V3 | Robo_I_Studio_V7.2",
        "brand_top": f"منصة {ltr('Robo I')} المعيارية للروبوتات والذكاء الاصطناعي الصناعي",
        "tag_top": "ROBO I PLATFORM  |  ROBO_I_STUDIO_V7.2  |  LAB TO FACTORY V3",
        "slide_word": "شريحة",
        "of_word": "من",
        "footer_right": f"منصة {ltr('Robo I')} &nbsp;|&nbsp; {ltr('Robo_I_Studio_V7.2')} &nbsp;|&nbsp; تطوير هندسي وصناعي متكامل 100%",
        # Slide 1
        "s1_pill": "الإصدار الهندسي والصناعي الثالث — تقييم الأساتذة والشركاء الصناعيين",
        "s1_h1": f'منصة <span class="accent">{ltr("Robo I")}</span> الروبوتية المتكاملة',
        "s1_h2": f"ذراع معياري {ltr('6-DOF')} وبيئة {ltr('Robo_I_Studio_V7.2')} تربط معامل الجامعات بخطوط الإنتاج الذكية",
        "s1_card_t": "عقل برمجي وإلكتروني موحّد — من التدريب الهندسي إلى خلايا المصانع",
        "s1_bullets": [
            f"<strong>تطوير داخلي 100%:</strong> الميكانيكا المعيارية، بوردة القوى {ltr('V4 ESP32-S3')}، فيرموير {ltr('AS5600')}، الرؤية بـ 3 كاميرات، واستوديو الذكاء المحلي من بناء فريقنا.",
            f"<strong>عقل مستقل عن نوع المحرك:</strong> نفس ذراع القائد وسياسات {ltr('ACT')} تقود سيرفوهات {ltr('STS3215')} ومحركات {ltr('Closed-Loop Stepper')} ومشغلات {ltr('BLDC FOC')} الصناعية.",
            f"<strong>إعادة تدريب المهمة في 15 دقيقة:</strong> تعليم الروبوت باليد محلياً أوفلاين بدون برمجة {ltr('PLC')} معقدة ومع حماية كاملة لبيانات المصنع.",
        ],
        "s1_img_cap": f"رندر هندسي ثلاثي الأبعاد محدّث لملفات {ltr('STL')} وملفات {ltr('URDF')} الفعلية (قبضة مفتوحة بدون أي تداخل هندسي)",
        "s1_badges": [
            ("تطوير داخلي 100%", ltr("Mechanics, V4 PCB & Studio")),
            (f"إنكودرات {ltr('12-Bit')}", ltr("AS5600 • 4096 Steps/Rev")),
            ("3 فئات محركات", ltr("Servo → Stepper → BLDC FOC")),
            ("إعادة تدريب في 15 د", ltr("100% Offline Factory AI")),
        ],
        # Slide 2
        "s2_top": "الرؤية الهندسية والمقارنة السوقية",
        "s2_kicker": "كسر احتكار الصناديق المغلقة والاعتماد على الموردين الخارجيين",
        "s2_title": f"المشكلة والحل: لماذا بنينا منظومة {ltr('Robo I')} من الصفر؟",
        "s2_sub": f"مقارنة مباشرة بين الأذرع المستوردة المغلقة ({ltr('350,000+ RUB')}) وبين منصتنا المفتوحة القابلة للتوسع الصناعي",
        "s2_th": ["معيار التقييم الهندسي", f"الأذرع التجارية المغلقة ({ltr('350k+ RUB')})", f"منظومة {ltr('Robo I')} وبيئة {ltr('Robo_I_Studio_V7.2')} (تطويرنا 100%)"],
        "s2_rows": [
            ("الشفافية الهندسية والتخصيص", "صندوق أسود مقفول: بوردات محتكرة وفيرموير مغلق؛ لا يستطيع الطالب أو مهندس المصنع فحص الطبقات أو تعديلها.", f"معمارية مفتوحة بالكامل: مفاصل مفككة من 6 طبقات، بوردة {ltr('V4 ESP32-S3')} مفتوحة في برنامج {ltr('KiCad')} وتحكم كامل بالبرمجيات."),
            ("التكلفة الرأسمالية والصيانة", f"تكلفة باهظة تتجاوز {ltr('350,000 RUB')}؛ أي عطل في التروس يوقف الخط لأسابيع بانتظار قطع غيار مستوردة.", f"توفير يصل إلى 85%: قطع معيارية من {ltr('CF-PETG')} أو الألمنيوم، محامل قياسية، واستبدال أي جزء في 5 دقائق."),
            ("مرونة إعادة التدريب وأمن البيانات", f"تتطلب 3 إلى 5 أيام من برمجة {ltr('PLC / G-Code')} أو سحابة أجنبية تكشف صور خطوط الإنتاج.", f"تدريب باليد في 15 دقيقة فقط: تدريب {ltr('ACT')} محلي 100% أوفلاين وتشغيل ذاتي بـ 3 كاميرات داخل المصنع."),
            ("قابلية التوسع الصناعي للمحركات", "محصورة في نوع محركات واحد ثابت؛ لا يمكن ترقية نموذج المعمل الجامعي للأحمال الصناعية.", f"قيادة موحّدة لـ 3 فئات: سيرفوهات {ltr('STS3215')} ثم {ltr('Closed-Loop Stepper')} عبر {ltr('CAN')} ثم {ltr('BLDC FOC')} الصناعية."),
        ],
        "s2_banner": "النتيجة: يتقن المهندس معمارية واحدة مفتوحة في الجامعة وينقل نفس نماذج الذكاء الاصطناعي مباشرة إلى أرض المصنع.",
        # Slide 3
        "s3_top": f"التشريح الميكانيكي ({ltr('6-DOF')})",
        "s3_kicker": f"هندسة مطابقة 100% لتجميع ملفات {ltr('STL / URDF')} الفعلية",
        "s3_title": f"التشريح الميكانيكي للذراع المعياري {ltr('Robo I')} ذي الستة محاور",
        "s3_sub": f"ستة محاور دورانية، هيكل {ltr('CF-PETG')} مقوّى، سيرفوهات تسلسلية مستطيلة ({ltr('STS3215')})، ومحامل كريات فولاذية",
        "s3_axes": [
            (f"1. القاعدة ({ltr('Base')})", "J1 • 360°", "دوران أفقي كامل لمسح خلية العمل بالكامل على محمل كريات فولاذي عريض."),
            (f"2. الكتف ({ltr('Shoulder')})", "J2 • High Torque", f"محور الرفع الرئيسي المدعوم بمشغل تسلسلي مستطيل عالي العزم ({ltr('STS3215')})."),
            (f"3. المرفق ({ltr('Elbow')})", "J3 • 0..4095", f"مدى وصول واسع مع حدود أمان قصوى ودنيا مبرمجة في ذاكرة {ltr('EEPROM')}."),
            ("4. ميلان المعصم", "J4 • Pitch", "توجيه رأسي للقبضة للالتقاط العمودي من الصناديق وتغذية الماكينات."),
            ("5. دوران المعصم", "J5 • Roll", "تدوير محوري دقيق لمطابقة زاوية القطعة قبل إغلاق الفكوك."),
            (f"6. القبضة ({ltr('Gripper')})", "J6 • Open 2-Jaw", "قبضة ثنائية الفكوك واسعة الفتح مع تحديد لحظي للتيار وقوة الإمساك."),
        ],
        "s3_mat_t": "الصلابة الإنشائية وانعدام الخلوص الميكانيكي",
        "s3_mat_p": f"هياكل مطبوعة من خامة {ltr('CF-PETG')} المقوّاة بألياف الكربون ومدعّمة بمحامل كريات فولاذية وقرون سيرفو ألمنيوم ({ltr('Aluminum Servo Horns')}) لمنع أي اهتزاز وضمان تكرارية عالية.",
        "s3_img_cap": f"رندر {ltr('V3')} محدّث بإضاءة حواف واضحة: القبضة مفتوحة بالكامل فوق مكعب المعايرة الأزرق بلا أي تداخل",
        # Slide 4 (UPGRADE 2: 6-Layer Motor & Joint Breakdown)
        "s4_top": "التشريح الطبقي للمفصل والمحرك (6 طبقات)",
        "s4_kicker": "تفكيك هندسي من الخارج إلى الداخل لوحدة المفصل والمشغل الكهربائي",
        "s4_title": "المعمارية التفكيكية للمفصل والمحرك (6 طبقات داخلية متكاملة)",
        "s4_sub": f"كل مفصل في {ltr('Robo I')} — من النموذج المكتبي إلى الفئة الصناعية — يُبنى من 6 طبقات هندسية متكاملة على محور واحد",
        "s4_img_cap": f"مخطط تفكيكي محوري للطبقات الست: الهيكل {ltr('L1')} ← المحامل {ltr('L2')} ← التروس {ltr('L3')} ← المحرك {ltr('L4')} ← الدرايفر {ltr('L5')} ← الإنكودر {ltr('L6')}",
        "s4_layers": [
            (f"{ltr('L1')} • الهيكل الإنشائي الخارجي", f"حامل مطبوع من {ltr('CF-PETG')} (أو غلاف ألمنيوم مصنّع بـ {ltr('CNC')} في الفئة الصناعية) يوفر تثبيت {ltr('M3')} صلباً وتهوية حرارية."),
            (f"{ltr('L2')} • محامل الكريات الفولاذية الدقيقة", "محامل فولاذية مزدوجة تتحمل الأحمال الشعاعية والمحورية وتعزل عمود المحرك تماماً عن قوى الانحناء والخلوص."),
            (f"{ltr('L3')} • صندوق تروس التخفيض ومضاعفة العزم", "منظومة تروس معدنية مقسّاة (أسطوانية أو كوكبية أو سيكلويدية) تضاعف العزم الخارج مع الحفاظ على حجم مدمج."),
            (f"{ltr('L4')} • قلب المحرك الكهربائي (العضو الثابت والدوار)", f"ملفات نحاسية كهرومغناطيسية وعضو دوار مغناطيسي يتدرج عبر محركات {ltr('DC')} ومحركات {ltr('Closed-Loop Stepper')} ومحركات {ltr('BLDC')}."),
            (f"{ltr('L5')} • بوردة القيادة والناقل التسلسلي المدمجة", f"مرحلة قدرة {ltr('MOSFET / FOC')} مع حماية التيار والحرارة وناقل بيانات سريع ({ltr('UART 1 Mbps')} أو {ltr('CAN')})."),
            (f"{ltr('L6')} • الإنكودر المغناطيسي اللا تلامسي ({ltr('AS5600')})", f"مغناطيس قطري ({ltr('N | S')}) عبر فجوة {ltr('1.5 mm')} يمنح تغذية راجعة مطلقة بدقة {ltr('12-Bit')} ({ltr('4096')} خطوة) بلا احتكاك."),
        ],
        # Slide 5
        "s5_top": f"سر الدقة داخل المفصل: إنكودر {ltr('AS5600')} وفلتر {ltr('1€ Filter')}",
        "s5_kicker": "مقطع هندسي لمحور القائد المغناطيسي اللا تلامسي",
        "s5_title": f"داخل مفصل القائد: إنكودر {ltr('AS5600')} وفلتر {ltr('1€ Filter')} التكيفي",
        "s5_sub": f"بوردة {ltr('AS5600')} مستوية ومتمركزة محورياً على بُعد {ltr('1.5 mm')} فوق مغناطيس نيوديميوم ثنائي القطب ({ltr('N | S')})",
        "s5_kpis": [("4096", f"خطوة / دورة ({ltr('12-Bit')})"), ("0.087°", "دقة التمييز الزاوي"), ("0%", "احتكاك أو تآكل ميكانيكي")],
        "s5_c1_t": f"القياس المغناطيسي المحوري اللا تلامسي ({ltr('AS5600')})",
        "s5_c1_b": [
            f"تُثبّت بوردة {ltr('AS5600')} الدائرية أفقياً وبتمركز محوري تام على مسافة {ltr('1.5 mm')} فوق مغناطيس نيوديميوم ممغنط قطرياً ({ltr('N | S')}) على نهاية عمود الدوران.",
            "يلغي تماماً تآكل المقاومات المتغيرة والمناطق الميتة والاحتكاك، ليوفر حركة خفيفة كالريشة وعمراً افتراضياً غير محدود.",
        ],
        "s5_c2_t": f"معالجة الإشارة المدمجة على {ltr('ESP32-C3')}",
        "s5_c2_b": [
            f"<strong>فك الالتفاف المستمر ({ltr('Unwrapping')}):</strong> تتبع سلس للدوران عبر الحد {ltr('0 ↔ 4095')} دون أي قفزات مفاجئة.",
            f"<strong>فلتر {ltr('1€ Filter')} التكيفي:</strong> يمنع الرعشة الدقيقة عند السكون ويحافظ على استجابة فورية بلا تأخير عند الحركة السريعة.",
            "<strong>تشخيص حي للمغناطيس:</strong> يعرض جودة المجال المغناطيسي (ممتازة / قريب / بعيد) لكل مفصل مباشرة في الواجهة.",
        ],
        "s5_svg_labels": {
            "axis": "محور الدوران",
            "pcb": "بوردة الحساس الأفقية",
            "mag": "مغناطيس نيوديميوم قطري",
            "brg": "محمل كريات فولاذي",
            "hsg": "هيكل المفصل المطبوع",
        },
        "s5_img_cap": f"مقطع هندسي دقيق: بوردة {ltr('AS5600')} الأفقية وفجوة {ltr('1.5 mm')} فوق المغناطيس ({ltr('N | S')})",
        # Slide 6
        "s6_top": f"إلكترونيات القوى وبوردة {ltr('ESP32-S3')}",
        "s6_kicker": f"رندر ثلاثي الأبعاد حقيقي لبوردتنا {ltr('V4.kicad_pcb')} من {ltr('KiCad 10')}",
        "s6_title": f"معمارية إلكترونيات القوى وبوردة التحكم {ltr('ESP32-S3')} المخصصة",
        "s6_sub": f"بوردة {ltr('V4')} الفعلية: معالج {ltr('ESP32-S3-WROOM-1')}، محول {ltr('5V/8A TPS54560')}، مرشح {ltr('LC/Pi')}، منفذ {ltr('USB-C')} وتأريض النجمة",
        "s6_img_cap": f"رندر ثلاثي الأبعاد حقيقي لبوردتنا {ltr('V4.kicad_pcb')} المزودة بمعالج {ltr('ESP32-S3')} وستة منافذ سيرفو تسلسلية",
        "s6_c1_t": f"خط قدرة نبضي {ltr('5V / 8A')} بشريحة {ltr('TPS54560')}",
        "s6_c1_p": f"محول خفض نبضي عالي الكفاءة من دخل {ltr('8–12V DC')} يغذي السيرفوهات الستة تحت أقصى عزم متزامن دون ارتفاع حرارة.",
        "s6_c2_t": f"مرشح {ltr('LC / Pi')} ضد إعادة التشغيل",
        "s6_c2_p": f"ملف خنق متوالي + مكثف كيميائي كبير + مكثفات سيراميكية لامتصاص صدمات سحب التيار ومنع إعادة تشغيل {ltr('ESP32-S3')}.",
        "s6_c3_t": f"تأريض النجمة ومنظم منطق {ltr('3.3V')} معزول",
        "s6_c3_p": f"تغذية {ltr('3.3V')} مستقلة للمنطق مع ربط أرضي القدرة وأرضي الإشارة في نقطة نجمة وحيدة ({ltr('Net-Tie Star GND')}) لحماية إشارات {ltr('I2C / UART')}.",
        # Slide 7
        "s7_top": f"التحكم التوأمي اللحظي ({ltr('Leader-Follower')})",
        "s7_kicker": "لقطة حقيقية أثناء الحركة لمنصة الذراعين في معملنا",
        "s7_title": f"التحكم التوأمي اللحظي ({ltr('Leader-Follower')}) بزمن استجابة {ltr('&lt;10 ms')}",
        "s7_sub": f"ذراع القائد الخفيف ({ltr('ESP32 + AS5600')}) ينقل حركة اليد فوراً للذراع التابع عبر ناقل {ltr('1 Mbps')}",
        "s7_img_cap": "صورة حقيقية أثناء التشغيل: اقتراب الذراع التابع لالتقاط المكعب الأزرق وذراع القائد يميناً",
        "s7_kpis": [("&lt;10 ms", "زمن الاستجابة الكلي"), ("1 Mbps", "سرعة الناقل التسلسلي"), ("1-Click", "معايرة نسبية للصفر")],
        "s7_c1_t": f"توأم كينماتيكي عديم المقاومة ({ltr('Leader Arm')})",
        "s7_c1_p": f"استبدال المحركات الثقيلة بإنكودرات {ltr('AS5600')} لا تلامسية تُقرأ بتردد {ltr('~100 Hz')} عبر {ltr('COM41')} يمنح المشغّل توجيهاً يدوياً خفيفاً وطبيعياً بلا مقاومة.",
        "s7_c2_t": "المعايرة النسبية بضغطة زر واحدة",
        "s7_c2_p": f"ضع الذراعين في أي وضعية متطابقة واضغط {ltr('Calibrate Zero')}: يحفظ الاستوديو فرق الإزاحة {ltr('Offset = Follower − Leader')} للمفاصل الستة مع فصل العزم تلقائياً عند الاتصال.",
        # Slide 8
        "s8_top": "نظام الرؤية الحاسوبية بـ 3 كاميرات",
        "s8_kicker": "لقطات متزامنة حقيقية من داتاسيت معملنا",
        "s8_title": f"منظومة الرؤية بـ 3 كاميرات ({ltr('Top + Wrist + Front')})",
        "s8_sub": f"تكامل السياق العام ({ltr('Top')}) مع محاذاة المكعب الأزرق داخل الفكوك ({ltr('Wrist')}) وتأكيد الارتفاع والوضع ({ltr('Front')})",
        "s8_cams": [
            (f"الكاميرا العلوية ({ltr('Top')})", "رؤية شاملة تحدد موقع المكعب الأزرق داخل مستطيل العمل وموقع الطبق الأبيض المستهدف."),
            (f"كاميرا المعصم ({ltr('Wrist')})", "لقطة قريبة حادة تُظهر المكعب الأزرق المضلّع متمركزاً بدقة بين فكي القبضة السوداء!"),
            (f"الكاميرا الأمامية ({ltr('Front')})", "زاوية جانبية أمامية تراقب الخلوص الرأسي ولحظة وضع المكعب الأزرق داخل الطبق الأبيض."),
        ],
        "s8_pipe": ["3× USB CAMERAS", "MJPG 30 FPS VISION", "12-BIT JOINT FUSION", "ACT AI POLICY"],
        "s8_pipe_sub": ["Top + Wrist + Front", "التقاط متزامن", "دمج الصور والمفاصل الستة", "التقاط وفرز ذاتي"],
        # Slide 9 (UPGRADE 5.1)
        "s9_top": f"مركز التحكم {ltr('Robo_I_Studio_V7.2')}",
        "s9_kicker": "لقطة شاشة حقيقية مزودة بمؤشرات مرقّمة لأقسام الواجهة",
        "s9_title": f"مركز التحكم والتدريب المحلي المتكامل {ltr('Robo_I_Studio_V7.2')}",
        "s9_sub": f"واجهة موحّدة لمزامنة الأذرع وفحص الكاميرات الثلاث وتسجيل البيانات وتدريب سياسة {ltr('ACT')} محلياً",
        "s9_callouts": [
            "① الأذرع ومزامنة الصفر",
            f"② إعداد 3 كاميرات {ltr('MJPG')}",
            "③ مسجّل الداتاسيت",
            f"④ تدريب وتشغيل {ltr('ACT')}",
        ],
        "s9_img_cap": f"لقطة حقيقية لبرنامج {ltr('Robo_I_Studio_V7.2')} مع مؤشرات الأقسام (① الأذرع • ② الكاميرات • ③ التسجيل • ④ الذكاء)",
        "s9_cards": [
            (f"① الأذرع ومزامنة الصفر ({ltr('COM41 / COM42')})", f"تهيئة التابع ({ltr('COM42')}) والقائد ({ltr('AS5600 COM41')})، مزامنة الصفر بضغطة زر، وإيقاف الطوارئ الفوري {ltr('E-STOP')}."),
            (f"② فاحص الكاميرات الثلاث ({ltr('MJPG 30 FPS')})", f"ربط الكاميرات الثلاث ({ltr('Top / Wrist / Front')}) بدقة {ltr('640×480 @ 30fps')} مع معاينة مباشرة فورية."),
            ("③ مسجّل الحلقات المتزامن", f"تسجيل مسارات المفاصل بدقة {ltr('12-Bit')} مع الكاميرات الثلاث في داتاسيت محلي نظيف بتحكم كامل."),
            (f"④ التدريب المحلي والتشغيل الذاتي ({ltr('CUDA ACT')})", f"تدريب شبكة {ltr('ACT')} أوفلاين بضغطة زر ({ltr('5k / 15k / 25k')}) وتشغيل الذراع ذاتياً بالرؤية الحاسوبية."),
        ],
        # Slide 10
        "s10_top": f"تدريب الذكاء في 15 دقيقة بدون {ltr('PLC')}",
        "s10_kicker": "وداعاً لأيام البرمجة الصناعية المعقدة — التدريب بالعرض اليدوي",
        "s10_title": f"تدريب المهام الصناعية في 3 خطوات فطرية (سياسة {ltr('ACT')})",
        "s10_sub": f"استبدال 3 إلى 5 أيام من برمجة {ltr('PLC / G-Code')} بعرض يدوي مدته 15 دقيقة فقط",
        "s10_steps": [
            ("العرض باليد", "تسجيل القائد + 3 كاميرات", f"يوجه المشغّل ذراع القائد الخفيف لأداء المهمة (15–30 مرة)، ويسجل {ltr('Robo_I_Studio_V7.2')} الزوايا والكاميرات الثلاث بتزامن تام.", f"15 دقيقة بدلاً من أيام برمجة {ltr('PLC')}!"),
            ("تدريب محلي بضغطة زر", f"سياسة {ltr('ACT')} أوفلاين 100%", f"اضغط {ltr('Launch Local Training')}؛ تتدرب شبكة {ltr('ACT')} محلياً على {ltr('GPU')} بتحسين {ltr('TF32')} دون خروج أي صورة خارج المصنع.", "حماية مطلقة لأسرار خطوط الإنتاج"),
            ("التشغيل الذاتي المستقل", "حلقة مغلقة بالرؤية", f"اضغط {ltr('Run Autonomous Policy')}؛ يتكيف الذراع التابع بصرياً مع تغيّر مواضع القطع وينفذ المهمة باستمرارية ودقة.", f"يعمل على فئات {ltr('Servo / Stepper / BLDC')}"),
        ],
        "s10_banner": "جسر المعمل إلى المصنع: تأهيل الفني أو المهندس في 45 دقيقة لإعادة برمجة خطوط الإنتاج المتغيرة باليد.",
        # Slide 11 (UPGRADE 4: Heavily Strengthened Industrial Showcase)
        "s11_top": "خارطة النشر الصناعي والعائد الاستثماري",
        "s11_kicker": "جسر حقيقي ينقل الذكاء الروبوتي من معمل الجامعة إلى خطوط الإنتاج",
        "s11_title": "التطبيقات الصناعية: 4 قطاعات إنتاجية ومعملية عالية العائد",
        "s11_sub": f"تغيير مهمة خط الإنتاج باليد في 15 دقيقة وتشغيل خلايا أتمتة أوفلاين 100% بدون إعادة برمجة {ltr('PLC')}",
        "s11_kpis": [
            ("15 دقيقة", f"لإعادة تدريب المهمة (بدل أيام {ltr('PLC')})"),
            (f"بدون {ltr('PLC')}", f"لا حاجة لكود {ltr('G-Code')} معقد"),
            ("أوفلاين 100%", "أمن كامل لبيانات وكاميرات المصنع"),
            ("توفير 85%", "في التكلفة الرأسمالية عبر الترقية"),
        ],
        "s11_verts": [
            (f"1. تصنيع الإلكترونيات والفحص البصري ({ltr('Visual QC')})", "فرز البوردات وتجميع المكونات آلياً", f"التقاط وتجهيز المكونات الإلكترونية وفحص جودة بوردات {ltr('PCB')} بصرياً (مقبول / مرفوض) عبر كاميرتي {ltr('Top + Wrist')}."),
            (f"2. تغذية ماكينات {ltr('CNC')} والليزر ومزارع الطباعة", "تحميل وتفريغ مستمر للقطع على مدار الساعة", f"تغذية الخامات وسحب القطع المصنعة من مخارط {ltr('CNC')} المكتبية وأجهزة الوسم بالليزر ومزارع الطباعة ثلاثية الأبعاد بمرونة فائقة."),
            ("3. أتمتة المعامل الكيميائية والطبية", "مناولة آمنة محددة العزم للعينات والأنابيب", "نقل القوارير الزجاجية وأنابيب الطرد المركزي وأطباق الكواشف بحماية لحظية لقوة القبضة دون إرهاق بشري أو تلوث للعينات."),
            ("4. أطقم الترقية الصناعية الذكية للمصانع", "تحديث الأذرع القديمة بتوفير يتجاوز 85%", f"تحويل الأذرع الصناعية أو التعليمية التقليدية إلى روبوتات ذكية بإضافة حزمة إنكودرات {ltr('AS5600')} وبوردة {ltr('V4 ESP32-S3')} وعقل {ltr('Robo_I_Studio')}."),
        ],
        "s11_banner": "تكامل التعليم والصناعة: تجهز الجامعة 10 محطات طلابية بتكلفة ذراع مستورد واحد، وتخرّج مهندسين جاهزين فوراً لتشغيل خلايا المصانع.",
        # Slide 12 (UPGRADE 3: NEW Dedicated Slide — Industrial Actuators Scalability)
        "s12_top": "قابلية التوسع للمحركات الصناعية",
        "s12_kicker": "عقل برمجي واحد يقود ثلاث فئات من المحركات والمشغلات",
        "s12_title": "التوسع العتادي للمحركات: من السيرفو المكتبي إلى المشغلات الصناعية",
        "s12_sub": f"نفس ذراع القائد ونظام الـ 3 كاميرات وسياسات {ltr('ACT')} تعمل بسلاسة عبر 3 مستويات من المحركات دون تغيير البرمجيات",
        "s12_tiers": [
            ("الفئة 1 • المنصة الحالية", "سيرفوهات الناقل الذكية", ltr("STS3215 • UART 1 Mbps"), "تكلفة اقتصادية جداً، تصميم مستطيل مدمج وتجميع مطبوع سريع — مثالية لمعامل الجامعات والبحث العلمي والفرز المكتبي الخفيف."),
            ("الفئة 2 • الترقية الصناعية المتوسطة", "محركات خطوية مغلقة الحلقة", ltr("NEMA 17 / 23 + AS5600 / MT6816 • CAN / RS485"), "عزم تثبيت عالٍ، انعدام تام لفقدان الخطوات تحت الحمل، كشف التعثر، واعتمادية صناعية بجزء بسيط من سعر سيرفوهات المصانع."),
            ("الفئة 3 • الروبوتات التعاونية الثقيلة", f"مشغلات {ltr('BLDC')} بتحكم {ltr('FOC')}", ltr("QDD / Cycloidal / Harmonic • CAN-FD / EtherCAT"), f"حمولة عالية ({ltr('5–12+ kg')})، خلوص شبه صفري، واستشعار لحظي للعزم والتصادم للعمل التعاوني الآمن بجوار العمال."),
        ],
        "s12_th": ["المواصفة الهندسية", f"الفئة 1: سيرفو {ltr('STS3215')}", f"الفئة 2: {ltr('Closed-Loop Stepper')}", f"الفئة 3: مشغل {ltr('BLDC + FOC')}"],
        "s12_rows": [
            ("الحمولة ودقة التكرار", ltr("0.3–0.5 kg  |  ±0.5 mm"), f"{ltr('1.5–3.5 kg  |  ±0.1 mm')} (بلا فقد خطوات)", ltr("5.0–12+ kg  |  ±0.02–0.05 mm")),
            ("ناقل الاتصال الصناعي", ltr("UART Half-Duplex (1 Mbps)"), ltr("Industrial CAN 2.0B / RS485"), ltr("Real-Time CAN-FD / EtherCAT (1 kHz)")),
            ("حلقة التحكم والحساسات", f"حساس {ltr('12-Bit')} وحدود {ltr('EEPROM')}", f"إنكودر {ltr('AS5600 / MT6816')} وحماية تعثر", f"تحكم شعاعي {ltr('FOC')} وإنكودر مزدوج"),
        ],
        # Slide 13 (Roadmap)
        "s13_top": "خارطة الطريق التقنية والصناعية",
        "s13_kicker": "مراحل التطوير نحو الجيل الصناعي القادم",
        "s13_title": f"خارطة الطريق: الأوامر الصوتية أوفلاين، نماذج {ltr('VLA')}، والتوسع الصناعي",
        "s13_sub": f"تدرج هندسي مدروس ينقل {ltr('Robo I')} من المعامل الأكاديمية إلى خلايا الفئة الثانية والثالثة في المصانع",
        "s13_phases": [
            (ltr("PHASE Q1–Q2"), f"الأوامر الصوتية وذراع {ltr('NEMA')} المغلق", ltr("Offline Voice & Tier-2 Stepper"), [
                "توجيه المهام بالأوامر الصوتية محلياً أوفلاين («افرز البوردات المعيبة في الصندوق ب») دون إنترنت.",
                f"إطلاق النموذج الصناعي من الفئة الثانية بمحركات {ltr('NEMA 17/23')} مغلقة الحلقة وناقل {ltr('CAN')}.",
            ]),
            (ltr("PHASE Q3–Q4"), f"نماذج {ltr('VLA')} للتعميم الصناعي", ltr("Vision-Language-Action"), [
                f"دمج نماذج {ltr('VLA')} محلية خفيفة للتعامل مع قطع جديدة وأسطح معدنية لامعة وإضاءة المصانع المتغيرة.",
                "تصحيح المسار التلقائي وتفادي العوائق والتنسيق بين ذراعين في الوقت الفعلي.",
            ]),
            (ltr("SCALE-UP"), f"أطقم الترقية ومشغلات {ltr('BLDC FOC')}", ltr("Retrofit Kits & Tier-3 Cobots"), [
                "طرح أطقم الترقية الذكية للمصانع لتحديث الأذرع القديمة بتوفير يتجاوز 85% من التكلفة الرأسمالية.",
                f"إطلاق مفاصل الفئة الثالثة ({ltr('BLDC QDD / Harmonic')}) بناقل {ltr('EtherCAT / CAN-FD')} تحت قيادة {ltr('Robo_I_Studio')}.",
            ]),
        ],
        "s13_banner": "الميزة التنافسية المستدامة: استقلال البرمجيات عن نوع المحرك مع إلكترونيات مفتوحة يمنح المصانع والجامعات سيادة تقنية كاملة.",
        # Slide 14 (Summary & Live Demo)
        "s14_top": "الجاهزية للعرض الحي والأسئلة",
        "s14_kicker": "منظومة حقيقية تعمل في معملنا اليوم — جاهزة للتجربة المباشرة",
        "s14_title": "الملخص والجاهزية الكاملة للعرض الحي",
        "s14_sub": f"ندعو الأساتذة والخبراء الصناعيين لتجربة التحكم التوأمي باليد واستعراض {ltr('Robo_I_Studio_V7.2')} مباشرة الآن",
        "s14_cards": [
            ("1. سيادة هندسية داخلية 100%", f"مفاصل معيارية من 6 طبقات، بوردة {ltr('V4 ESP32-S3')}، فيرموير {ltr('AS5600')} بفلتر {ltr('1€')}، الرؤية الثلاثية، وبيئة {ltr('Robo_I_Studio_V7.2')} من بناء فريقنا."),
            ("2. مختبرة وشغالة على الطاولة الآن", f"الذراعان، معايرة {ltr('12-Bit')} بضغطة زر، الكاميرات الثلاث، حماية {ltr('E-STOP')}، وموديلات {ltr('ACT')} المدرّبة جاهزة للتجربة."),
            ("3. مسار واضح من الجامعة للمصنع", f"محطة معملية جاهزة اليوم مع قابلية توسع مباشرة عبر 3 فئات محركات {ltr('(STS3215 → Stepper → BLDC FOC)')}."),
        ],
        "s14_cta_t": f"شكراً لحضوركم — مرحباً بكم في التجربة الحية لمنظومة {ltr('Robo I')}",
        "s14_cta_s": f"تفضلوا بتحريك ذراع القائد ({ltr('Leader Arm')}) بأنفسكم ومعاينة {ltr('Robo_I_Studio_V7.2')} وطرح الأسئلة الفنية ({ltr('Live Demo & Q&A')})",
    },
}


def build_html(lang_key):
    c = CONTENT[lang_key]
    is_rtl = c["dir"] == "rtl"
    align = "right" if is_rtl else "left"
    border_side = "border-right" if is_rtl else "border-left"
    pad_side = "padding-right" if is_rtl else "padding-left"
    bullet_pos = "right: 0;" if is_rtl else "left: 0;"
    font_stack = (
        "'Cairo', 'Segoe UI', 'Tahoma', 'Arial', sans-serif"
        if is_rtl
        else "'Inter', 'Segoe UI', 'Arial', sans-serif"
    )

    def footer(n):
        pill = f'<span class="footer-pill">{c["slide_word"]} {n} {c["of_word"]} 14</span>'
        return f'<div class="footer">{pill}<span>{c["footer_right"]}</span></div>'

    def topbar(title_txt, code_txt):
        return f'''<div class="topbar">
          <div class="topbar-main"><span class="dot-live"></span><span>{title_txt}</span></div>
          <div class="topbar-code" dir="ltr">{code_txt}</div>
        </div>'''

    # Slide 1
    s1_bullets_html = "".join(f"<li>{b}</li>" for b in c["s1_bullets"])
    s1_badges_html = "".join(
        f'<div class="badge-item"><div class="badge-main">{m}</div><div class="badge-sub">{s}</div></div>'
        for m, s in c["s1_badges"]
    )

    # Slide 2
    s2_rows_html = "".join(
        f'<tr><td class="col-crit">{r[0]}</td><td class="col-bad">{r[1]}</td><td class="col-good">{r[2]}</td></tr>'
        for r in c["s2_rows"]
    )

    # Slide 3
    s3_axes_html = "".join(
        f'<div class="axis-card"><div class="axis-head"><span class="axis-name">{a[0]}</span><span class="axis-tag" dir="ltr">{a[1]}</span></div><div class="axis-desc">{a[2]}</div></div>'
        for a in c["s3_axes"]
    )

    # Slide 4 (UPGRADE 2: 6-Layer Motor & Joint Breakdown)
    s4_svg = make_6layer_motor_svg()
    layer_styles = [
        ("card-cyan", ""),
        ("card-slate", "slate"),
        ("card-amber", "amber"),
        ("card-rose", "rose"),
        ("card-purple", "purple"),
        ("card-emerald", "emerald"),
    ]
    s4_layers_html = "".join(
        f'''<div class="card {cc}" style="padding:6px 12px;">
          <div class="card-title {tc}" style="font-size:12.6px; margin-bottom:2px;">{lt}</div>
          <p style="font-size:11.1px; line-height:1.36;">{lp}</p>
        </div>'''
        for (lt, lp), (cc, tc) in zip(c["s4_layers"], layer_styles)
    )

    # Slide 5
    s5_kpis_html = "".join(
        f'<div class="kpi-box"><div class="kpi-val" dir="ltr">{v}</div><div class="kpi-lbl">{l}</div></div>'
        for v, l in c["s5_kpis"]
    )
    s5_c1_html = "".join(f"<li>{b}</li>" for b in c["s5_c1_b"])
    s5_c2_html = "".join(f"<li>{b}</li>" for b in c["s5_c2_b"])
    s5_svg = make_as5600_svg(c["s5_svg_labels"])

    # Slide 7
    s7_kpis_html = "".join(
        f'<div class="kpi-box"><div class="kpi-val" dir="ltr">{v}</div><div class="kpi-lbl">{l}</div></div>'
        for v, l in c["s7_kpis"]
    )

    # Slide 8
    cam_files = [
        "images_authentic/real_cam_top_cube.png",
        "images_authentic/real_cam_wrist.png",
        "images_authentic/real_cam_front.png",
    ]
    cam_borders = ["card-cyan", "card-emerald", "card-purple"]
    cam_tcolors = ["", "emerald", "purple"]
    s8_cams_html = "".join(
        f'''<div class="card {cb}" style="padding:10px 12px; display:flex; flex-direction:column; gap:7px;">
          <div class="card-title {ct}" style="margin-bottom:0; font-size:13.5px;">{title}</div>
          <div class="cam-thumb"><img src="{img}" alt="Camera View"/></div>
          <p style="font-size:11.6px; line-height:1.42;">{desc}</p>
        </div>'''
        for (title, desc), img, cb, ct in zip(c["s8_cams"], cam_files, cam_borders, cam_tcolors)
    )

    # Slide 9 (UPGRADE 5.1: 4 Numbered Callout Overlays on Studio Screenshot)
    co = c["s9_callouts"]
    s9_colors = ["card-cyan", "card-emerald", "card-amber", "card-purple"]
    s9_tcolors = ["", "emerald", "amber", "purple"]
    s9_cards_html = "".join(
        f'<div class="card {cc}" style="padding:9px 13px;"><div class="card-title {tc}" style="font-size:13.2px; margin-bottom:3px;">{t}</div><p style="font-size:11.5px; line-height:1.4;">{p}</p></div>'
        for (t, p), cc, tc in zip(c["s9_cards"], s9_colors, s9_tcolors)
    )

    # Slide 10
    s10_styles = [
        ("card-cyan", "", "#38bdf8", "rgba(6,182,212,0.12)", "rgba(6,182,212,0.35)", "#e0f2fe"),
        ("card-amber", "amber", "#fbbf24", "rgba(245,158,11,0.12)", "rgba(245,158,11,0.35)", "#fef3c7"),
        ("card-emerald", "emerald", "#34d399", "rgba(16,185,129,0.14)", "rgba(16,185,129,0.4)", "#d1fae5"),
    ]
    s10_steps_html = ""
    for idx, ((st_t, st_s, st_p, st_f), (cc, num_c, sub_c, fbg, fbd, ftx)) in enumerate(zip(c["s10_steps"], s10_styles), 1):
        s10_steps_html += f'''
        <div class="card {cc}" style="display:flex; flex-direction:column; gap:10px;">
          <div style="display:flex; align-items:center; gap:10px;">
            <span class="step-num {num_c}">{idx}</span>
            <div>
              <div style="font-size:15px; font-weight:800; color:#ffffff;">{st_t}</div>
              <div style="font-size:11.5px; color:{sub_c}; font-weight:700;">{st_s}</div>
            </div>
          </div>
          <p>{st_p}</p>
          <div style="margin-top:auto; background:{fbg}; border:1px solid {fbd}; border-radius:8px; padding:7px 10px; font-size:11.5px; color:{ftx}; font-weight:700;">{st_f}</div>
        </div>'''

    # Slide 11 (UPGRADE 4: Industrial Deployment Blueprint & 4 Verticals + 4 ROI KPIs)
    kpi11_colors = [
        ("#38bdf8", "rgba(6,182,212,0.13)", "rgba(6,182,212,0.45)"),
        ("#34d399", "rgba(16,185,129,0.13)", "rgba(16,185,129,0.45)"),
        ("#fbbf24", "rgba(245,158,11,0.13)", "rgba(245,158,11,0.45)"),
        ("#c084fc", "rgba(168,85,247,0.13)", "rgba(168,85,247,0.45)"),
    ]
    s11_kpis_html = "".join(
        f'''<div style="background:{bgc}; border:1.4px solid {bdc}; border-radius:10px; padding:7px 10px; text-align:center;">
          <div style="font-size:16.5px; font-weight:900; color:{txc};">{kv}</div>
          <div style="font-size:10.5px; color:#e2e8f0; font-weight:700; margin-top:2px;">{kl}</div>
        </div>'''
        for (kv, kl), (txc, bgc, bdc) in zip(c["s11_kpis"], kpi11_colors)
    )
    v11_styles = [
        ("card-cyan", "", "#38bdf8"),
        ("card-amber", "amber", "#fbbf24"),
        ("card-emerald", "emerald", "#34d399"),
        ("card-purple", "purple", "#c084fc"),
    ]
    s11_verts_html = "".join(
        f'''<div class="card {cc}" style="padding:10px 14px; display:flex; flex-direction:column; gap:4px;">
          <div class="card-title {tc}" style="font-size:13.8px; margin-bottom:0;">{vt}</div>
          <div style="font-size:11px; font-weight:800; color:{sc};">{vs}</div>
          <p style="font-size:11.6px; line-height:1.42;">{vp}</p>
        </div>'''
        for (vt, vs, vp), (cc, tc, sc) in zip(c["s11_verts"], v11_styles)
    )

    # Slide 12 (UPGRADE 3: NEW Hardware-Agnostic Drive Scalability Slide)
    t12_styles = [
        ("card-cyan", "", "#38bdf8", "rgba(6,182,212,0.16)"),
        ("card-amber", "amber", "#fbbf24", "rgba(245,158,11,0.16)"),
        ("card-emerald", "emerald", "#34d399", "rgba(16,185,129,0.16)"),
    ]
    s12_tiers_html = "".join(
        f'''<div class="card {cc}" style="padding:10px 13px; display:flex; flex-direction:column; gap:5px;">
          <div style="font-family:Inter,Cairo,sans-serif; font-size:10.5px; font-weight:900; color:{ac}; letter-spacing:0.6px;">{badge}</div>
          <div class="card-title {tc}" style="font-size:14.5px; margin-bottom:0;">{tt}</div>
          <div style="background:{chip_bg}; border:1px solid {ac}; border-radius:6px; padding:3px 8px; font-family:Inter,sans-serif; font-size:10.5px; font-weight:800; color:#ffffff; align-self:flex-start;">{hw}</div>
          <p style="font-size:11.4px; line-height:1.4;">{desc}</p>
        </div>'''
        for (badge, tt, hw, desc), (cc, tc, ac, chip_bg) in zip(c["s12_tiers"], t12_styles)
    )
    s12_rows_html = "".join(
        f'''<tr>
          <td class="col-crit" style="width:21%; padding:7px 11px; font-size:11.4px;">{r[0]}</td>
          <td style="width:25%; padding:7px 11px; font-size:11.3px; color:#e0f2fe; background:rgba(6,182,212,0.08); font-weight:600;">{r[1]}</td>
          <td style="width:27%; padding:7px 11px; font-size:11.3px; color:#fef3c7; background:rgba(245,158,11,0.10); font-weight:700;">{r[2]}</td>
          <td style="width:27%; padding:7px 11px; font-size:11.3px; color:#d1fae5; background:rgba(16,185,129,0.12); font-weight:700;">{r[3]}</td>
        </tr>'''
        for r in c["s12_rows"]
    )

    # Slide 13 (Roadmap)
    s13_styles = [("card-cyan", "", "#38bdf8"), ("card-purple", "purple", "#c084fc"), ("card-emerald", "emerald", "#34d399")]
    s13_html = ""
    for (tag, pt, ps, pbs), (cc, tc, tagc) in zip(c["s13_phases"], s13_styles):
        pb_html = "".join(f"<li>{b}</li>" for b in pbs)
        s13_html += f'''
        <div class="card {cc}" style="display:flex; flex-direction:column; gap:8px;">
          <div style="font-family:Inter,sans-serif; font-size:11.5px; font-weight:800; color:{tagc}; letter-spacing:1px;">{tag}</div>
          <div class="card-title {tc}" style="font-size:15.5px; margin-bottom:0;">{pt}</div>
          <div style="font-size:11.5px; color:#94a3b8; font-weight:700;">{ps}</div>
          <ul>{pb_html}</ul>
        </div>'''

    # Slide 14 (Live Demo & Q&A)
    s14_styles = [("card-cyan", ""), ("card-emerald", "emerald"), ("card-amber", "amber")]
    s14_html = "".join(
        f'<div class="card {cc}"><div class="card-title {tc}">{t}</div><p>{p}</p></div>'
        for (t, p), (cc, tc) in zip(c["s14_cards"], s14_styles)
    )

    html = f"""<!DOCTYPE html>
<html lang="{c['lang']}" dir="{c['dir']}">
<head>
<meta charset="UTF-8" />
<title>{c['title']}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&family=Inter:wght@500;600;700;800;900&display=swap');

  :root {{
    --cyan: #06b6d4;
    --cyan-bright: #38bdf8;
    --blue: #3b82f6;
    --emerald: #10b981;
    --amber: #f59e0b;
    --rose: #f43f5e;
    --purple: #a855f7;
    --text-main: #f8fafc;
    --text-body: #cbd5e1;
    --text-muted: #94a3b8;
    --card-bg: rgba(16, 28, 52, 0.84);
    --card-bg-strong: rgba(13, 23, 44, 0.94);
    --border-subtle: rgba(56, 189, 248, 0.24);
  }}

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }}

  @page {{
    size: 1280px 720px;
    margin: 0;
  }}

  html, body {{
    background: #040710;
    font-family: {font_stack};
    color: var(--text-main);
    width: 1280px;
  }}

  .ltr {{
    font-family: 'Inter', 'Segoe UI', 'Arial', sans-serif;
    direction: ltr;
    unicode-bidi: isolate;
    display: inline-block;
    font-weight: 700;
  }}

  .accent {{ color: var(--cyan-bright); }}

  .slide {{
    width: 1280px;
    height: 720px;
    position: relative;
    overflow: hidden;
    page-break-after: always;
    break-after: page;
    background:
      radial-gradient(circle at 12% 18%, rgba(6, 182, 212, 0.14), transparent 42%),
      radial-gradient(circle at 88% 82%, rgba(59, 130, 246, 0.14), transparent 45%),
      linear-gradient(135deg, #050a16 0%, #0a1428 55%, #071022 100%);
    display: flex;
    flex-direction: column;
  }}

  .slide:last-child {{ page-break-after: auto; break-after: auto; }}

  .slide::before {{
    content: "";
    position: absolute;
    inset: 0;
    background-image: radial-gradient(rgba(148, 163, 184, 0.10) 1px, transparent 1px);
    background-size: 28px 28px;
    pointer-events: none;
    z-index: 0;
  }}

  .topbar {{
    position: relative;
    z-index: 2;
    height: 44px;
    padding: 0 34px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: rgba(8, 15, 32, 0.88);
    border-bottom: 1.5px solid rgba(6, 182, 212, 0.45);
    flex-shrink: 0;
  }}

  .topbar-main {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 13px;
    font-weight: 700;
    color: var(--cyan-bright);
  }}

  .dot-live {{
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: var(--cyan);
    box-shadow: 0 0 10px var(--cyan);
  }}

  .topbar-code {{
    font-family: 'Inter', 'Segoe UI', sans-serif;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 1.2px;
    color: var(--text-muted);
  }}

  .content {{
    position: relative;
    z-index: 2;
    flex: 1;
    padding: 15px 36px 13px 36px;
    display: flex;
    flex-direction: column;
    gap: 11px;
    min-height: 0;
  }}

  .slide-head {{
    display: flex;
    flex-direction: column;
    gap: 2px;
    {border_side}: 4px solid var(--cyan);
    {pad_side}: 14px;
    text-align: {align};
    flex-shrink: 0;
  }}

  .slide-kicker {{ font-size: 10.6px; font-weight: 800; color: var(--cyan-bright); letter-spacing: 0.4px; }}
  .slide-title {{ font-size: 22px; font-weight: 800; line-height: 1.22; color: #ffffff; }}
  .slide-sub {{ font-size: 12.4px; color: var(--text-muted); font-weight: 600; }}

  .footer {{
    position: relative;
    z-index: 2;
    height: 34px;
    padding: 0 34px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: rgba(8, 15, 32, 0.88);
    border-top: 1px solid rgba(56, 189, 248, 0.2);
    font-size: 11px;
    color: var(--text-muted);
    flex-shrink: 0;
  }}

  .footer-pill {{
    background: rgba(6, 182, 212, 0.14);
    border: 1px solid rgba(6, 182, 212, 0.35);
    color: var(--cyan-bright);
    padding: 2px 10px;
    border-radius: 999px;
    font-weight: 700;
    font-size: 10.5px;
  }}

  .card {{
    background: var(--card-bg);
    border: 1px solid var(--border-subtle);
    border-radius: 12px;
    padding: 11px 14px;
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.32);
    text-align: {align};
  }}

  .card-cyan {{ border-color: rgba(6, 182, 212, 0.52); }}
  .card-slate {{ border-color: rgba(203, 213, 225, 0.48); background: rgba(22, 33, 52, 0.84); }}
  .card-emerald {{ border-color: rgba(16, 185, 129, 0.52); background: rgba(10, 34, 30, 0.76); }}
  .card-amber {{ border-color: rgba(245, 158, 11, 0.52); }}
  .card-rose {{ border-color: rgba(244, 63, 94, 0.50); background: rgba(38, 14, 24, 0.74); }}
  .card-purple {{ border-color: rgba(168, 85, 247, 0.50); }}

  .card-title {{
    font-size: 13.8px;
    font-weight: 800;
    color: var(--cyan-bright);
    margin-bottom: 4px;
  }}

  .card-title.slate {{ color: #f1f5f9; }}
  .card-title.emerald {{ color: #34d399; }}
  .card-title.amber {{ color: #fbbf24; }}
  .card-title.rose {{ color: #fb7185; }}
  .card-title.purple {{ color: #c084fc; }}

  .card p, .card li {{
    font-size: 12px;
    line-height: 1.46;
    color: var(--text-body);
  }}

  .card ul {{
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 5px;
  }}

  .card ul li {{
    position: relative;
    {pad_side}: 15px;
  }}

  .card ul li::before {{
    content: "◆";
    position: absolute;
    {bullet_pos}
    top: 2px;
    color: var(--cyan);
    font-size: 8.5px;
  }}

  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 13px; flex: 1; min-height: 0; }}
  .grid-2-img {{ display: grid; grid-template-columns: 1.08fr 1fr; gap: 15px; flex: 1; min-height: 0; align-items: stretch; }}
  .grid-2-img-rev {{ display: grid; grid-template-columns: 1fr 1.12fr; gap: 15px; flex: 1; min-height: 0; align-items: stretch; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 13px; }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 11px; }}

  .img-frame {{
    border-radius: 13px;
    overflow: hidden;
    border: 1.5px solid rgba(6, 182, 212, 0.55);
    box-shadow: 0 0 22px rgba(6, 182, 212, 0.14), 0 12px 28px rgba(0,0,0,0.48);
    background: #070d1c;
    display: flex;
    flex-direction: column;
    min-height: 0;
  }}

  .img-body {{
    flex: 1;
    min-height: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 6px;
    background: #070d1c;
    overflow: hidden;
  }}

  .img-body img {{
    max-width: 100%;
    max-height: 100%;
    width: auto;
    height: auto;
    object-fit: contain;
    display: block;
    border-radius: 6px;
  }}

  .img-cap-bar {{
    padding: 6px 15px;
    background: rgba(8, 15, 32, 0.96);
    border-top: 1px solid rgba(56, 189, 248, 0.28);
    font-size: 10.8px;
    font-weight: 700;
    color: #e2e8f0;
    text-align: {align};
    flex-shrink: 0;
  }}

  /* Studio V7.2 Screenshot Overlay Wrapper (Exact 1540x1069 aspect ratio so % pins never drift!) */
  .studio-wrap {{
    position: relative;
    aspect-ratio: 1540 / 1069;
    max-width: 100%;
    max-height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  .studio-wrap img {{
    width: 100%;
    height: 100%;
    object-fit: contain;
    display: block;
    border-radius: 6px;
  }}

  .studio-callout {{
    position: absolute;
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 10.5px;
    font-weight: 800;
    color: #ffffff;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.78);
    white-space: nowrap;
    z-index: 5;
    line-height: 1.25;
  }}

  .co-1 {{ left: 2.5%; top: 14.8%; background: rgba(8, 51, 68, 0.96); border: 1.5px solid #38bdf8; color: #e0f2fe; }}
  .co-2 {{ left: 2.5%; top: 37.3%; background: rgba(6, 78, 59, 0.96); border: 1.5px solid #34d399; color: #d1fae5; }}
  .co-3 {{ left: 2.5%; top: 63.4%; background: rgba(120, 53, 15, 0.96); border: 1.5px solid #fbbf24; color: #fef3c7; }}
  .co-4 {{ left: 61.0%; top: 14.8%; background: rgba(88, 28, 135, 0.96); border: 1.5px solid #c084fc; color: #f3e8ff; }}

  .cam-thumb {{
    height: 192px;
    border-radius: 9px;
    overflow: hidden;
    border: 1px solid rgba(56, 189, 248, 0.35);
    background: #050a16;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  .cam-thumb img {{
    width: 100%;
    height: 100%;
    object-fit: contain;
    display: block;
  }}

  .badge-strip {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    flex-shrink: 0;
  }}

  .badge-item {{
    background: linear-gradient(135deg, rgba(6, 182, 212, 0.16), rgba(59, 130, 246, 0.12));
    border: 1px solid rgba(56, 189, 248, 0.42);
    border-radius: 10px;
    padding: 7px 10px;
    text-align: center;
  }}

  .badge-main {{ font-size: 13px; font-weight: 800; color: #ffffff; }}
  .badge-sub {{ font-size: 10.5px; color: var(--cyan-bright); margin-top: 2px; font-weight: 600; }}

  .kpi-row {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 9px; }}
  .kpi-box {{
    background: rgba(6, 182, 212, 0.1);
    border: 1px solid rgba(6, 182, 212, 0.35);
    border-radius: 10px;
    padding: 8px 9px;
    text-align: center;
  }}
  .kpi-val {{ font-family: 'Inter', sans-serif; font-size: 19px; font-weight: 800; color: var(--cyan-bright); }}
  .kpi-lbl {{ font-size: 10.5px; color: var(--text-body); font-weight: 700; margin-top: 2px; }}

  table.comp-table {{
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid rgba(56, 189, 248, 0.3);
    background: var(--card-bg-strong);
  }}

  table.comp-table th {{
    background: linear-gradient(90deg, #0e2447, #0b3450);
    color: #ffffff;
    font-size: 12.2px;
    font-weight: 800;
    padding: 9px 12px;
    text-align: {align};
    border-bottom: 1.5px solid rgba(6, 182, 212, 0.5);
  }}

  table.comp-table td {{
    padding: 8.5px 12px;
    font-size: 11.8px;
    line-height: 1.44;
    color: var(--text-body);
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
    vertical-align: top;
    text-align: {align};
  }}

  table.comp-table tr:last-child td {{ border-bottom: none; }}
  table.comp-table td.col-crit {{ font-weight: 800; color: #ffffff; width: 20%; background: rgba(15, 23, 42, 0.65); }}
  table.comp-table td.col-bad {{ color: #fda4af; background: rgba(60, 16, 28, 0.28); width: 38%; }}
  table.comp-table td.col-good {{ color: #a7f3d0; background: rgba(12, 52, 42, 0.35); width: 42%; font-weight: 600; }}

  .axis-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }}
  .axis-card {{
    background: rgba(15, 23, 42, 0.82);
    border: 1px solid rgba(56, 189, 248, 0.28);
    {border_side}: 3.5px solid var(--cyan);
    border-radius: 10px;
    padding: 7px 11px;
    text-align: {align};
  }}
  .axis-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 3px; gap: 6px; }}
  .axis-name {{ font-size: 12.5px; font-weight: 800; color: #ffffff; }}
  .axis-tag {{ font-family: 'Inter', sans-serif; font-size: 10px; font-weight: 700; color: var(--cyan-bright); background: rgba(6,182,212,0.15); padding: 1px 7px; border-radius: 6px; white-space: nowrap; }}
  .axis-desc {{ font-size: 11px; color: var(--text-body); line-height: 1.38; }}

  .step-num {{
    width: 32px;
    height: 32px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-family: 'Inter', sans-serif;
    font-weight: 900;
    font-size: 15px;
    color: #060b18;
    background: var(--cyan-bright);
    box-shadow: 0 0 12px rgba(56, 189, 248, 0.6);
    flex-shrink: 0;
  }}
  .step-num.amber {{ background: #fbbf24; box-shadow: 0 0 12px rgba(251, 191, 36, 0.55); }}
  .step-num.emerald {{ background: #34d399; box-shadow: 0 0 12px rgba(52, 211, 153, 0.55); }}

  .banner-highlight {{
    background: linear-gradient(90deg, rgba(16, 185, 129, 0.18), rgba(6, 182, 212, 0.18));
    border: 1px solid rgba(16, 185, 129, 0.5);
    border-radius: 11px;
    padding: 8px 15px;
    font-size: 12.2px;
    font-weight: 700;
    color: #ecfdf5;
    display: flex;
    align-items: center;
    gap: 10px;
    flex-shrink: 0;
  }}

  .svg-box {{
    background: rgba(8, 15, 32, 0.88);
    border: 1px solid rgba(56, 189, 248, 0.35);
    border-radius: 13px;
    padding: 6px 10px;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  .hero-h1 {{ font-size: 32px; font-weight: 900; line-height: 1.18; color: #ffffff; }}
  .hero-h2 {{ font-size: 15.2px; font-weight: 700; color: #e2e8f0; margin-top: 6px; line-height: 1.4; }}
</style>
</head>
<body>

<!-- SLIDE 1: HERO COVER (UPGRADE 1: ZERO-CLIPPING V3 ARM RENDER) -->
<section class="slide">
  {topbar(c["brand_top"], c["tag_top"])}
  <div class="content" style="justify-content:space-between;">
    <div class="grid-2-img" style="flex:1;">
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:12px;">
        <div>
          <div style="display:inline-block; background:rgba(6,182,212,0.16); border:1px solid rgba(6,182,212,0.5); color:#38bdf8; padding:4px 12px; border-radius:999px; font-size:11.2px; font-weight:800; margin-bottom:9px;">
            {c["s1_pill"]}
          </div>
          <div class="hero-h1">{c["s1_h1"]}</div>
          <div class="hero-h2">{c["s1_h2"]}</div>
        </div>
        <div class="card card-cyan">
          <div class="card-title">{c["s1_card_t"]}</div>
          <ul>{s1_bullets_html}</ul>
        </div>
      </div>
      <div class="img-frame">
        <div class="img-body"><img src="images_authentic/01_real_arm_hero_v3.png" alt="Robo I Exact V3 CAD Hero" /></div>
        <div class="img-cap-bar">{c["s1_img_cap"]}</div>
      </div>
    </div>
    <div class="badge-strip">{s1_badges_html}</div>
  </div>
  {footer(1)}
</section>

<!-- SLIDE 2: PROBLEM VS SOLUTION -->
<section class="slide">
  {topbar(c["s2_top"], "SLIDE 02  |  PROBLEM VS. SOVEREIGN INDUSTRIAL SOLUTION")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s2_kicker"]}</div>
      <div class="slide-title">{c["s2_title"]}</div>
      <div class="slide-sub">{c["s2_sub"]}</div>
    </div>
    <table class="comp-table">
      <thead><tr><th>{c["s2_th"][0]}</th><th>{c["s2_th"][1]}</th><th>{c["s2_th"][2]}</th></tr></thead>
      <tbody>{s2_rows_html}</tbody>
    </table>
    <div class="banner-highlight"><span style="font-size:17px;">★</span><span>{c["s2_banner"]}</span></div>
  </div>
  {footer(2)}
</section>

<!-- SLIDE 3: MECHANICAL ANATOMY (6-DOF) (UPGRADE 1: ZERO-CLIPPING V3 ARM RENDER) -->
<section class="slide">
  {topbar(c["s3_top"], "SLIDE 03  |  6-DOF MECHANICAL ANATOMY")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s3_kicker"]}</div>
      <div class="slide-title">{c["s3_title"]}</div>
      <div class="slide-sub">{c["s3_sub"]}</div>
    </div>
    <div class="grid-2-img-rev">
      <div style="display:flex; flex-direction:column; gap:9px; justify-content:space-between;">
        <div class="axis-grid">{s3_axes_html}</div>
        <div class="card card-emerald" style="padding:10px 14px;">
          <div class="card-title emerald" style="margin-bottom:4px;">{c["s3_mat_t"]}</div>
          <p>{c["s3_mat_p"]}</p>
        </div>
      </div>
      <div class="img-frame">
        <div class="img-body"><img src="images_authentic/01_real_arm_hero_v3.png" alt="6-DOF Anatomy V3" /></div>
        <div class="img-cap-bar">{c["s3_img_cap"]}</div>
      </div>
    </div>
  </div>
  {footer(3)}
</section>

<!-- SLIDE 4: LAYERED MOTOR & JOINT ARCHITECTURE (UPGRADE 2: 6 INTERNAL LAYERS) -->
<section class="slide">
  {topbar(c["s4_top"], "SLIDE 04  |  6-LAYER JOINT & ACTUATOR EXPLODED ARCHITECTURE")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s4_kicker"]}</div>
      <div class="slide-title">{c["s4_title"]}</div>
      <div class="slide-sub">{c["s4_sub"]}</div>
    </div>
    <div class="grid-2-img">
      <div class="img-frame">
        <div class="img-body" style="padding:0;">{s4_svg}</div>
        <div class="img-cap-bar">{c["s4_img_cap"]}</div>
      </div>
      <div style="display:flex; flex-direction:column; gap:6px; justify-content:space-between;">
        {s4_layers_html}
      </div>
    </div>
  </div>
  {footer(4)}
</section>

<!-- SLIDE 5: JOINT SENSING (AS5600 & 1 EURO FILTER) -->
<section class="slide">
  {topbar(c["s5_top"], "SLIDE 05  |  AS5600 ENCODER & 1€ ADAPTIVE FILTER")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s5_kicker"]}</div>
      <div class="slide-title">{c["s5_title"]}</div>
      <div class="slide-sub">{c["s5_sub"]}</div>
    </div>
    <div class="grid-2-img-rev">
      <div style="display:flex; flex-direction:column; gap:9px; justify-content:space-between;">
        <div class="kpi-row">{s5_kpis_html}</div>
        <div class="card card-cyan">
          <div class="card-title">{c["s5_c1_t"]}</div>
          <ul>{s5_c1_html}</ul>
        </div>
        <div class="card card-emerald">
          <div class="card-title emerald">{c["s5_c2_t"]}</div>
          <ul>{s5_c2_html}</ul>
        </div>
      </div>
      <div class="img-frame">
        <div class="img-body" style="padding:0;">{s5_svg}</div>
        <div class="img-cap-bar">{c["s5_img_cap"]}</div>
      </div>
    </div>
  </div>
  {footer(5)}
</section>

<!-- SLIDE 6: POWER ELECTRONICS & CUSTOM ESP32-S3 PCB (KEPT!) -->
<section class="slide">
  {topbar(c["s6_top"], "SLIDE 06  |  POWER ELECTRONICS & V4 ESP32-S3 PCB")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s6_kicker"]}</div>
      <div class="slide-title">{c["s6_title"]}</div>
      <div class="slide-sub">{c["s6_sub"]}</div>
    </div>
    <div class="grid-2-img" style="flex:1;">
      <div class="img-frame">
        <div class="img-body"><img src="images_authentic/04_power_pcb_architecture.png" alt="Real V4 ESP32-S3 PCB" /></div>
        <div class="img-cap-bar">{c["s6_img_cap"]}</div>
      </div>
      <div style="display:flex; flex-direction:column; gap:9px; justify-content:space-between;">
        <div class="svg-box" style="height:142px;">
          <svg viewBox="0 0 560 136" width="540" height="128" xmlns="http://www.w3.org/2000/svg" style="direction:ltr;">
            <defs>
              <marker id="aA" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1L10 5L0 9z" fill="#fbbf24"/></marker>
              <marker id="aG" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1L10 5L0 9z" fill="#34d399"/></marker>
            </defs>
            <rect x="6" y="40" width="92" height="54" rx="8" fill="rgba(6,182,212,0.18)" stroke="#38bdf8" stroke-width="1.6"/>
            <text x="52" y="63" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="11" font-weight="800">DC INPUT</text>
            <text x="52" y="81" text-anchor="middle" fill="#38bdf8" font-family="Inter,sans-serif" font-size="11" font-weight="700">8–12V</text>
            <path d="M98 56 L134 32" stroke="#fbbf24" stroke-width="2" fill="none" marker-end="url(#aA)"/>
            <path d="M98 78 L134 102" stroke="#34d399" stroke-width="2" fill="none" marker-end="url(#aG)"/>
            <rect x="140" y="6" width="128" height="50" rx="8" fill="rgba(245,158,11,0.16)" stroke="#fbbf24" stroke-width="1.6"/>
            <text x="204" y="27" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="10.5" font-weight="800">TPS54560 BUCK</text>
            <text x="204" y="44" text-anchor="middle" fill="#fbbf24" font-family="Inter,sans-serif" font-size="9.5" font-weight="700">5V / 8A Servo Rail</text>
            <path d="M268 31 L296 31" stroke="#fbbf24" stroke-width="2" fill="none" marker-end="url(#aA)"/>
            <rect x="302" y="6" width="134" height="50" rx="8" fill="rgba(245,158,11,0.16)" stroke="#fbbf24" stroke-width="1.6"/>
            <text x="369" y="26" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="10.5" font-weight="800">LC / Pi FILTER</text>
            <text x="369" y="43" text-anchor="middle" fill="#fde68a" font-family="Inter,sans-serif" font-size="9" font-weight="700">Inductor + Bulk Caps</text>
            <path d="M436 31 L460 31" stroke="#fbbf24" stroke-width="2" fill="none" marker-end="url(#aA)"/>
            <rect x="466" y="6" width="88" height="50" rx="8" fill="rgba(245,158,11,0.1)" stroke="#f59e0b" stroke-width="1.4" stroke-dasharray="4,2"/>
            <text x="510" y="27" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="10" font-weight="800">6× STS3215</text>
            <text x="510" y="43" text-anchor="middle" fill="#fbbf24" font-family="Inter,sans-serif" font-size="9" font-weight="700">1 Mbps Bus</text>
            <rect x="140" y="78" width="128" height="50" rx="8" fill="rgba(16,185,129,0.16)" stroke="#34d399" stroke-width="1.6"/>
            <text x="204" y="99" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="10.5" font-weight="800">LOGIC 3.3V</text>
            <text x="204" y="116" text-anchor="middle" fill="#34d399" font-family="Inter,sans-serif" font-size="9.5" font-weight="700">Isolated Supply</text>
            <path d="M268 103 L296 103" stroke="#34d399" stroke-width="2" fill="none" marker-end="url(#aG)"/>
            <rect x="302" y="78" width="134" height="50" rx="8" fill="rgba(6,182,212,0.16)" stroke="#38bdf8" stroke-width="1.6"/>
            <text x="369" y="98" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="10.5" font-weight="800">STAR GND</text>
            <text x="369" y="115" text-anchor="middle" fill="#38bdf8" font-family="Inter,sans-serif" font-size="9" font-weight="700">Net-Tie Isolation</text>
            <path d="M436 103 L460 103" stroke="#34d399" stroke-width="2" fill="none" marker-end="url(#aG)"/>
            <rect x="466" y="78" width="88" height="50" rx="8" fill="rgba(16,185,129,0.1)" stroke="#10b981" stroke-width="1.4" stroke-dasharray="4,2"/>
            <text x="510" y="99" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="10" font-weight="800">ESP32-S3</text>
            <text x="510" y="115" text-anchor="middle" fill="#34d399" font-family="Inter,sans-serif" font-size="9" font-weight="700">USB-C + I2C</text>
          </svg>
        </div>
        <div class="card card-amber" style="padding:9px 13px;"><div class="card-title amber" style="margin-bottom:2px;">{c["s6_c1_t"]}</div><p>{c["s6_c1_p"]}</p></div>
        <div class="card card-cyan" style="padding:9px 13px;"><div class="card-title" style="margin-bottom:2px;">{c["s6_c2_t"]}</div><p>{c["s6_c2_p"]}</p></div>
        <div class="card card-emerald" style="padding:9px 13px;"><div class="card-title emerald" style="margin-bottom:2px;">{c["s6_c3_t"]}</div><p>{c["s6_c3_p"]}</p></div>
      </div>
    </div>
  </div>
  {footer(6)}
</section>

<!-- SLIDE 7: REAL-TIME LEADER-FOLLOWER TELEOPERATION (KEPT!) -->
<section class="slide">
  {topbar(c["s7_top"], "SLIDE 07  |  REAL-TIME LEADER-FOLLOWER TELEOPERATION")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s7_kicker"]}</div>
      <div class="slide-title">{c["s7_title"]}</div>
      <div class="slide-sub">{c["s7_sub"]}</div>
    </div>
    <div class="grid-2-img">
      <div class="img-frame">
        <div class="img-body"><img src="images_authentic/05_leader_follower_3cams.png" alt="Real Dual Arm Active Grasp" /></div>
        <div class="img-cap-bar">{c["s7_img_cap"]}</div>
      </div>
      <div style="display:flex; flex-direction:column; gap:11px; justify-content:space-between;">
        <div class="kpi-row">{s7_kpis_html}</div>
        <div class="card card-cyan"><div class="card-title">{c["s7_c1_t"]}</div><p>{c["s7_c1_p"]}</p></div>
        <div class="card card-emerald"><div class="card-title emerald">{c["s7_c2_t"]}</div><p>{c["s7_c2_p"]}</p></div>
      </div>
    </div>
  </div>
  {footer(7)}
</section>

<!-- SLIDE 8: 3-CAMERA COMPUTER VISION (KEPT!) -->
<section class="slide">
  {topbar(c["s8_top"], "SLIDE 08  |  3-CAMERA COMPUTER VISION (TOP + WRIST + FRONT)")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s8_kicker"]}</div>
      <div class="slide-title">{c["s8_title"]}</div>
      <div class="slide-sub">{c["s8_sub"]}</div>
    </div>
    <div class="grid-3">{s8_cams_html}</div>
    <div class="svg-box" style="height:96px; flex-shrink:0;">
      <svg viewBox="0 0 1160 80" width="1160" height="78" xmlns="http://www.w3.org/2000/svg" style="direction:ltr;">
        <defs><marker id="arr8" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L10 5L0 9z" fill="#38bdf8"/></marker></defs>
        <rect x="16" y="8" width="235" height="64" rx="10" fill="rgba(6,182,212,0.16)" stroke="#06b6d4" stroke-width="1.8"/>
        <text x="133" y="34" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="13" font-weight="800">{c["s8_pipe"][0]}</text>
        <text x="133" y="55" text-anchor="middle" fill="#38bdf8" font-family="Cairo,Inter,sans-serif" font-size="11.5" font-weight="700">{c["s8_pipe_sub"][0]}</text>
        <path d="M251 40 L306 40" stroke="#38bdf8" stroke-width="2.5" marker-end="url(#arr8)"/>

        <rect x="314" y="8" width="235" height="64" rx="10" fill="rgba(59,130,246,0.16)" stroke="#38bdf8" stroke-width="1.8"/>
        <text x="431" y="34" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif" font-size="13" font-weight="800">{c["s8_pipe"][1]}</text>
        <text x="431" y="55" text-anchor="middle" fill="#cbd5e1" font-family="Cairo,Inter,sans-serif" font-size="11.5" font-weight="700">{c["s8_pipe_sub"][1]}</text>
        <path d="M549 40 L604 40" stroke="#38bdf8" stroke-width="2.5" marker-end="url(#arr8)"/>

        <rect x="612" y="8" width="235" height="64" rx="10" fill="rgba(16,185,129,0.16)" stroke="#10b981" stroke-width="1.8"/>
        <text x="729" y="34" text-anchor="middle" fill="#34d399" font-family="Inter,sans-serif" font-size="13" font-weight="800">{c["s8_pipe"][2]}</text>
        <text x="729" y="55" text-anchor="middle" fill="#d1fae5" font-family="Cairo,Inter,sans-serif" font-size="11.5" font-weight="700">{c["s8_pipe_sub"][2]}</text>
        <path d="M847 40 L902 40" stroke="#38bdf8" stroke-width="2.5" marker-end="url(#arr8)"/>

        <rect x="910" y="8" width="234" height="64" rx="10" fill="rgba(245,158,11,0.16)" stroke="#fbbf24" stroke-width="1.8"/>
        <text x="1027" y="34" text-anchor="middle" fill="#fbbf24" font-family="Inter,sans-serif" font-size="13" font-weight="800">{c["s8_pipe"][3]}</text>
        <text x="1027" y="55" text-anchor="middle" fill="#fef3c7" font-family="Cairo,Inter,sans-serif" font-size="11.5" font-weight="700">{c["s8_pipe_sub"][3]}</text>
      </svg>
    </div>
  </div>
  {footer(8)}
</section>

<!-- SLIDE 9: ROBO_I_STUDIO_V7.2 WITH TRANSLATED NUMBERED CALLOUT OVERLAYS (KEPT + UPGRADE 5.1!) -->
<section class="slide">
  {topbar(c["s9_top"], "SLIDE 09  |  ROBO_I_STUDIO_V7.2 CONTROL CENTER")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s9_kicker"]}</div>
      <div class="slide-title">{c["s9_title"]}</div>
      <div class="slide-sub">{c["s9_sub"]}</div>
    </div>
    <div class="grid-2-img">
      <div class="img-frame">
        <div class="img-body">
          <div class="studio-wrap" dir="ltr">
            <img src="images_authentic/06_studio_v72_lerobot_tab.png" alt="Real Robo_I_Studio_V7.2 Suite" />
            <div class="studio-callout co-1" dir="{c['dir']}">{co[0]}</div>
            <div class="studio-callout co-2" dir="{c['dir']}">{co[1]}</div>
            <div class="studio-callout co-3" dir="{c['dir']}">{co[2]}</div>
            <div class="studio-callout co-4" dir="{c['dir']}">{co[3]}</div>
          </div>
        </div>
        <div class="img-cap-bar">{c["s9_img_cap"]}</div>
      </div>
      <div style="display:flex; flex-direction:column; gap:8px; justify-content:space-between;">
        {s9_cards_html}
      </div>
    </div>
  </div>
  {footer(9)}
</section>

<!-- SLIDE 10: EFFORTLESS AI TRAINING IN 15 MINUTES -->
<section class="slide">
  {topbar(c["s10_top"], "SLIDE 10  |  15-MINUTE HAND TEACHING (ACT WORKFLOW)")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s10_kicker"]}</div>
      <div class="slide-title">{c["s10_title"]}</div>
      <div class="slide-sub">{c["s10_sub"]}</div>
    </div>
    <div class="grid-3" style="flex:1;">{s10_steps_html}</div>
    <div class="banner-highlight"><span style="font-size:17px;">⚡</span><span>{c["s10_banner"]}</span></div>
  </div>
  {footer(10)}
</section>

<!-- SLIDE 11: INDUSTRIAL DEPLOYMENT BLUEPRINT & 4 VERTICALS (UPGRADE 4!) -->
<section class="slide">
  {topbar(c["s11_top"], "SLIDE 11  |  INDUSTRIAL DEPLOYMENT BLUEPRINT & ROI")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s11_kicker"]}</div>
      <div class="slide-title">{c["s11_title"]}</div>
      <div class="slide-sub">{c["s11_sub"]}</div>
    </div>
    <div class="grid-4" style="flex-shrink:0;">{s11_kpis_html}</div>
    <div class="grid-2" style="flex:1;">{s11_verts_html}</div>
    <div class="banner-highlight"><span style="font-size:17px;">🏭</span><span>{c["s11_banner"]}</span></div>
  </div>
  {footer(11)}
</section>

<!-- SLIDE 12: HARDWARE-AGNOSTIC DRIVE SCALABILITY (UPGRADE 3 — NEW DEDICATED SLIDE!) -->
<section class="slide">
  {topbar(c["s12_top"], "SLIDE 12  |  3-TIER INDUSTRIAL ACTUATOR SCALABILITY")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s12_kicker"]}</div>
      <div class="slide-title">{c["s12_title"]}</div>
      <div class="slide-sub">{c["s12_sub"]}</div>
    </div>
    <div class="grid-3" style="flex:1;">{s12_tiers_html}</div>
    <table class="comp-table" style="flex-shrink:0;">
      <thead>
        <tr>
          <th>{c["s12_th"][0]}</th>
          <th>{c["s12_th"][1]}</th>
          <th>{c["s12_th"][2]}</th>
          <th>{c["s12_th"][3]}</th>
        </tr>
      </thead>
      <tbody>{s12_rows_html}</tbody>
    </table>
  </div>
  {footer(12)}
</section>

<!-- SLIDE 13: FUTURE TECHNICAL & INDUSTRIAL ROADMAP -->
<section class="slide">
  {topbar(c["s13_top"], "SLIDE 13  |  ROADMAP: VOICE AI, VLA & INDUSTRIAL RETROFIT")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s13_kicker"]}</div>
      <div class="slide-title">{c["s13_title"]}</div>
      <div class="slide-sub">{c["s13_sub"]}</div>
    </div>
    <div class="grid-3" style="flex:1;">{s13_html}</div>
    <div class="banner-highlight"><span style="font-size:17px;">🚀</span><span>{c["s13_banner"]}</span></div>
  </div>
  {footer(13)}
</section>

<!-- SLIDE 14: LIVE DEMO READINESS & Q&A -->
<section class="slide">
  {topbar(c["s14_top"], "SLIDE 14  |  LIVE DEMO READINESS & Q&A")}
  <div class="content" style="justify-content:space-between;">
    <div class="slide-head">
      <div class="slide-kicker">{c["s14_kicker"]}</div>
      <div class="slide-title">{c["s14_title"]}</div>
      <div class="slide-sub">{c["s14_sub"]}</div>
    </div>
    <div class="grid-3">{s14_html}</div>
    <div class="card" style="background:linear-gradient(135deg, rgba(6,182,212,0.20), rgba(59,130,246,0.16)); border:1.5px solid rgba(56,189,248,0.65); text-align:center; padding:20px 24px;">
      <div style="font-size:22.5px; font-weight:900; color:#ffffff; margin-bottom:6px;">{c["s14_cta_t"]}</div>
      <div style="font-size:13.8px; color:#e0f2fe; font-weight:600;">{c["s14_cta_s"]}</div>
    </div>
  </div>
  {footer(14)}
</section>

</body>
</html>
"""
    return html


def main():
    preview_root = os.path.join(DOS_DIR, "_qa_v3")
    os.makedirs(preview_root, exist_ok=True)

    for lang_key in ["EN", "RU", "AR"]:
        html_path = os.path.join(DOS_DIR, f"Robo_I_Presentation_{lang_key}_V3.html")
        pdf_path = os.path.join(DOS_DIR, f"Robo_I_Presentation_{lang_key}_V3.pdf")
        html_str = build_html(lang_key)

        assert "<10" not in html_str, f"Unescaped <10 found in {lang_key}!"

        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_str)

        uri = "file:///" + html_path.replace("\\", "/")
        cmd = [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            "--virtual-time-budget=6000",
            f"--print-to-pdf={pdf_path}",
            uri,
        ]
        subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        doc = pymupdf.open(pdf_path)
        print(f"[{lang_key}_V3] PDF={os.path.getsize(pdf_path)} bytes, pages={len(doc)}, rect={doc[0].rect.width:.0f}x{doc[0].rect.height:.0f}")

        lang_prev = os.path.join(preview_root, lang_key)
        os.makedirs(lang_prev, exist_ok=True)
        for i in range(len(doc)):
            doc[i].get_pixmap(dpi=105).save(os.path.join(lang_prev, f"slide_{i+1:02d}.png"))


if __name__ == "__main__":
    main()
