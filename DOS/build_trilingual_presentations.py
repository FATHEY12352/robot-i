# -*- coding: utf-8 -*-
"""
Authentic, Zero-Hallucination Trilingual (EN / RU / AR) 13-Slide 16:9 Presentation Builder
for Robo I & Robo_I_Studio_V7.2.

Fixes verified:
- Slide 1 & 3: Exact programmatic 3D CAD render from V2/so101.urdf + 13 real .STL meshes (object-fit: contain, zero cropping).
- Slide 4: Exact programmatic CAD Exploded View from real .STL meshes along assembly vectors (zero AI hallucinations).
- Slide 5: Engineering-grade Vector SVG cross-section of 3D-printed Leader joint + steel ball bearing + shaft + N|S magnet + 1.5 mm air gap + flat centered AS5600 PCB.
- Slide 6: Real KiCad 10 3D render of V4.kicad_pcb (ESP32-S3-WROOM-1 + TPS54560 5V/8A Buck + Star Grounding) on seamless dark background.
- Slide 7 & 8: Distinct real workbench photos + razor-sharp Wrist Cam frame holding the blue cube + Top Cam showing blue cube + Front Cam placing cube.
- Slide 9: Full unclipped screenshot of Robo_I_Studio_V7.2 LeRobot AI & Teleop Control Center.
- Slide 11: Custom non-recycled Vector SVG diagrams for University Lab & Benchtop Light Industry cells; non-clipped static caption bars.
- Arabic fixes: "سيرفوهات تسلسلية مستطيلة (STS3215)", "وقرون سيرفو ألمنيوم (Aluminum Servo Horns)", zero nested .ltr inside .axis-tag, all <10 escaped as &lt;10.
"""

import os
import shutil
import subprocess
import pymupdf

DOS_DIR = r"D:\projekt\ARM\DOS"
AUTH_DIR = os.path.join(DOS_DIR, "images_authentic")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# Ensure Top Cam frame with visible blue cube is ready
src_top_cube = r"D:\projekt\ARM\Robo_I_Studio_V7.2\exports\dataset_preview\so101_pick_place_v3_clean_top_preview.png"
if os.path.exists(src_top_cube):
    shutil.copy2(src_top_cube, os.path.join(AUTH_DIR, "real_cam_top_cube.png"))


def ltr(s):
    return f'<span class="ltr" dir="ltr">{s}</span>'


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

      <!-- Centerline Axis -->
      <line x1="280" y1="18" x2="280" y2="402" stroke="rgba(148,163,184,0.35)" stroke-width="1.2" stroke-dasharray="7,5"/>
      <text x="288" y="30" fill="#94a3b8" font-family="Inter,sans-serif" font-size="10" font-weight="700">{labels['axis']}</text>

      <!-- Upper 3D-Printed PETG Cap Holding AS5600 PCB -->
      <path d="M 105 56 L 455 56 L 455 142 L 392 142 L 392 112 L 168 112 L 168 142 L 105 142 Z"
            fill="url(#petgGrad)" stroke="#475569" stroke-width="2"/>
      <!-- M3 Brass Heat-Set / Standoffs holding PCB flat -->
      <rect x="176" y="112" width="12" height="22" fill="#d97706" stroke="#fbbf24" stroke-width="1"/>
      <rect x="372" y="112" width="12" height="22" fill="#d97706" stroke="#fbbf24" stroke-width="1"/>

      <!-- Lower 3D-Printed PETG Joint Housing -->
      <path d="M 105 162 L 168 162 L 168 232 L 218 232 L 218 378 L 105 378 Z"
            fill="url(#petgGrad)" stroke="#475569" stroke-width="2"/>
      <path d="M 455 162 L 392 162 L 392 232 L 342 232 L 342 378 L 455 378 Z"
            fill="url(#petgGrad)" stroke="#475569" stroke-width="2"/>

      <!-- 4-Pin I2C Cable exiting right -->
      <path d="M 382 136 C 430 136, 465 95, 535 95" fill="none" stroke="#38bdf8" stroke-width="2.2"/>
      <path d="M 382 139 C 432 139, 465 101, 535 101" fill="none" stroke="#34d399" stroke-width="2.2"/>
      <path d="M 382 142 C 434 142, 465 107, 535 107" fill="none" stroke="#fbbf24" stroke-width="2.2"/>
      <path d="M 382 145 C 436 145, 465 113, 535 113" fill="none" stroke="#f43f5e" stroke-width="2.2"/>
      <rect x="424" y="64" width="124" height="24" rx="5" fill="rgba(15,23,42,0.92)" stroke="#38bdf8" stroke-width="1.2"/>
      <text x="486" y="80" text-anchor="middle" fill="#e0f2fe" font-family="Inter,sans-serif" font-size="10" font-weight="800">I2C → ESP32-C3</text>

      <!-- Flat, Axially-Centered Circular AS5600 PCB -->
      <rect x="172" y="134" width="216" height="12" rx="3" fill="#0f766e" stroke="#2dd4bf" stroke-width="1.6"/>
      <!-- Copper pads -->
      <rect x="246" y="146" width="68" height="3" fill="#fbbf24"/>
      <!-- AS5600 SOIC-8 Hall Sensor Chip (Dead-Center on Bottom/Top of PCB) -->
      <rect x="252" y="148" width="56" height="14" rx="2" fill="#090d16" stroke="#94a3b8" stroke-width="1.4"/>
      <text x="280" y="158" text-anchor="middle" fill="#38bdf8" font-family="Inter,sans-serif" font-size="9.5" font-weight="800">AS5600</text>

      <!-- Symmetric Glowing Non-Contact Magnetic Flux Arcs across the 1.5 mm Air Gap -->
      <path d="M 255 188 C 242 168, 254 156, 272 158" fill="none" stroke="#38bdf8" stroke-width="1.8" stroke-dasharray="3,2" opacity="0.95"/>
      <path d="M 242 192 C 218 164, 240 148, 266 154" fill="none" stroke="#06b6d4" stroke-width="1.4" opacity="0.75"/>
      <path d="M 305 188 C 318 168, 306 156, 288 158" fill="none" stroke="#38bdf8" stroke-width="1.8" stroke-dasharray="3,2" opacity="0.95"/>
      <path d="M 318 192 C 342 164, 320 148, 294 154" fill="none" stroke="#06b6d4" stroke-width="1.4" opacity="0.75"/>

      <!-- Exact 1.5 mm Air Gap Callout -->
      <line x1="150" y1="162" x2="250" y2="162" stroke="#fbbf24" stroke-width="1.2" stroke-dasharray="3,3"/>
      <line x1="150" y1="188" x2="236" y2="188" stroke="#fbbf24" stroke-width="1.2" stroke-dasharray="3,3"/>
      <line x1="158" y1="165" x2="158" y2="185" stroke="#fbbf24" stroke-width="1.8" marker-start="url(#dimArr)" marker-end="url(#dimArr)"/>
      <rect x="24" y="161" width="122" height="28" rx="6" fill="rgba(245,158,11,0.18)" stroke="#fbbf24" stroke-width="1.4"/>
      <text x="85" y="179" text-anchor="middle" fill="#fde68a" font-family="Inter,sans-serif" font-size="11" font-weight="800">1.5 mm Air Gap</text>

      <!-- Diametrically Magnetized Neodymium Magnet (ONLY N | S Poles!) -->
      <!-- N Pole (Left Half) -->
      <rect x="236" y="188" width="44" height="26" rx="2" fill="#e11d48" stroke="#fda4af" stroke-width="1.5"/>
      <text x="258" y="206" text-anchor="middle" fill="#ffffff" font-family="Inter,sans-serif" font-size="14" font-weight="900">N</text>
      <!-- S Pole (Right Half) -->
      <rect x="280" y="188" width="44" height="26" rx="2" fill="#0284c7" stroke="#7dd3fc" stroke-width="1.5"/>
      <text x="302" y="206" text-anchor="middle" fill="#ffffff" font-family="Inter,sans-serif" font-size="14" font-weight="900">S</text>

      <!-- Rotating Joint Shaft -->
      <path d="M 228 214 L 332 214 L 332 226 L 314 226 L 314 382 L 246 382 L 246 226 L 228 226 Z"
            fill="url(#shaftGrad)" stroke="#94a3b8" stroke-width="1.6"/>
      <!-- Rotation arrow on shaft -->
      <path d="M 256 336 Q 280 350 304 336" fill="none" stroke="#0f172a" stroke-width="2.5" marker-end="url(#dimArr)"/>
      <text x="280" y="364" text-anchor="middle" fill="#0f172a" font-family="Inter,sans-serif" font-size="10.5" font-weight="900">360°</text>

      <!-- Steel Ball Bearings (Left & Right Cross-Section) -->
      <!-- Left Bearing -->
      <rect x="218" y="244" width="28" height="58" rx="3" fill="#334155" stroke="#cbd5e1" stroke-width="1.5"/>
      <circle cx="232" cy="259" r="8" fill="#e2e8f0" stroke="#475569" stroke-width="1.2"/>
      <circle cx="232" cy="287" r="8" fill="#e2e8f0" stroke="#475569" stroke-width="1.2"/>
      <!-- Right Bearing -->
      <rect x="314" y="244" width="28" height="58" rx="3" fill="#334155" stroke="#cbd5e1" stroke-width="1.5"/>
      <circle cx="328" cy="259" r="8" fill="#e2e8f0" stroke="#475569" stroke-width="1.2"/>
      <circle cx="328" cy="287" r="8" fill="#e2e8f0" stroke="#475569" stroke-width="1.2"/>

      <!-- Clean Callout Labels -->
      <line x1="205" y1="138" x2="128" y2="108" stroke="#2dd4bf" stroke-width="1.4"/>
      <rect x="16" y="88" width="132" height="24" rx="5" fill="rgba(15,118,110,0.35)" stroke="#2dd4bf" stroke-width="1.2"/>
      <text x="82" y="104" text-anchor="middle" fill="#ccfbf1" font-family="Inter,Cairo,sans-serif" font-size="10" font-weight="800">{labels['pcb']}</text>

      <line x1="324" y1="201" x2="404" y2="201" stroke="#38bdf8" stroke-width="1.4"/>
      <rect x="404" y="187" width="142" height="28" rx="5" fill="rgba(15,23,42,0.92)" stroke="#38bdf8" stroke-width="1.2"/>
      <text x="475" y="205" text-anchor="middle" fill="#e0f2fe" font-family="Inter,Cairo,sans-serif" font-size="10" font-weight="800">{labels['mag']}</text>

      <line x1="342" y1="273" x2="404" y2="273" stroke="#cbd5e1" stroke-width="1.4"/>
      <rect x="404" y="260" width="142" height="26" rx="5" fill="rgba(15,23,42,0.92)" stroke="#94a3b8" stroke-width="1.2"/>
      <text x="475" y="277" text-anchor="middle" fill="#f1f5f9" font-family="Inter,Cairo,sans-serif" font-size="10" font-weight="800">{labels['brg']}</text>

      <rect x="16" y="305" width="148" height="26" rx="5" fill="rgba(15,23,42,0.92)" stroke="#64748b" stroke-width="1.2"/>
      <text x="90" y="322" text-anchor="middle" fill="#cbd5e1" font-family="Inter,Cairo,sans-serif" font-size="10" font-weight="800">{labels['hsg']}</text>
      <line x1="135" y1="305" x2="150" y2="280" stroke="#64748b" stroke-width="1.4"/>
    </svg>
    """


def make_slide11_diagrams(labels):
    """Two distinct, non-recycled HTML/CSS architecture cell diagrams for Slide 11: Education Lab Cell & Benchtop Industry Cell."""
    edu_html = f"""
    <div style="width:100%; height:100%; background:#070e1e; border:1.5px solid rgba(6,182,212,0.48); border-radius:11px; padding:10px 14px; display:flex; flex-direction:column; justify-content:space-between;">
      <div style="text-align:center; color:#38bdf8; font-size:12.5px; font-weight:800;">{labels['edu_diag_t']}</div>
      <div dir="ltr" style="display:grid; grid-template-columns:repeat(4, 1fr); gap:8px;">
        <div style="background:rgba(6,182,212,0.14); border:1.4px solid #06b6d4; border-radius:8px; padding:8px 6px; text-align:center; font-family:Inter,sans-serif;">
          <div style="color:#fff; font-size:11.5px; font-weight:800;">1. 3D CAD</div>
          <div style="color:#38bdf8; font-size:10px; font-weight:700; margin-top:3px;">PETG / CF-PETG</div>
          <div style="color:#94a3b8; font-size:9.5px; margin-top:2px;">6-DOF Brackets</div>
        </div>
        <div style="background:rgba(245,158,11,0.14); border:1.4px solid #fbbf24; border-radius:8px; padding:8px 6px; text-align:center; font-family:Inter,sans-serif;">
          <div style="color:#fff; font-size:11.5px; font-weight:800;">2. KiCad PCB</div>
          <div style="color:#fbbf24; font-size:10px; font-weight:700; margin-top:3px;">5V/8A + LC/Pi</div>
          <div style="color:#94a3b8; font-size:9.5px; margin-top:2px;">Star Grounding</div>
        </div>
        <div style="background:rgba(168,85,247,0.14); border:1.4px solid #a855f7; border-radius:8px; padding:8px 6px; text-align:center; font-family:Inter,sans-serif;">
          <div style="color:#fff; font-size:11.5px; font-weight:800;">3. Firmware</div>
          <div style="color:#c084fc; font-size:10px; font-weight:700; margin-top:3px;">ESP32 + AS5600</div>
          <div style="color:#94a3b8; font-size:9.5px; margin-top:2px;">1€ Filter • 1 Mbps</div>
        </div>
        <div style="background:rgba(16,185,129,0.16); border:1.4px solid #10b981; border-radius:8px; padding:8px 6px; text-align:center; font-family:Inter,sans-serif;">
          <div style="color:#fff; font-size:11.5px; font-weight:800;">4. Local AI</div>
          <div style="color:#34d399; font-size:10px; font-weight:700; margin-top:3px;">ACT Policy</div>
          <div style="color:#94a3b8; font-size:9.5px; margin-top:2px;">3-Cam Offline</div>
        </div>
      </div>
      <div style="background:rgba(56,189,248,0.12); border:1px solid rgba(56,189,248,0.35); border-radius:7px; padding:5px 10px; text-align:center; color:#e0f2fe; font-size:11px; font-weight:700;">
        {labels['edu_diag_b']}
      </div>
    </div>
    """

    ind_html = f"""
    <div style="width:100%; height:100%; background:#070e1e; border:1.5px solid rgba(16,185,129,0.48); border-radius:11px; padding:10px 14px; display:flex; flex-direction:column; justify-content:space-between;">
      <div style="text-align:center; color:#34d399; font-size:12.5px; font-weight:800;">{labels['ind_diag_t']}</div>
      <div dir="ltr" style="display:grid; grid-template-columns:repeat(3, 1fr); gap:8px;">
        <div style="background:rgba(16,185,129,0.14); border:1.4px solid #10b981; border-radius:8px; padding:8px 6px; text-align:center; font-family:Inter,sans-serif;">
          <div style="color:#fff; font-size:11.5px; font-weight:800;">PCB Sorting &amp; QC</div>
          <div style="color:#34d399; font-size:10px; font-weight:700; margin-top:3px;">Top + Wrist Vision</div>
          <div style="color:#94a3b8; font-size:9.5px; margin-top:2px;">Pass / Reject Bins</div>
        </div>
        <div style="background:rgba(6,182,212,0.14); border:1.4px solid #06b6d4; border-radius:8px; padding:8px 6px; text-align:center; font-family:Inter,sans-serif;">
          <div style="color:#fff; font-size:11.5px; font-weight:800;">Lab Vials &amp; Tubes</div>
          <div style="color:#38bdf8; font-size:10px; font-weight:700; margin-top:3px;">Torque-Limited Grip</div>
          <div style="color:#94a3b8; font-size:9.5px; margin-top:2px;">Zero Human Fatigue</div>
        </div>
        <div style="background:rgba(245,158,11,0.14); border:1.4px solid #fbbf24; border-radius:8px; padding:8px 6px; text-align:center; font-family:Inter,sans-serif;">
          <div style="color:#fff; font-size:11.5px; font-weight:800;">5-Min Retasking</div>
          <div style="color:#fbbf24; font-size:10px; font-weight:700; margin-top:3px;">Teach by Hand</div>
          <div style="color:#94a3b8; font-size:9.5px; margin-top:2px;">No PLC Reprogramming</div>
        </div>
      </div>
      <div style="background:rgba(16,185,129,0.12); border:1px solid rgba(16,185,129,0.35); border-radius:7px; padding:5px 10px; text-align:center; color:#d1fae5; font-size:11px; font-weight:700;">
        {labels['ind_diag_b']}
      </div>
    </div>
    """
    return edu_html, ind_html


CONTENT = {
    "EN": {
        "lang": "en",
        "dir": "ltr",
        "title": "Robo I — Technical Presentation | Robo_I_Studio_V7.2",
        "brand_top": "Robo I Sovereign Desktop Robotics Platform",
        "tag_top": "ROBO I PLATFORM  |  ROBO_I_STUDIO_V7.2  |  100% IN-HOUSE",
        "slide_word": "Slide",
        "of_word": "of",
        "footer_right": "Robo I Platform  |  Robo_I_Studio_V7.2  |  100% In-House Engineered",
        # Slide 1
        "s1_pill": "Official Technical Showcase — University & Engineering Evaluation",
        "s1_h1": 'The <span class="accent">Robo I</span> Robotics Platform',
        "s1_h2": "Desktop 6-DOF 3D-Printed Manipulator + Robo_I_Studio_V7.2 for Local Offline AI",
        "s1_card_t": "Why Robo I Is a True End-to-End Engineering Platform",
        "s1_bullets": [
            "<strong>100% In-House Engineered:</strong> 3D-printed mechanics, ESP32-S3 power/bus PCB, AS5600 encoder firmware, 3-camera vision, and offline AI Studio built by our team.",
            "<strong>Transparent Open Architecture:</strong> Eliminates the closed 'black box'—students inspect every STS3215 servo, magnetic encoder, bearing, and power rail.",
            "<strong>Zero-Code Offline AI:</strong> Train autonomous manipulation by hand demonstration (ACT policy) locally on a standard PC—no cloud, no foreign APIs.",
        ],
        "s1_img_cap": "Exact 3D CAD Render from Our Actual SO-101 / Robo I STL & URDF Files",
        "s1_badges": [
            ("100% In-House", "Mechanics, PCB & Studio"),
            ("12-Bit Encoders", "AS5600 • 4096 Steps/Rev"),
            ("Local Offline AI", "Zero Cloud Dependency"),
            ("Open & Repairable", "3D-Printed Modular Stack"),
        ],
        # Slide 2
        "s2_top": "Engineering Vision & Market Comparison",
        "s2_kicker": "BREAKING THE CLOSED BLACK-BOX BARRIER",
        "s2_title": "Problem vs. Solution: Why We Built Robo I From Scratch",
        "s2_sub": "Direct engineering comparison between closed commercial arms (350,000+ RUB) and our open in-house platform",
        "s2_th": ["Evaluation Criterion", "Closed Commercial Arms (350k+ RUB)", "Robo I + Robo_I_Studio_V7.2 (100% In-House)"],
        "s2_rows": [
            ("Engineering Transparency", "Closed 'black box': sealed housing and proprietary boards; students cannot inspect encoders, power rails, or servo protocols.", "Fully open, inspectable stack: 3D-printed modular brackets, custom ESP32-S3 PCB, and transparent firmware across every layer."),
            ("Cost & Lab Maintenance", "Prohibitive cost (350,000+ RUB per unit); any broken part halts the lab and requires expensive vendor-locked replacements.", "Fraction of the cost: instantly repairable in-lab using 3D-printed PETG parts, standard M3 bolts, and modular STS3215 servos."),
            ("AI & Data Sovereignty", "No imitation learning support, or dependent on foreign cloud subscriptions and complex Linux CLI setups.", "100% local offline AI: synchronized 3-camera recording, one-click ACT training, and autonomous rollout inside Robo_I_Studio_V7.2."),
            ("Kinematics & Control", "Often limited to 4-DOF with no zero-resistance Leader-Follower teleoperation or contactless joint sensing.", "Full 6-DOF desktop kinematics with contactless AS5600 Leader arm (&lt;10 ms latency) and 1-click relative zero calibration."),
        ],
        "s2_banner": "Result: Robo I transforms students from passive button-pushers into full-stack mechatronics and AI engineers.",
        # Slide 3
        "s3_top": "Mechanical Anatomy (6-DOF)",
        "s3_kicker": "EXACT CAD GEOMETRY FROM OUR REAL STL / URDF ASSEMBLY",
        "s3_title": "Mechanical Anatomy of the 3D-Printed 6-DOF Robo I Arm",
        "s3_sub": "Six articulated axes, PETG / CF-PETG structure, rectangular STS3215 serial-bus servos, and metal ball bearings",
        "s3_axes": [
            ("1. Base", "J1 • 360°", "Full horizontal rotation scanning the entire desktop workspace on a wide bearing race."),
            ("2. Shoulder", "J2 • High Torque", "Primary lifting joint driven by a high-torque rectangular STS3215 bus servo."),
            ("3. Elbow", "J3 • 0..4095", "Wide articulation range with programmable EEPROM Min/Max safety limits."),
            ("4. Wrist Pitch", "J4 • Pitch", "Vertical gripper tilt alignment for angled surfaces and top-down grasping."),
            ("5. Wrist Roll", "J5 • Roll", "Axial wrist rotation matching target orientation prior to closure."),
            ("6. Gripper", "J6 • 2-Finger", "3D-printed fixed + moving jaw gripper with live current/torque protection."),
        ],
        "s3_mat_t": "Structural Rigidity & Zero-Backlash Repeatability",
        "s3_mat_p": "Precision 3D-printed in matte-black PETG / Carbon-Fiber PETG with steel ball bearings and aluminum servo horns—eliminating mechanical play while keeping every link lightweight and replaceable in minutes.",
        "s3_img_cap": "Programmatic 3D Render of Our Exact 6-DOF URDF + STL Assembly",
        # Slide 4
        "s4_top": "Exploded Internal Architecture",
        "s4_kicker": "TRUE PROGRAMMATIC CAD EXPLODED VIEW (13 REAL STL PARTS)",
        "s4_title": "Exploded Architecture of Our 3D-Printed 6-DOF Arm",
        "s4_sub": "Real STL sub-assemblies separated along their assembly axes revealing all 6 rectangular STS3215 servos and brackets",
        "s4_img_cap": "Programmatic CAD Exploded View Generated Directly from Our 13 STL Files",
        "s4_cards": [
            ("1. Six Rectangular STS3215 Bays", "Each joint houses a compact rectangular serial-bus servo in an open-ventilated 3D-printed pocket for passive cooling."),
            ("2. Segregated 3-Pin Bus Routing", "Daisy-chained 3-pin bus cables route cleanly along the links, separating high-current 5V motor power from encoder I2C signals."),
            ("3. Metal Ball Bearings & Servo Horns", "Radial and axial joint loads ride on steel ball bearings and aluminum servo horns rather than raw plastic shafts."),
            ("4. Quick-Swap Modularity", "Any bracket, jaw, or servo can be unbolted with a single M3 hex key and swapped in under 5 minutes."),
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
        # Slide 6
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
        # Slide 7
        "s7_top": "Real-Time Leader-Follower Teleoperation",
        "s7_kicker": "REAL WORKBENCH DUAL-ARM TELEOPERATION SHOT",
        "s7_title": "Real-Time Leader-Follower Teleoperation (&lt;10 ms Latency)",
        "s7_sub": "Zero-resistance ESP32 + AS5600 Leader arm mirrors human motion to the STS3215 Follower arm over a 1 Mbps bus",
        "s7_img_cap": "Real Workbench Photo: Follower Approaching Blue Cube with Leader Arm on Right",
        "s7_kpis": [("&lt;10 ms", "End-to-End Latency"), ("1 Mbps", "Serial Bus Speed"), ("1-Click", "Relative Zero Calib.")],
        "s7_c1_t": "Featherlight Kinematic Twin (Leader Arm)",
        "s7_c1_p": "By replacing heavy gearmotors with contactless AS5600 encoders polled at ~100 Hz on COM41, the operator guides the Leader arm effortlessly with zero back-driving resistance.",
        "s7_c2_t": "One-Click Relative Zero Calibration",
        "s7_c2_p": "Place both arms in any matching pose and click Calibrate Zero: the studio stores Offset = Follower − Leader for all 6 joints with Torque OFF on connect for total safety.",
        # Slide 8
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
        # Slide 9
        "s9_top": "Robo_I_Studio_V7.2 Control Center",
        "s9_kicker": "FULL REAL SCREENSHOT OF OUR UNIFIED DESKTOP SUITE",
        "s9_title": "Robo_I_Studio_V7.2 — Teleop, Calibration & Local AI Suite",
        "s9_sub": "Integrates COM41 ESP32 Leader, COM42 SO-101 Follower, 3-camera MJPG check, ACT local training, and autonomous rollout",
        "s9_img_cap": "Actual Unclipped Screenshot of Robo_I_Studio_V7.2 (AI Training, 3-Cam & Teleop Suite)",
        "s9_cards": [
            ("Unified Hardware & AI Workflow", "Configures Follower (COM42) and ESP32 AS5600 Leader (COM41), 1-click zero sync, live calibration check, and 3-camera MJPG testing."),
            ("Instant E-STOP & Telemetry Guard", "Persistent top bar with instant emergency torque cutoff, live thermal/current/load monitoring, and Torque OFF on connect."),
            ("Built-In Servo ID & EEPROM Tool", "Scans the 1 Mbps bus, assigns servo IDs, and programs hardware Min/Max angle limits directly into motor EEPROM."),
            ("Safe Port & Camera Handoff", "Automatically releases serial ports and webcams before launching dataset recording, local CUDA ACT training, or autonomous rollout."),
        ],
        # Slide 10
        "s10_top": "Effortless AI for Non-Programmers",
        "s10_kicker": "ZERO CODE REQUIRED — TEACH BY HAND DEMONSTRATION",
        "s10_title": "Effortless AI Training in 3 Intuitive Steps (ACT Policy)",
        "s10_sub": "How any student or non-programmer trains autonomous pick-and-place in a single 45-minute lab session",
        "s10_steps": [
            ("Demonstrate by Hand", "Record Leader + 3 Cameras", "Guide the lightweight Leader arm by hand to pick the blue cube and place it on the plate. Robo_I_Studio_V7.2 records synchronized 12-bit joints and 3 camera streams.", "No inverse kinematics or path coding!"),
            ("One-Click Local Training", "100% Offline ACT Policy", "Click Launch Local Training. Our Action Chunking with Transformers (ACT) model trains locally on GPU/CPU (TF32 optimized) with zero cloud uploads.", "Presets: Fast (5k) / Balanced (15k) / High (25k)"),
            ("Autonomous Execution", "Closed-Loop Visual Rollout", "Click Run Autonomous Policy. The Follower arm observes the desk via its 3 cameras and executes smooth pick-and-place autonomously—even when cube positions change!", "Real-time visual adaptation & precision"),
        ],
        "s10_banner": "Pedagogical Breakthrough: Students train working robotic AI on Day 1, then progressively explore Python, ESP32 firmware, KiCad PCBs, and 3D CAD.",
        # Slide 11
        "s11_top": "Education & Benchtop Industry Applications",
        "s11_kicker": "ONE MODULAR PLATFORM — TWO HIGH-VALUE SECTORS",
        "s11_title": "Applications: University Engineering Labs & Benchtop Automation",
        "s11_sub": "Full-stack Industry 4.0 education for universities + rapid-redeployment benchtop automation for light industry",
        "s11_svg_labels": {
            "edu_diag_t": "UNIVERSITY FULL-STACK ROBOTICS WORKSTATION",
            "edu_diag_b": "10 Dual-Arm Student Stations for the Cost of 1 Closed Industrial Arm",
            "ind_diag_t": "BENCHTOP LIGHT INDUSTRY & LAB AUTOMATION CELL",
            "ind_diag_b": "Retask in Minutes by Hand Demonstration — Zero Vendor Lock-In",
        },
        "s11_edu_t": "University & Technical Colleges (STEM / Mechatronics / AI)",
        "s11_edu_b": [
            "Covers mechanics, custom power electronics, embedded C++ DSP, computer vision, and Transformer imitation learning in one kit.",
            "100% repairable on-campus with standard 3D printers—zero downtime waiting for imported spare parts.",
        ],
        "s11_ind_t": "Light Industry, Electronics QC & Laboratory Automation",
        "s11_ind_b": [
            "Automated sorting of electronic components, PCB visual quality inspection (Visual QC), and small-part kitting.",
            "Safe benchtop handling of laboratory vials and sample trays with rapid teach-by-showing changeover.",
        ],
        # Slide 12
        "s12_top": "Future Technical Roadmap",
        "s12_kicker": "NEXT-GENERATION CAPABILITIES & SCALING",
        "s12_title": "Future Roadmap: Offline Voice AI, VLA & Smart Retrofit Kits",
        "s12_sub": "Modular expansion taking Robo I from university labs to industrial legacy-arm upgrades",
        "s12_phases": [
            ("PHASE Q1–Q2", "Offline Voice Command Routing", "Local Speech-to-Action", [
                "Natural offline voice commands (e.g., 'Pick the blue cube and place it on the plate') processed 100% locally.",
                "Instant multi-task policy switching without internet connectivity.",
            ]),
            ("PHASE Q3–Q4", "Vision-Language-Action (VLA)", "Zero-Shot Generalization", [
                "Compact local VLA models enabling generalization to novel objects, cluttered desks, and changing lighting.",
                "Closed-loop recovery and dynamic obstacle avoidance from natural instructions.",
            ]),
            ("SCALE-UP", "Smart Industrial Retrofit Kits", "Upgrading Legacy Arms", [
                "Standalone upgrade kit (AS5600 encoder pack + V4 ESP32-S3 PCB + Robo_I_Studio) turning legacy arms into AI robots.",
                "Over 85% cost savings compared to full equipment replacement.",
            ]),
        ],
        "s12_banner": "Strategic Moat: The exact hardware and software stack students master today scales directly into industrial retrofit kits tomorrow.",
        # Slide 13
        "s13_top": "Live Demo Readiness & Q&A",
        "s13_kicker": "OPERATIONAL IN OUR LAB TODAY — READY FOR HANDS-ON TESTING",
        "s13_title": "Summary & Live Demonstration Readiness",
        "s13_sub": "We invite professors and evaluators to test Leader-Follower teleoperation and Robo_I_Studio_V7.2 live right now",
        "s13_cards": [
            ("1. 100% Sovereign In-House Stack", "3D-printed mechanics, V4 ESP32-S3 power PCB, AS5600 1€ firmware, 3-camera fusion, and Robo_I_Studio_V7.2 built by our team."),
            ("2. Verified & Operational Today", "Both arms, 1-click 12-bit calibration, 3-camera capture, E-STOP safety, and trained ACT checkpoints are ready on the bench."),
            ("3. Immediate Academic Value", "Ready for university lab courses, thesis research, and student competitions at a fraction of imported hardware cost."),
        ],
        "s13_cta_t": "Thank You — Welcome to the Live Robo I Demonstration",
        "s13_cta_s": "Try guiding the Leader Arm yourself, inspect Robo_I_Studio_V7.2 live, and ask any technical questions (Live Demo & Q&A)",
    },

    "RU": {
        "lang": "ru",
        "dir": "ltr",
        "title": "Robo I — Техническая презентация | Robo_I_Studio_V7.2",
        "brand_top": "Robo I — отечественная настольная робототехническая платформа",
        "tag_top": "ROBO I PLATFORM  |  ROBO_I_STUDIO_V7.2  |  100% СОБСТВЕННАЯ РАЗРАБОТКА",
        "slide_word": "Слайд",
        "of_word": "из",
        "footer_right": "Платформа Robo I  |  Robo_I_Studio_V7.2  |  100% собственная инженерия",
        # Slide 1
        "s1_pill": "Техническая презентация для преподавателей и экспертной комиссии",
        "s1_h1": 'Робототехническая платформа <span class="accent">Robo I</span>',
        "s1_h2": "Настольный 3D-печатный 6-DOF манипулятор + ПО Robo_I_Studio_V7.2 для локального ИИ",
        "s1_card_t": "Почему Robo I — это полноценная инженерная платформа полного цикла",
        "s1_bullets": [
            "<strong>100% собственная разработка:</strong> 3D-печатная механика, плата ESP32-S3, прошивка энкодеров AS5600, 3-камерное зрение и офлайн-студия ИИ созданы нашей командой.",
            "<strong>Полная инженерная прозрачность:</strong> Никакого закрытого «чёрного ящика» — студенты изучают каждый привод STS3215, магнитный энкодер, подшипник и цепь питания.",
            "<strong>Локальный ИИ без кода:</strong> Обучение автономным операциям показом руки (политика ACT) локально на обычном ПК без облаков и интернета.",
        ],
        "s1_img_cap": "Точный 3D-рендер по нашим реальным конструкторским файлам STL и URDF (SO-101 / Robo I)",
        "s1_badges": [
            ("100% своя разработка", "Механика, PCB и ПО"),
            ("12-бит энкодеры", "AS5600 • 4096 шагов/об"),
            ("Офлайн-ИИ (ACT)", "Без облачной зависимости"),
            ("Открытая модульность", "Ремонтопригодная 3D-печать"),
        ],
        # Slide 2
        "s2_top": "Инженерное видение и сравнение",
        "s2_kicker": "ОТКАЗ ОТ ЗАКРЫТЫХ «ЧЁРНЫХ ЯЩИКОВ»",
        "s2_title": "Проблема и решение: зачем мы создали платформу Robo I с нуля",
        "s2_sub": "Прямое сравнение закрытых коммерческих манипуляторов (350 000+ ₽) с нашей открытой отечественной разработкой",
        "s2_th": ["Критерий оценки", "Закрытые коммерческие аналоги (350+ тыс. ₽)", "Robo I + Robo_I_Studio_V7.2 (100% наша разработка)"],
        "s2_rows": [
            ("Учебная прозрачность", "Закрытый «чёрный ящик»: литой корпус и закрытая плата — студент не видит энкодеры, цепи питания и протоколы шин.", "Полностью открытый стек: модульные 3D-детали, своя плата ESP32-S3 в KiCad и открытый код всех уровней инженерии."),
            ("Цена и обслуживание", "Запредельная стоимость (от 350 000 ₽ за манипулятор); любая поломка останавливает практикум из-за дорогих запчастей.", "В разы доступнее: мгновенный ремонт в лаборатории вуза с помощью 3D-печати PETG, крепежа M3 и модульных STS3215."),
            ("ИИ и суверенитет данных", "Нет имитационного обучения либо требуется зарубежное облако и сложная настройка через консоль Linux.", "100% локальный офлайн-ИИ: синхронная запись с 3 камер, обучение ACT в один клик и автономный запуск в Robo_I_Studio_V7.2."),
            ("Кинематика и управление", "Часто ограничены 4 осями без прямого телеуправления Leader-Follower и бесконтактных датчиков положения.", "Полные 6-DOF с невесомой ведущей рукой на AS5600 (задержка &lt;10 мс) и относительной калибровкой нуля в 1 клик."),
        ],
        "s2_banner": "Результат: Robo I превращает студента из пассивного оператора в инженера полного цикла — от CAD и схемотехники до нейросетей.",
        # Slide 3
        "s3_top": "Механическая анатомия (6-DOF)",
        "s3_kicker": "ТОЧНАЯ ГЕОМЕТРИЯ ИЗ НАШЕЙ РЕАЛЬНОЙ СБОРКИ STL / URDF",
        "s3_title": "Механическая анатомия 3D-печатного 6-DOF манипулятора Robo I",
        "s3_sub": "Шесть вращательных осей, каркас из PETG / CF-PETG, прямоугольные шинные приводы STS3215 и стальные подшипники",
        "s3_axes": [
            ("1. Основание (Base)", "J1 • 360°", "Полный горизонтальный разворот для охвата всей рабочей зоны на опорном подшипнике."),
            ("2. Плечо (Shoulder)", "J2 • High Torque", "Силовое звено подъёма на базе шинного сервопривода STS3215 высокого момента."),
            ("3. Локоть (Elbow)", "J3 • 0..4095", "Широкий рабочий диапазон с аппаратной записью границ Min/Max в EEPROM."),
            ("4. Наклон кисти", "J4 • Pitch", "Вертикальная ориентация схвата для работы под углом и точного подхода сверху."),
            ("5. Вращение кисти", "J5 • Roll", "Осевой поворот схвата для совмещения с ориентацией детали перед захватом."),
            ("6. Схват (Gripper)", "J6 • 2-Finger", "Двухпальцевый 3D-печатный схват с контролем тока и усилия зажима."),
        ],
        "s3_mat_t": "Жёсткость конструкции и повторяемость без люфтов",
        "s3_mat_p": "Детали печатаются из матово-чёрного PETG / угленаполненного CF-PETG со стальными шарикоподшипниками и алюминиевыми качалками сервоприводов — минимальный люфт и быстрая замена любого звена.",
        "s3_img_cap": "Программный 3D-рендер реальной сборки URDF + STL нашего манипулятора",
        # Slide 4
        "s4_top": "Внутренняя архитектура (разнесённый вид)",
        "s4_kicker": "ПРОГРАММНАЯ РАЗНЕСЁННАЯ СХЕМА ПО 13 РЕАЛЬНЫМ STL-ДЕТАЛЯМ",
        "s4_title": "Разнесённая CAD-архитектура нашего 3D-печатного манипулятора",
        "s4_sub": "Реальные STL-узлы разнесены вдоль осей сборки, открывая все 6 прямоугольных приводов STS3215 и кронштейны",
        "s4_img_cap": "Честный программный разнесённый вид (Exploded CAD), построенный напрямую из 13 STL-файлов",
        "s4_cards": [
            ("1. Шесть отсеков под STS3215", "Каждый шарнир вмещает прямоугольный шинный сервопривод в жёстком вентилируемом 3D-печатном кармане."),
            ("2. Разделённая трассировка шины", "3-проводные шлейфы шины уложены вдоль звеньев отдельно от чувствительных сигнальных линий I2C энкодеров."),
            ("3. Стальные подшипники и качалки", "Изгибающие нагрузки воспринимаются стальными подшипниками и алюминиевыми качалками, а не пластиковыми осями."),
            ("4. Модульный ремонт за 5 минут", "Любой кронштейн, палец схвата или привод снимается одним ключом под винт M3 и заменяется за считанные минуты."),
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
        "s7_sub": "Ведущая рука на энкодерах AS5600 (ESP32) мгновенно передаёт движение ведомой руке STS3215 по шине 1 Мбод",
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
        # Slide 9
        "s9_top": "Центр управления Robo_I_Studio_V7.2",
        "s9_kicker": "ПОЛНЫЙ РЕАЛЬНЫЙ СКРИНШОТ НАШЕГО ПРИЛОЖЕНИЯ",
        "s9_title": "Robo_I_Studio_V7.2 — телеуправление, калибровка и обучение ИИ",
        "s9_sub": "Объединяет Leader (COM41), Follower (COM42), тест 3 камер MJPG, локальное обучение ACT на GPU и автономный запуск",
        "s9_img_cap": "Реальный полный скриншот окна Robo_I_Studio_V7.2 (модуль ИИ, 3 камер и калибровки)",
        "s9_cards": [
            ("Единый контур оборудования и ИИ", "Настройка портов COM41/COM42, синхронизация нуля, проверка 3 камер MJPG 640×480@30fps и запись датасетов в одном окне."),
            ("Мгновенный E-STOP и телеметрия", "Верхняя панель с кнопкой аварийного снятия момента, контролем тока/температуры/нагрузки и безопасным стартом Torque OFF."),
            ("Программатор ID и границ EEPROM", "Сканирование шины 1 Мбод, смена ID сервоприводов и прямая запись аппаратных упоров Min/Max в память EEPROM."),
            ("Безопасная передача портов", "Автоматически освобождает COM-порты и камеры перед стартом записи, локального обучения CUDA ACT или автономного прогона."),
        ],
        # Slide 10
        "s10_top": "Обучение ИИ без программирования",
        "s10_kicker": "БЕЗ СТРОЧКИ КОДА — ОБУЧЕНИЕ ПОКАЗОМ РУКОЙ",
        "s10_title": "Доступное обучение ИИ за 3 шага (политика ACT)",
        "s10_sub": "Как любой студент или преподаватель обучает автономной сортировке за одно 45-минутное занятие",
        "s10_steps": [
            ("Демонстрация рукой", "Запись Leader + 3 камеры", "Оператор ведёт лёгкую руку Leader, захватывая синий куб и перенося его в тарелку. Студия синхронно пишет 12-битные углы и 3 видеопотока.", "Без обратной кинематики и ручного кода!"),
            ("Локальное обучение в 1 клик", "100% офлайн-политика ACT", "Нажмите Launch Local Training. Трансформерная модель ACT обучается локально на GPU/CPU (оптимизация TF32) без отправки данных в сеть.", "Профили: Fast (5k) / Balanced (15k) / High (25k)"),
            ("Автономное выполнение", "Замкнутый цикл по 3 камерам", "Нажмите Run Autonomous Policy. Манипулятор сам оценивает сцену по 3 камерам и переносит куб — адаптируясь к новым позициям на столе!", "Визуальное обобщение и миллиметровая точность"),
        ],
        "s10_banner": "Педагогический эффект: студенты запускают реальный ИИ в первый день, а затем осваивают Python, прошивки ESP32, KiCad и 3D-CAD.",
        # Slide 11
        "s11_top": "Применение в образовании и автоматизации",
        "s11_kicker": "ОДНА МОДУЛЬНАЯ ПЛАТФОРМА — ДВА ЦЕЛЕВЫХ СЕГМЕНТА",
        "s11_title": "Применение: лаборатории вузов и настольная автоматизация",
        "s11_sub": "Инженерный практикум полного цикла для университетов + быстрая перенастройка настольных ячеек в малой индустрии",
        "s11_svg_labels": {
            "edu_diag_t": "УЧЕБНО-ИССЛЕДОВАТЕЛЬСКИЙ СТЕНД ВУЗА / СПО",
            "edu_diag_b": "10 двуруких рабочих мест студентов по цене 1 закрытого промробота",
            "ind_diag_t": "НАСТОЛЬНАЯ ЯЧЕЙКА СОРТИРОВКИ И ЛАБОРАТОРНОЙ АВТОМАТИЗАЦИИ",
            "ind_diag_b": "Переобучение на новую деталь показом руки за 5 минут без ПЛК",
        },
        "s11_edu_t": "Университеты, колледжи СПО и технопарки",
        "s11_edu_b": [
            "Единый практикум: 3D-моделирование, силовая электроника KiCad, фильтрация сигналов на C++, зрение и нейросети ACT.",
            "100% ремонтопригодность силами учебной лаборатории на любом FDM 3D-принтере без простоев.",
        ],
        "s11_ind_t": "Малая автоматизация, контроль качества и лаборатории",
        "s11_ind_b": [
            "Разбраковка и сортировка радиокомпонентов и печатных плат с визуальным контролем (Visual QC).",
            "Автоматизированная перестановка пробирок и образцов в биохимических и испытательных лабораториях.",
        ],
        # Slide 12
        "s12_top": "Дорожная карта развития",
        "s12_kicker": "ПЕРСПЕКТИВНЫЕ РАЗРАБОТКИ И МАСШТАБИРОВАНИЕ",
        "s12_title": "Дорожная карта: офлайн-голос, VLA-модели и комплекты модернизации",
        "s12_sub": "Развитие от университетских практикумов к интеллектуальному дооснащению промышленных манипуляторов",
        "s12_phases": [
            ("ЭТАП Q1–Q2", "Офлайн-голосовые команды", "Локальный Speech-to-Action", [
                "Голосовая маршрутизация задач без интернета («Возьми синий куб и положи на тарелку») на локальном ПК.",
                "Мгновенное переключение обученных навыков голосом оператора.",
            ]),
            ("ЭТАП Q3–Q4", "Модели Vision-Language-Action", "Обобщение VLA (Zero-Shot)", [
                "Компактные локальные VLA-модели для работы с незнакомыми предметами и при сложном освещении.",
                "Автоматическая коррекция траектории и обход препятствий.",
            ]),
            ("МАСШТАБИРОВАНИЕ", "Комплекты модернизации", "Smart Retrofit Kits", [
                "Набор дооснащения (энкодеры AS5600 + плата V4 ESP32-S3 + Robo_I_Studio) для перевода старых роботов на ИИ-управление.",
                "Снижение затрат более чем на 85% по сравнению с покупкой нового оборудования.",
            ]),
        ],
        "s12_banner": "Стратегический задел: единая аппаратно-программная архитектура работает и в учебном классе, и в промышленном ретрофите.",
        # Slide 13
        "s13_top": "Готовность к живой демонстрации",
        "s13_kicker": "РАБОТАЮЩАЯ В ЛАБОРАТОРИИ СИСТЕМА — ГОТОВА К ТЕСТУ СЕГОДНЯ",
        "s13_title": "Итоги и готовность к живой демонстрации",
        "s13_sub": "Приглашаем преподавателей и экспертов лично протестировать телеуправление и Robo_I_Studio_V7.2 прямо сейчас",
        "s13_cards": [
            ("1. 100% суверенная инженерия", "3D-печатная механика, плата V4 ESP32-S3, прошивка AS5600 с фильтром 1€, 3 камеры и Robo_I_Studio_V7.2 созданы нашей командой."),
            ("2. Полная готовность на стенде", "Обе руки, калибровка в 1 клик, захват с 3 камер, защита E-STOP и обученные чекпоинты ACT готовы к показу."),
            ("3. Практическая ценность для вуза", "Готовое решение для лабораторных работ, курсовых проектов и научных исследований по доступной цене."),
        ],
        "s13_cta_t": "Спасибо за внимание — приглашаем протестировать Robo I вживую",
        "s13_cta_s": "Возьмите в руку ведущий манипулятор Leader Arm, оцените отклик и интерфейс Robo_I_Studio_V7.2 и задайте вопросы!",
    },

    "AR": {
        "lang": "ar",
        "dir": "rtl",
        "title": "Robo I — العرض التقني الرسمي | Robo_I_Studio_V7.2",
        "brand_top": f"منصة {ltr('Robo I')} الوطنية للروبوتات المكتبية الذكية",
        "tag_top": "ROBO I PLATFORM  |  ROBO_I_STUDIO_V7.2  |  100% IN-HOUSE",
        "slide_word": "شريحة",
        "of_word": "من",
        "footer_right": f"منصة {ltr('Robo I')} &nbsp;|&nbsp; {ltr('Robo_I_Studio_V7.2')} &nbsp;|&nbsp; تطوير هندسي داخلي 100%",
        # Slide 1
        "s1_pill": "العرض التقني الرسمي — تقييم الأساتذة واللجنة الهندسية",
        "s1_h1": f'منصة <span class="accent">{ltr("Robo I")}</span> الروبوتية المتكاملة',
        "s1_h2": f"ذراع مكتبي {ltr('6-DOF')} مطبوع ثلاثي الأبعاد + بيئة {ltr('Robo_I_Studio_V7.2')} للذكاء الاصطناعي المحلي",
        "s1_card_t": f"لماذا تُعد منصة {ltr('Robo I')} منظومة هندسية متكاملة من الصفر؟",
        "s1_bullets": [
            f"<strong>تطوير داخلي 100%:</strong> الميكانيكا المطبوعة، بوردة القوى {ltr('ESP32-S3')}، فيرموير إنكودرات {ltr('AS5600')}، الرؤية بـ 3 كاميرات، واستوديو التدريب المحلي من بناء فريقنا.",
            f"<strong>معمارية مفتوحة وشفافة:</strong> تلغي «الصندوق الأسود» وتتيح للطالب فحص كل سيرفو {ltr('STS3215')} وإنكودر مغناطيسي ومحمل ومسار طاقة عملياً.",
            f"<strong>ذكاء اصطناعي محلي بدون كود:</strong> تدريب المهام ذاتياً بالمحاكاة اليدوية (سياسة {ltr('ACT')}) على حاسوب عادي أوفلاين بدون أي سحابة خارجية.",
        ],
        "s1_img_cap": f"رندر هندسي ثلاثي الأبعاد مطابق 100% لملفات {ltr('STL')} و {ltr('URDF')} الفعلية لذراعنا ({ltr('SO-101 / Robo I')})",
        "s1_badges": [
            ("تطوير داخلي 100%", ltr("Mechanics, PCB & Studio")),
            (f"إنكودرات {ltr('12-Bit')}", ltr("AS5600 • 4096 Steps/Rev")),
            ("ذكاء محلي أوفلاين", ltr("100% Offline ACT Policy")),
            ("مفتوح وقابل للصيانة", ltr("3D-Printed Modular Stack")),
        ],
        # Slide 2
        "s2_top": "الرؤية الهندسية والمقارنة السوقية",
        "s2_kicker": "كسر احتكار الصناديق المغلقة باهظة الثمن",
        "s2_title": f"المشكلة والحل: لماذا بنينا منظومة {ltr('Robo I')} من الصفر؟",
        "s2_sub": f"مقارنة هندسية مباشرة بين الأذرع التجارية المغلقة ({ltr('350,000+ RUB')}) وبين منصتنا المفتوحة المطوّرة داخلياً",
        "s2_th": ["معيار التقييم الهندسي", f"الأذرع التجارية المغلقة ({ltr('350k+ RUB')})", f"منظومة {ltr('Robo I')} وبيئة {ltr('Robo_I_Studio_V7.2')} (تطويرنا 100%)"],
        "s2_rows": [
            ("الشفافية التعليمية والهندسية", "صندوق أسود مغلق كلياً: غلاف مقفول وبوردات مصبوبة؛ لا يستطيع الطالب رؤية الإنكودر أو دراسة دوائر القوى أو بروتوكول المواتير.", f"منظومة مكشوفة بالكامل: وصلات معيارية مطبوعة، بوردة {ltr('ESP32-S3')} مخصصة في {ltr('KiCad')}، وكود شفاف لكل طبقات الهندسة."),
            ("التكلفة والصيانة المعملية", f"تكلفة باهظة تتجاوز {ltr('350,000 RUB')} للذراع الواحد؛ أي عطل يوقف المعمل بسبب احتكار قطع الغيار.", f"جزء بسيط من التكلفة: صيانة فورية داخل المعمل بقطع {ltr('PETG')} مطبوعة ومسامير {ltr('M3')} قياسية وسيرفوهات {ltr('STS3215')} معيارية."),
            ("الذكاء الاصطناعي والخصوصية", f"تفتقر للتعلم بالمحاكاة أو تشترط اشتراكات سحابية أجنبية وإعدادات معقدة عبر سطر أوامر {ltr('Linux')}.", f"ذكاء اصطناعي محلي 100% أوفلاين: تسجيل متزامن بـ 3 كاميرات، تدريب {ltr('ACT')} بضغطة زر، وتشغيل ذاتي داخل {ltr('Robo_I_Studio_V7.2')}."),
            ("الكينماتيكا والتحكم", f"غالباً محدودة بـ {ltr('4-DOF')} بدون تحكم توأمي عديم المقاومة ({ltr('Leader-Follower')}) أو حساسات مغناطيسية مطلقة.", f"كينماتيكا {ltr('6-DOF')} كاملة مع ذراع قائد بإنكودرات {ltr('AS5600')} (استجابة {ltr('&lt;10 ms')}) ومعايرة نسبية بضغطة واحدة."),
        ],
        "s2_banner": f"النتيجة: يحوّل {ltr('Robo I')} الطالب من مستخدم يضغط أزراراً إلى مهندس ميكاترونكس وذكاء اصطناعي يفهم ويبني ويدرّب الروبوت بالكامل.",
        # Slide 3
        "s3_top": f"التشريح الميكانيكي ({ltr('6-DOF')})",
        "s3_kicker": f"هندسة مطابقة 100% لتجميع ملفات {ltr('STL / URDF')} الفعلية",
        "s3_title": f"التشريح الميكانيكي للذراع المطبوع ثلاثي الأبعاد {ltr('Robo I')} ({ltr('6-DOF')})",
        "s3_sub": f"ستة محاور دورانية، هيكل {ltr('PETG / CF-PETG')} مطبوع، سيرفوهات تسلسلية مستطيلة ({ltr('STS3215')})، ومحامل كريات معدنية",
        "s3_axes": [
            (f"1. القاعدة ({ltr('Base')})", "J1 • 360°", "دوران أفقي واسع لمسح طاولة العمل بالكامل على محمل كريات معدني عريض."),
            (f"2. الكتف ({ltr('Shoulder')})", "J2 • High Torque", f"محور الرفع الرئيسي المدعوم بسيرفو تسلسلي مستطيل عالي العزم ({ltr('STS3215')})."),
            (f"3. المرفق ({ltr('Elbow')})", "J3 • 0..4095", f"مدى حركي فسيح مع حدود أمان زاوّية مبرمجة في ذاكرة {ltr('EEPROM')}."),
            ("4. ميلان المعصم", "J4 • Wrist Pitch", "توجيه زاوية القبضة للأعلى والأسفل للتعامل الدقيق مع الأسطح والأجسام."),
            ("5. دوران المعصم", "J5 • Wrist Roll", "تدوير محوري للقبضة لمطابقة اتجاه الجسم قبل إغلاق الفكوك."),
            (f"6. القبضة ({ltr('Gripper')})", "J6 • 2-Finger", "قبضة مطبوعة ثلاثية الأبعاد بفك ثابت وفك متحرك مع مراقبة لحظية للعزم والتيار."),
        ],
        "s3_mat_t": "الصلابة الميكانيكية والتكرارية بلا خلوص",
        "s3_mat_p": f"هياكل مطبوعة بدقة عالية من خامة {ltr('PETG / CF-PETG')} باللون الأسود المطفي ومدعّمة بمحامل كريات فولاذية وقرون سيرفو ألمنيوم ({ltr('Aluminum Servo Horns')})، مما يمنع الخلوص الميكانيكي ويتيح استبدال أي وصلة خلال دقائق.",
        "s3_img_cap": f"رندر برمجي ثلاثي الأبعاد لتجميع ملفات {ltr('URDF')} وملفات {ltr('STL')} الفعلي ذي الستة محاور",
        # Slide 4
        "s4_top": "المعمارية الداخلية (التفكيك الهندسي)",
        "s4_kicker": f"تفكيك برمجي حقيقي مبني مباشرة من 13 ملف {ltr('STL')} فعلي",
        "s4_title": f"المنظور التفكيكي الهندسي ({ltr('Exploded CAD View')}) لذراعنا المطبوع",
        "s4_sub": f"فصل الوصلات الفعلية على محاور التجميع لكشف السيرفوهات التسلسلية الستة ({ltr('STS3215')}) وحوامل التثبيت",
        "s4_img_cap": f"منظور تفكيكي هندسي مرسوم برمجياً من ملفات {ltr('STL')} الـ 13 الحقيقية لذراعنا",
        "s4_cards": [
            (f"1. ست حجيرات لسيرفوهات {ltr('STS3215')}", "يستقر كل سيرفو تسلسلي مستطيل داخل جيب مطبوع صلب ومفتوح التهوية لتبديد الحرارة أثناء التشغيل المستمر."),
            ("2. مسارات معزولة لكابلات الناقل", f"تمتد كابلات الناقل التسلسلي ثلاثية الأطراف ({ltr('3-Pin')}) في مسارات منظمة تفصل تغذية المواتير {ltr('5V')} عن خطوط الحساسات."),
            ("3. محامل كريات وقرون سيرفو ألمنيوم", f"تتحمل محامل الكريات الفولاذية وقرون سيرفو ألمنيوم ({ltr('Aluminum Servo Horns')}) الأحمال الجانبية بدلاً من المحاور البلاستيكية."),
            ("4. صيانة معيارية في 5 دقائق", f"يمكن فك واستبدال أي وصلة مطبوعة أو فك قبضة أو سيرفو بمفتاح مسامير {ltr('M3')} واحد في أقل من 5 دقائق."),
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
        "s7_sub": f"ذراع القائد الخفيف ({ltr('ESP32 + AS5600')}) ينقل حركة اليد فوراً للذراع التابع ({ltr('STS3215')}) عبر ناقل {ltr('1 Mbps')}",
        "s7_img_cap": "صورة حقيقية أثناء التشغيل: اقتراب الذراع التابع لالتقاط المكعب الأزرق وذراع القائد يميناً",
        "s7_kpis": [("&lt;10 ms", "زمن الاستجابة الكلي"), ("1 Mbps", "سرعة الناقل التسلسلي"), ("1-Click", "معايرة نسبية للصفر")],
        "s7_c1_t": f"توأم كينماتيكي عديم المقاومة ({ltr('Leader Arm')})",
        "s7_c1_p": f"استبدال المحركات الثقيلة بإنكودرات {ltr('AS5600')} لا تلامسية تُقرأ بتردد {ltr('~100 Hz')} عبر {ltr('COM41')} يمنح المستخدم توجيهاً يدوياً خفيفاً وطبيعياً بلا مقاومة.",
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
        # Slide 9
        "s9_top": f"مركز التحكم {ltr('Robo_I_Studio_V7.2')}",
        "s9_kicker": "لقطة شاشة كاملة وحقيقية لبيئة التشغيل والتدريب",
        "s9_title": f"مركز التحكم والتدريب المتكامل {ltr('Robo_I_Studio_V7.2')}",
        "s9_sub": f"يجمع ذراع القائد ({ltr('COM41')}) والتابع ({ltr('COM42')}) وفحص الكاميرات الثلاث وتدريب {ltr('ACT')} المحلي والتشغيل الذاتي",
        "s9_img_cap": f"لقطة شاشة كاملة غير مقصوصة لبرنامج {ltr('Robo_I_Studio_V7.2')} (إعداد الأذرع، الكاميرات الثلاث وتدريب {ltr('ACT')})",
        "s9_cards": [
            ("سير عمل موحّد للعتاد والذكاء", f"ضبط التابع ({ltr('COM42')}) والقائد ({ltr('esp32_as5600_leader COM41')})، مزامنة الصفر، وفحص الكاميرات الثلاث بدقة {ltr('640×480@30fps')}."),
            (f"إيقاف طوارئ فوري ({ltr('E-STOP')}) وحماية", "شريط علوي دائم لفصل العزم لحظياً، مع مراقبة الحرارة والتيار والحمل وفصل العزم تلقائياً عند بدء الاتصال."),
            (f"مبرمج معرفات وحدود {ltr('EEPROM')}", f"فحص ناقل {ltr('1 Mbps')}، تغيير معرفات {ltr('ID')}، وكتابة حدود الزوايا القصوى {ltr('Min/Max')} مباشرة في ذاكرة المواتير."),
            ("التسليم الآمن للمنافذ والكاميرات", f"تحرير منافذ {ltr('COM')} والكاميرات تلقائياً قبل بدء تسجيل الحلقات أو التدريب المحلي على {ltr('CUDA')} أو التشغيل الذاتي."),
        ],
        # Slide 10
        "s10_top": "تدريب الذكاء الاصطناعي لغير المبرمجين",
        "s10_kicker": "بدون كتابة سطر كود واحد — التدريب بالعرض اليدوي",
        "s10_title": f"تدريب الذكاء الاصطناعي في 3 خطوات فطرية (سياسة {ltr('ACT')})",
        "s10_sub": "كيف يدرّب أي طالب أو أستاذ مهمة التقاط ووضع ذاتية في حصة معملية واحدة مدتها 45 دقيقة",
        "s10_steps": [
            ("العرض باليد", "تسجيل القائد + 3 كاميرات", f"يمسك الطالب ذراع القائد الخفيف لالتقاط المكعب الأزرق ووضعه في الطبق، بينما يسجل {ltr('Robo_I_Studio_V7.2')} زوايا الـ {ltr('12-Bit')} والكاميرات الثلاث.", "بدون كينماتيكا عكسية أو برمجة مسارات!"),
            ("تدريب محلي بضغطة زر", f"سياسة {ltr('ACT')} أوفلاين 100%", f"اضغط {ltr('Launch Local Training')}؛ تتدرب شبكة {ltr('ACT')} محلياً على {ltr('GPU / CPU')} (مع تحسين {ltr('TF32')}) دون رفع أي بيانات للسحابة.", f"أنماط جاهزة: {ltr('Fast (5k) / Balanced (15k) / High (25k)')}"),
            ("التشغيل الذاتي المستقل", "حلقة مغلقة بالرؤية", f"اضغط {ltr('Run Autonomous Policy')}؛ يراقب الذراع التابع الطاولة بكاميراته الثلاث وينفذ المهمة ذاتياً حتى مع تغيّر موضع المكعب!", "تكيف بصري فوري ودقة مليمترية"),
        ],
        "s10_banner": f"نقلة تعليمية: يدرّب الطلاب ذكاءً اصطناعياً روبوتياً حقيقياً في اليوم الأول، ثم يتعمقون في {ltr('Python')} وفيرموير {ltr('ESP32')} وتصميم {ltr('KiCad')} والـ {ltr('3D CAD')}.",
        # Slide 11
        "s11_top": "التطبيقات في التعليم والأتمتة المكتبية",
        "s11_kicker": "منصة معيارية واحدة تخدم قطاعين استراتيجيين",
        "s11_title": "التطبيقات الواقعية: معامل الجامعات والأتمتة المكتبية الخفيفة",
        "s11_sub": "تأهيل هندسي متكامل للثورة الصناعية الرابعة + خلايا فرز ومناولة مكتبية سريعة إعادة التدريب",
        "s11_svg_labels": {
            "edu_diag_t": "محطة العمل الجامعية المتكاملة للميكاترونكس والذكاء الاصطناعي",
            "edu_diag_b": "تجهيز 10 محطات طلابية مزدوجة بتكلفة ذراع صناعي مغلق واحد",
            "ind_diag_t": "خلية الأتمتة المكتبية لفرز الإلكترونيات ومناولة عينات المعامل",
            "ind_diag_b": f"إعادة تدريب المهمة باليد في 5 دقائق بدون برمجة {ltr('PLC')} معقدة",
        },
        "s11_edu_t": "كليات الهندسة والمعاهد التقنية ومراكز الابتكار",
        "s11_edu_b": [
            f"منهج متكامل يجمع التصميم ثلاثي الأبعاد، بوردات القوى {ltr('KiCad')}، معالجة الإشارة {ltr('C++')}، الرؤية الحاسوبية، وشبكات {ltr('ACT')}.",
            "قابلية صيانة 100% داخل الجامعة باستخدام أي طابعة ثلاثية الأبعاد دون توقف المعمل لانتظار قطع غيار مستوردة.",
        ],
        "s11_ind_t": "الصناعة الخفيفة وفحص الإلكترونيات وأتمتة المعامل",
        "s11_ind_b": [
            f"فرز المكونات الإلكترونية وفحص الجودة البصري ({ltr('Visual QC')}) للبوردات وتجميع الأطقم الدقيقة على سطح المكتب.",
            "مناولة أنابيب العينات في المعامل الكيميائية والطبية بأمان وتكرارية عالية مع سهولة تغيير المهمة بالعرض اليدوي.",
        ],
        # Slide 12
        "s12_top": "خارطة الطريق التقنية المستقبلية",
        "s12_kicker": "قدرات الجيل القادم والتوسع الصناعي",
        "s12_title": f"خارطة الطريق: الأوامر الصوتية أوفلاين، نماذج {ltr('VLA')}، وأطقم الترقية",
        "s12_sub": f"توسع معياري ينقل {ltr('Robo I')} من معامل الجامعات إلى ترقية الأذرع الصناعية القائمة",
        "s12_phases": [
            (ltr("PHASE Q1–Q2"), "توجيه المهام بالأوامر الصوتية أوفلاين", ltr("Local Speech-to-Action"), [
                "تنفيذ أوامر صوتية طبيعية محلياً 100% (مثل: «التقط المكعب الأزرق وضعه في الطبق») دون اتصال بالإنترنت.",
                "التبديل الفوري بين المهارات الحركية المدرّبة بالأمر الصوتي.",
            ]),
            (ltr("PHASE Q3–Q4"), f"نماذج {ltr('VLA')} للتعميم الذكي", ltr("Vision-Language-Action"), [
                f"دمج نماذج {ltr('VLA')} محلية خفيفة للتعامل مع أجسام جديدة وإضاءة متغيرة وبيئات غير مألوفة.",
                "تصحيح المسار لحظياً وتفادي العوائق تلقائياً.",
            ]),
            (ltr("SCALE-UP"), "أطقم الترقية الذكية للمصانع", ltr("Smart Retrofit Kits"), [
                f"حزمة ترقية معيارية (إنكودرات {ltr('AS5600')} وبوردة {ltr('V4 ESP32-S3')} وبيئة {ltr('Robo_I_Studio')}) لتحويل الأذرع القديمة إلى روبوتات ذكية.",
                "توفير يتجاوز 85% مقارنة باستبدال المعدات القائمة بالكامل.",
            ]),
        ],
        "s12_banner": "الميزة الاستراتيجية: نفس المنظومة العتادية والبرمجية التي يتقنها الطالب اليوم هي التي تقود أطقم الترقية الصناعية غداً.",
        # Slide 13
        "s13_top": "الجاهزية للعرض الحي والأسئلة",
        "s13_kicker": "منظومة حقيقية تعمل في معملنا اليوم — جاهزة للتجربة المباشرة",
        "s13_title": "الملخص والجاهزية الكاملة للعرض الحي",
        "s13_sub": f"ندعو الأساتذة الكرام لتجربة التحكم التوأمي باليد واستعراض {ltr('Robo_I_Studio_V7.2')} مباشرة الآن",
        "s13_cards": [
            ("1. سيادة هندسية داخلية 100%", f"الميكانيكا المطبوعة، بوردة {ltr('V4 ESP32-S3')}، فيرموير {ltr('AS5600')} بفلتر {ltr('1€')}، الرؤية الثلاثية، و{ltr('Robo_I_Studio_V7.2')} من بناء فريقنا."),
            ("2. مختبرة وشغالة على الطاولة الآن", f"الذراعان، معايرة {ltr('12-Bit')} بضغطة زر، الكاميرات الثلاث، حماية {ltr('E-STOP')}، وموديلات {ltr('ACT')} المدرّبة جاهزة للعرض."),
            ("3. قيمة أكاديمية وبحثية فورية", "جاهزة للتطبيق في المقررات المعملية ومشاريع التخرج وأبحاث الروبوتات الذكية بجزء بسيط من تكلفة المستورد."),
        ],
        "s13_cta_t": f"شكراً لحضوركم — مرحباً بكم في التجربة الحية لمنظومة {ltr('Robo I')}",
        "s13_cta_s": f"تفضلوا بتحريك ذراع القائد ({ltr('Leader Arm')}) بأنفسكم ومعاينة {ltr('Robo_I_Studio_V7.2')} وطرح الأسئلة الفنية ({ltr('Live Demo & Q&A')})",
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
        pill = f'<span class="footer-pill">{c["slide_word"]} {n} {c["of_word"]} 13</span>'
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

    # Slide 3 (Notice: axis-tag has dir="ltr" directly, zero nested span.ltr!)
    s3_axes_html = "".join(
        f'<div class="axis-card"><div class="axis-head"><span class="axis-name">{a[0]}</span><span class="axis-tag" dir="ltr">{a[1]}</span></div><div class="axis-desc">{a[2]}</div></div>'
        for a in c["s3_axes"]
    )

    # Slide 4
    card_colors = ["card-cyan", "card-amber", "card-emerald", "card-purple"]
    title_colors = ["", "amber", "emerald", "purple"]
    s4_cards_html = "".join(
        f'<div class="card {cc}"><div class="card-title {tc}">{ct}</div><p>{cp}</p></div>'
        for (ct, cp), cc, tc in zip(c["s4_cards"], card_colors, title_colors)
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

    # Slide 8 (3 distinct real dataset frames: Top with blue cube, Wrist holding blue cube, Front placing blue cube)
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

    # Slide 9
    s9_colors = ["card-cyan", "card-rose", "card-amber", "card-emerald"]
    s9_tcolors = ["", "rose", "amber", "emerald"]
    s9_cards_html = "".join(
        f'<div class="card {cc}"><div class="card-title {tc}">{t}</div><p>{p}</p></div>'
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

    # Slide 11
    edu_svg, ind_svg = make_slide11_diagrams(c["s11_svg_labels"])
    s11_edu_html = "".join(f"<li>{b}</li>" for b in c["s11_edu_b"])
    s11_ind_html = "".join(f"<li>{b}</li>" for b in c["s11_ind_b"])

    # Slide 12
    s12_styles = [("card-cyan", "", "#38bdf8"), ("card-purple", "purple", "#c084fc"), ("card-emerald", "emerald", "#34d399")]
    s12_html = ""
    for (tag, pt, ps, pbs), (cc, tc, tagc) in zip(c["s12_phases"], s12_styles):
        pb_html = "".join(f"<li>{b}</li>" for b in pbs)
        s12_html += f'''
        <div class="card {cc}" style="display:flex; flex-direction:column; gap:8px;">
          <div style="font-family:Inter,sans-serif; font-size:11.5px; font-weight:800; color:{tagc}; letter-spacing:1px;">{tag}</div>
          <div class="card-title {tc}" style="font-size:15.5px; margin-bottom:0;">{pt}</div>
          <div style="font-size:11.5px; color:#94a3b8; font-weight:700;">{ps}</div>
          <ul>{pb_html}</ul>
        </div>'''

    # Slide 13
    s13_styles = [("card-cyan", ""), ("card-emerald", "emerald"), ("card-amber", "amber")]
    s13_html = "".join(
        f'<div class="card {cc}"><div class="card-title {tc}">{t}</div><p>{p}</p></div>'
        for (t, p), (cc, tc) in zip(c["s13_cards"], s13_styles)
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
    --card-bg: rgba(16, 28, 52, 0.82);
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
    padding: 16px 36px 14px 36px;
    display: flex;
    flex-direction: column;
    gap: 12px;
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

  .slide-kicker {{ font-size: 10.8px; font-weight: 800; color: var(--cyan-bright); letter-spacing: 0.4px; }}
  .slide-title {{ font-size: 22.5px; font-weight: 800; line-height: 1.24; color: #ffffff; }}
  .slide-sub {{ font-size: 12.6px; color: var(--text-muted); font-weight: 600; }}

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
    border-radius: 13px;
    padding: 12px 15px;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);
    text-align: {align};
  }}

  .card-cyan {{ border-color: rgba(6, 182, 212, 0.5); }}
  .card-emerald {{ border-color: rgba(16, 185, 129, 0.5); background: rgba(10, 34, 30, 0.74); }}
  .card-amber {{ border-color: rgba(245, 158, 11, 0.5); }}
  .card-rose {{ border-color: rgba(244, 63, 94, 0.48); background: rgba(38, 14, 24, 0.74); }}
  .card-purple {{ border-color: rgba(168, 85, 247, 0.48); }}

  .card-title {{
    font-size: 14px;
    font-weight: 800;
    color: var(--cyan-bright);
    margin-bottom: 5px;
  }}

  .card-title.emerald {{ color: #34d399; }}
  .card-title.amber {{ color: #fbbf24; }}
  .card-title.rose {{ color: #fb7185; }}
  .card-title.purple {{ color: #c084fc; }}

  .card p, .card li {{
    font-size: 12.2px;
    line-height: 1.48;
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

  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 15px; flex: 1; min-height: 0; }}
  .grid-2-img {{ display: grid; grid-template-columns: 1.08fr 1fr; gap: 16px; flex: 1; min-height: 0; align-items: stretch; }}
  .grid-2-img-rev {{ display: grid; grid-template-columns: 1fr 1.12fr; gap: 16px; flex: 1; min-height: 0; align-items: stretch; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 13px; }}

  /* Non-cropping, non-clipping image container! */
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

  /* Dedicated static caption footer bar — NEVER clips corners or overlaps subject! */
  .img-cap-bar {{
    padding: 7px 16px;
    background: rgba(8, 15, 32, 0.96);
    border-top: 1px solid rgba(56, 189, 248, 0.28);
    font-size: 11px;
    font-weight: 700;
    color: #e2e8f0;
    text-align: {align};
    flex-shrink: 0;
  }}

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
    font-size: 12.5px;
    font-weight: 800;
    padding: 10px 13px;
    text-align: {align};
    border-bottom: 1.5px solid rgba(6, 182, 212, 0.5);
  }}

  table.comp-table td {{
    padding: 9px 13px;
    font-size: 12px;
    line-height: 1.45;
    color: var(--text-body);
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
    vertical-align: top;
    text-align: {align};
  }}

  table.comp-table tr:last-child td {{ border-bottom: none; }}
  table.comp-table td.col-crit {{ font-weight: 800; color: #ffffff; width: 20%; background: rgba(15, 23, 42, 0.6); }}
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
    padding: 9px 16px;
    font-size: 12.5px;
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

  .hero-h1 {{ font-size: 33px; font-weight: 900; line-height: 1.18; color: #ffffff; }}
  .hero-h2 {{ font-size: 16px; font-weight: 700; color: #e2e8f0; margin-top: 6px; line-height: 1.4; }}
</style>
</head>
<body>

<!-- SLIDE 1: HERO COVER -->
<section class="slide">
  {topbar(c["brand_top"], c["tag_top"])}
  <div class="content" style="justify-content:space-between;">
    <div class="grid-2-img" style="flex:1;">
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:12px;">
        <div>
          <div style="display:inline-block; background:rgba(6,182,212,0.16); border:1px solid rgba(6,182,212,0.5); color:#38bdf8; padding:4px 12px; border-radius:999px; font-size:11.5px; font-weight:800; margin-bottom:10px;">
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
        <div class="img-body"><img src="images_authentic/01_real_arm_hero.png" alt="Robo I Exact CAD Hero" /></div>
        <div class="img-cap-bar">{c["s1_img_cap"]}</div>
      </div>
    </div>
    <div class="badge-strip">{s1_badges_html}</div>
  </div>
  {footer(1)}
</section>

<!-- SLIDE 2: PROBLEM VS SOLUTION -->
<section class="slide">
  {topbar(c["s2_top"], "SLIDE 02  |  PROBLEM VS. SOVEREIGN SOLUTION")}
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

<!-- SLIDE 3: MECHANICAL ANATOMY (6-DOF) -->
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
        <div class="img-body"><img src="images_authentic/01_real_arm_hero.png" alt="6-DOF Anatomy" /></div>
        <div class="img-cap-bar">{c["s3_img_cap"]}</div>
      </div>
    </div>
  </div>
  {footer(3)}
</section>

<!-- SLIDE 4: EXPLODED INTERNAL ARCHITECTURE -->
<section class="slide">
  {topbar(c["s4_top"], "SLIDE 04  |  EXPLODED INTERNAL ARCHITECTURE")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s4_kicker"]}</div>
      <div class="slide-title">{c["s4_title"]}</div>
      <div class="slide-sub">{c["s4_sub"]}</div>
    </div>
    <div class="grid-2-img">
      <div class="img-frame">
        <div class="img-body"><img src="images_authentic/02_exploded_3d_printed_arm.png" alt="Exploded CAD View" /></div>
        <div class="img-cap-bar">{c["s4_img_cap"]}</div>
      </div>
      <div style="display:flex; flex-direction:column; gap:9px; justify-content:space-between;">
        {s4_cards_html}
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

<!-- SLIDE 6: POWER ELECTRONICS & CUSTOM ESP32-S3 PCB -->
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
        <div class="svg-box" style="height:145px;">
          <svg viewBox="0 0 560 136" width="540" height="130" xmlns="http://www.w3.org/2000/svg" style="direction:ltr;">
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

<!-- SLIDE 7: REAL-TIME LEADER-FOLLOWER TELEOPERATION -->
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

<!-- SLIDE 8: 3-CAMERA COMPUTER VISION -->
<section class="slide">
  {topbar(c["s8_top"], "SLIDE 08  |  3-CAMERA COMPUTER VISION (TOP + WRIST + FRONT)")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s8_kicker"]}</div>
      <div class="slide-title">{c["s8_title"]}</div>
      <div class="slide-sub">{c["s8_sub"]}</div>
    </div>
    <div class="grid-3">{s8_cams_html}</div>
    <div class="svg-box" style="height:98px; flex-shrink:0;">
      <svg viewBox="0 0 1160 80" width="1160" height="80" xmlns="http://www.w3.org/2000/svg" style="direction:ltr;">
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

<!-- SLIDE 9: ROBO_I_STUDIO_V7.2 CONTROL CENTER -->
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
        <div class="img-body"><img src="images_authentic/06_studio_v72_lerobot_tab.png" alt="Real Robo_I_Studio_V7.2 Suite" /></div>
        <div class="img-cap-bar">{c["s9_img_cap"]}</div>
      </div>
      <div style="display:flex; flex-direction:column; gap:8px; justify-content:space-between;">
        {s9_cards_html}
      </div>
    </div>
  </div>
  {footer(9)}
</section>

<!-- SLIDE 10: EFFORTLESS AI FOR NON-PROGRAMMERS -->
<section class="slide">
  {topbar(c["s10_top"], "SLIDE 10  |  EFFORTLESS AI TRAINING (ACT WORKFLOW)")}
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

<!-- SLIDE 11: EDUCATION & BENCHTOP INDUSTRY APPLICATIONS (ZERO RECYCLED IMAGES!) -->
<section class="slide">
  {topbar(c["s11_top"], "SLIDE 11  |  EDUCATION & BENCHTOP INDUSTRY APPLICATIONS")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s11_kicker"]}</div>
      <div class="slide-title">{c["s11_title"]}</div>
      <div class="slide-sub">{c["s11_sub"]}</div>
    </div>
    <div class="grid-2" style="height:210px; flex-shrink:0;">
      <div class="svg-box" style="padding:4px;">{edu_svg}</div>
      <div class="svg-box" style="padding:4px;">{ind_svg}</div>
    </div>
    <div class="grid-2">
      <div class="card card-cyan">
        <div class="card-title">{c["s11_edu_t"]}</div>
        <ul>{s11_edu_html}</ul>
      </div>
      <div class="card card-emerald">
        <div class="card-title emerald">{c["s11_ind_t"]}</div>
        <ul>{s11_ind_html}</ul>
      </div>
    </div>
  </div>
  {footer(11)}
</section>

<!-- SLIDE 12: FUTURE TECHNICAL ROADMAP -->
<section class="slide">
  {topbar(c["s12_top"], "SLIDE 12  |  FUTURE ROADMAP (VOICE, VLA & RETROFIT)")}
  <div class="content">
    <div class="slide-head">
      <div class="slide-kicker">{c["s12_kicker"]}</div>
      <div class="slide-title">{c["s12_title"]}</div>
      <div class="slide-sub">{c["s12_sub"]}</div>
    </div>
    <div class="grid-3" style="flex:1;">{s12_html}</div>
    <div class="banner-highlight"><span style="font-size:17px;">🚀</span><span>{c["s12_banner"]}</span></div>
  </div>
  {footer(12)}
</section>

<!-- SLIDE 13: LIVE DEMO READINESS & Q&A -->
<section class="slide">
  {topbar(c["s13_top"], "SLIDE 13  |  LIVE DEMO READINESS & Q&A")}
  <div class="content" style="justify-content:space-between;">
    <div class="slide-head">
      <div class="slide-kicker">{c["s13_kicker"]}</div>
      <div class="slide-title">{c["s13_title"]}</div>
      <div class="slide-sub">{c["s13_sub"]}</div>
    </div>
    <div class="grid-3">{s13_html}</div>
    <div class="card" style="background:linear-gradient(135deg, rgba(6,182,212,0.20), rgba(59,130,246,0.16)); border:1.5px solid rgba(56,189,248,0.65); text-align:center; padding:22px 24px;">
      <div style="font-size:23px; font-weight:900; color:#ffffff; margin-bottom:6px;">{c["s13_cta_t"]}</div>
      <div style="font-size:14px; color:#e0f2fe; font-weight:600;">{c["s13_cta_s"]}</div>
    </div>
  </div>
  {footer(13)}
</section>

</body>
</html>
"""
    return html


def main():
    preview_root = os.path.join(DOS_DIR, "_qa_previews")
    os.makedirs(preview_root, exist_ok=True)

    for lang_key in ["EN", "RU", "AR"]:
        html_path = os.path.join(DOS_DIR, f"Robo_I_Presentation_{lang_key}.html")
        pdf_path = os.path.join(DOS_DIR, f"Robo_I_Presentation_{lang_key}.pdf")
        html_str = build_html(lang_key)

        # Sanity check: ensure zero raw '<10' unescaped sequences exist in HTML!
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
        print(f"[{lang_key}] PDF={os.path.getsize(pdf_path)} bytes, pages={len(doc)}, rect={doc[0].rect.width:.0f}x{doc[0].rect.height:.0f}")

        lang_prev = os.path.join(preview_root, lang_key)
        os.makedirs(lang_prev, exist_ok=True)
        for i in range(len(doc)):
            doc[i].get_pixmap(dpi=105).save(os.path.join(lang_prev, f"slide_{i+1:02d}.png"))


if __name__ == "__main__":
    main()
