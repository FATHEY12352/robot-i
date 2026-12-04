import os
import math
import subprocess
import base64
import cv2
import numpy as np
from PIL import Image, ImageDraw

WORK_DIR = r"d:\projekt\ARM\DOS\press_wall_work"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def image_to_data_uri(path: str) -> str:
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def build_robo_i_logo():
    """Generate crisp vector SVG logo for Robo I in MISIS blue/cobalt/cyan harmony."""
    svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 580" width="1800" height="1160">
  <defs>
    <linearGradient id="navyBlue" gradientUnits="userSpaceOnUse" x1="250" y1="360" x2="460" y2="140">
      <stop offset="0%" stop-color="#071A52"/>
      <stop offset="100%" stop-color="#0C329C"/>
    </linearGradient>
    <linearGradient id="cobaltCyan" gradientUnits="userSpaceOnUse" x1="340" y1="120" x2="580" y2="210">
      <stop offset="0%" stop-color="#0541F0"/>
      <stop offset="65%" stop-color="#009BFF"/>
      <stop offset="100%" stop-color="#00D9FF"/>
    </linearGradient>
    <linearGradient id="cyanGlow" gradientUnits="userSpaceOnUse" x1="250" y1="300" x2="660" y2="60">
      <stop offset="0%" stop-color="#008CFF"/>
      <stop offset="100%" stop-color="#19E6FF"/>
    </linearGradient>
    <linearGradient id="iGrad" gradientUnits="userSpaceOnUse" x1="680" y1="378" x2="720" y2="508">
      <stop offset="0%" stop-color="#00D9FF"/>
      <stop offset="50%" stop-color="#0554F2"/>
      <stop offset="100%" stop-color="#072275"/>
    </linearGradient>
  </defs>

  <!-- Sleek geometric kinetic sweep arcs echoing MISIS & Aeris motion language -->
  <path d="M 275 295 C 230 175, 290 64, 415 44 C 515 28, 610 76, 650 160"
        fill="none" stroke="url(#cyanGlow)" stroke-width="14" stroke-linecap="round" opacity="0.28"/>
  <path d="M 250 265 C 218 148, 305 34, 445 24"
        fill="none" stroke="url(#cobaltCyan)" stroke-width="10" stroke-linecap="round" opacity="0.88"/>

  <!-- Base pedestal & rotary turret (deep MISIS navy) -->
  <path d="M 295 340 L 425 340 C 434 340 440 346 440 355 L 440 364 L 280 364 L 280 355 C 280 346 286 340 295 340 Z"
        fill="url(#navyBlue)"/>
  <rect x="312" y="302" width="96" height="32" rx="10" fill="url(#navyBlue)"/>
  <!-- Shoulder vertical link -->
  <path d="M 332 310 L 318 172 C 316 152 331 136 352 136 L 366 136 C 387 136 401 153 397 174 L 378 310 Z"
        fill="url(#navyBlue)"/>
  <!-- Open cutout slot inside vertical shoulder link (echoes real Robo I arm) -->
  <path d="M 347 268 L 341 196 C 340 187 347 181 356 181 C 365 181 371 188 370 197 L 362 268 Z"
        fill="#FFFFFF"/>

  <!-- Forearm link (vibrant MISIS cobalt-to-cyan blue gradient) -->
  <path d="M 348 146 L 520 96 C 540 90 560 102 564 122 C 567 140 555 158 536 163 L 364 196 Z"
        fill="url(#cobaltCyan)"/>
  <!-- Open geometric link cutout inside forearm -->
  <path d="M 412 145 L 498 120 C 506 118 513 123 514 131 C 515 138 510 145 502 147 L 417 166 Z"
        fill="#FFFFFF"/>

  <!-- Joint precision circles (shoulder + elbow) -->
  <circle cx="358" cy="166" r="30" fill="#FFFFFF"/>
  <circle cx="358" cy="166" r="22" fill="url(#navyBlue)"/>
  <circle cx="358" cy="166" r="8" fill="#00D9FF"/>

  <circle cx="536" cy="130" r="24" fill="#FFFFFF"/>
  <circle cx="536" cy="130" r="17" fill="#0541F0"/>
  <circle cx="536" cy="130" r="6" fill="#FFFFFF"/>

  <!-- Forearm pitch link -->
  <path d="M 538 148 L 598 212 L 575 230 L 518 162 Z" fill="url(#navyBlue)"/>
  <!-- Wrist AI vision sensor module on top -->
  <rect x="574" y="160" width="50" height="26" rx="11" transform="rotate(28 599 173)" fill="url(#navyBlue)"/>
  <circle cx="607" cy="177" r="6.5" fill="#00E5FF"/>
  <!-- Cyan vision beam subtle cone toward cube -->
  <polygon points="614,184 662,242 604,258" fill="#00D9FF" opacity="0.22"/>

  <!-- Crisp 2-finger precision gripper -->
  <path d="M 578 216 L 560 272 C 558 280 566 287 574 281 L 596 234 Z" fill="#0541F0"/>
  <path d="M 594 208 L 648 234 C 656 238 654 249 645 250 L 590 229 Z" fill="#0541F0"/>

  <!-- Isometric cyber target cube below gripper -->
  <g transform="translate(612, 280)">
    <polygon points="0,-24 26,-11 0,2 -26,-11" fill="#33EAFF"/>
    <polygon points="-26,-11 0,2 0,30 -26,17" fill="#0558FA"/>
    <polygon points="0,2 26,-11 26,17 0,30" fill="#0A2885"/>
  </g>

  <!-- Crisp bold geometric sans wordmark reading unequivocally: "Robo I" -->
  <g transform="translate(0, 6)">
    <!-- R (y=386..508, cap height 122px) -->
    <path d="M 186 508 L 186 386 L 244 386 C 274 386 292 401 292 425 C 292 444 281 456 263 461 L 296 508 L 264 508 L 234 464 L 214 464 L 214 508 Z
             M 214 441 L 242 441 C 256 441 263 435 263 425 C 263 415 256 409 242 409 L 214 409 Z"
          fill="#071A52"/>
    <!-- o -->
    <path d="M 350 511 C 318 511 297 491 297 462 C 297 433 318 414 350 414 C 382 414 403 433 403 462 C 403 491 382 511 350 511 Z
             M 350 488 C 366 488 376 477 376 462 C 376 447 366 436 350 436 C 334 436 324 447 324 462 C 324 477 334 488 350 488 Z"
          fill="#071A52"/>
    <!-- b -->
    <path d="M 418 508 L 418 380 L 445 380 L 445 426 C 453 418 464 414 477 414 C 504 414 523 434 523 462 C 523 491 504 511 476 511 C 462 511 451 506 444 497 L 444 508 Z
             M 470 488 C 486 488 496 477 496 462 C 496 447 486 436 470 436 C 454 436 444 447 444 462 C 444 477 454 488 470 488 Z"
          fill="#071A52"/>
    <!-- o -->
    <path d="M 584 511 C 552 511 531 491 531 462 C 531 433 552 414 584 414 C 616 414 637 433 637 462 C 637 491 616 511 584 511 Z
             M 584 488 C 600 488 610 477 610 462 C 610 447 600 436 584 436 C 568 436 558 447 558 462 C 558 477 568 488 584 488 Z"
          fill="#071A52"/>

    <!-- Bold Capital "I" (same cap height 386..508 as "R", with sleek MISIS horizontal cap accents & cyan chamfer!) -->
    <path d="M 668 386 L 728 386 L 728 408 L 712 408 L 712 486 L 728 486 L 728 508 L 668 508 L 668 486 L 684 486 L 684 408 L 668 408 Z"
          fill="url(#iGrad)"/>
  </g>
</svg>
"""
    svg_path = os.path.join(WORK_DIR, "robo_i_logo_new.svg")
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)

    html_path = os.path.join(WORK_DIR, "_render_logo.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>html,body{{margin:0;padding:0;background:transparent;width:1800px;height:1160px;overflow:hidden;}}</style>
</head><body>{svg}</body></html>""")

    raw_png = os.path.join(WORK_DIR, "robo_i_logo_new_raw.png")
    subprocess.run([
        CHROME_EXE, "--headless=new", "--disable-gpu",
        "--default-background-color=00000000",
        "--window-size=1800,1160", f"--screenshot={raw_png}", html_path
    ], check=True)

    # Trim transparent margins evenly with clean 6% padding
    im = Image.open(raw_png).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        cropped = im.crop(bbox)
        cw, ch = cropped.size
        pad_x, pad_y = int(cw * 0.08), int(ch * 0.08)
        canvas = Image.new("RGBA", (cw + 2 * pad_x, ch + 2 * pad_y), (255, 255, 255, 0))
        canvas.alpha_composite(cropped, (pad_x, pad_y))
        out_transp = os.path.join(WORK_DIR, "robo_i_logo_new.png")
        canvas.save(out_transp)
        # Save white bg version for preview check
        white_bg = Image.new("RGBA", canvas.size, (255, 255, 255, 255))
        white_bg.alpha_composite(canvas)
        white_bg.convert("RGB").save(os.path.join(WORK_DIR, "robo_i_logo_new_preview.png"))
        print("Saved new Robo I logo:", out_transp, canvas.size)


def build_embedded_chip_icon():
    """Render 4th Scientific Basis icon matching s15_model gradient cyan style."""
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="512" height="512">
  <defs>
    <linearGradient id="iconGrad" gradientUnits="userSpaceOnUse" x1="36" y1="220" x2="220" y2="36">
      <stop offset="0%" stop-color="#0541F0"/>
      <stop offset="55%" stop-color="#009CFF"/>
      <stop offset="100%" stop-color="#00EEFF"/>
    </linearGradient>
  </defs>
  <g fill="none" stroke="url(#iconGrad)" stroke-width="12" stroke-linecap="round" stroke-linejoin="round">
    <!-- Outer package -->
    <rect x="64" y="64" width="128" height="128" rx="18"/>
    <!-- Inner die -->
    <rect x="96" y="96" width="64" height="64" rx="8"/>
    <!-- Pins top/bottom/left/right -->
    <line x1="94" y1="36" x2="94" y2="64"/>
    <line x1="128" y1="36" x2="128" y2="64"/>
    <line x1="162" y1="36" x2="162" y2="64"/>
    <line x1="94" y1="192" x2="94" y2="220"/>
    <line x1="128" y1="192" x2="128" y2="220"/>
    <line x1="162" y1="192" x2="162" y2="220"/>
    <line x1="36" y1="94" x2="64" y2="94"/>
    <line x1="36" y1="128" x2="64" y2="128"/>
    <line x1="36" y1="162" x2="64" y2="162"/>
    <line x1="192" y1="94" x2="220" y2="94"/>
    <line x1="192" y1="128" x2="220" y2="128"/>
    <line x1="192" y1="162" x2="220" y2="162"/>
    <!-- Core traces -->
    <line x1="112" y1="66" x2="112" y2="96"/>
    <line x1="144" y1="160" x2="144" y2="190"/>
    <circle cx="128" cy="128" r="10" fill="url(#iconGrad)" stroke="none"/>
  </g>
</svg>"""
    html_path = os.path.join(WORK_DIR, "_render_icon.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>html,body{{margin:0;padding:0;background:transparent;width:512px;height:512px;overflow:hidden;}}</style>
</head><body>{svg}</body></html>""")
    out_icon = os.path.join(WORK_DIR, "embedded_chip_icon.png")
    subprocess.run([
        CHROME_EXE, "--headless=new", "--disable-gpu",
        "--default-background-color=00000000",
        "--window-size=512,512", f"--screenshot={out_icon}", html_path
    ], check=True)
    im = Image.open(out_icon).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
        im.save(out_icon)
    print("Saved transparent chip icon:", out_icon, im.size)


def refine_arm_cutout_fade_left():
    """Soften clipped left extrusion bar end on robo_i_cutout_v2 cleanly."""
    im = Image.open(os.path.join(WORK_DIR, "robo_i_cutout_v2.png")).convert("RGBA")
    arr = np.array(im)
    # Soft fade x=0..65 in lower base region y > 600 where mounting extrusion bar ends at photo edge
    ah, aw = arr.shape[:2]
    for x in range(70):
        fade = min(1.0, max(0.0, (x - 12) / 58.0))
        arr[620:, x, 3] = (arr[620:, x, 3].astype(np.float32) * fade).astype(np.uint8)
    out = os.path.join(WORK_DIR, "robo_i_cutout_v3.png")
    Image.fromarray(arr).save(out)
    return out


def build_hero_artwork():
    """Compose 3072x1912 transparent MISIS-styled hero graphic featuring authentic Robo I + Aeris."""
    arm_path = refine_arm_cutout_fade_left()
    aeris_path = os.path.join(WORK_DIR, "aeris_cutout_v3.png")
    arm_uri = image_to_data_uri(arm_path)
    aeris_uri = image_to_data_uri(aeris_path)

    W, H = 3072, 1912

    # Build Canvas particle wave + HUD + Authentic 3D renders inside HTML5 page
    # Trapezoid linear boundaries matching MISIS template slide 2/3 cleanly:
    # Top edge: x=0 -> y=0.278*H (531), x=W -> y=0.012*H (23) -- crisp MISIS diagonal!
    # Plus top cobalt stripe edge above it (thickness ~36px slanted) like official slide 2!
    # Bottom edge: x=0 -> y=0.665*H (1271), x=W -> y=0.988*H (1889)
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
  html, body {{
    margin: 0; padding: 0; width: {W}px; height: {H}px; overflow: hidden;
    background: transparent;
    font-family: 'Segoe UI', Arial, sans-serif;
  }}
  #stage {{
    position: relative;
    width: {W}px;
    height: {H}px;
    overflow: hidden;
  }}
  /* Clipped main cyber-blue MISIS trapezoid canvas */
  #wedge {{
    position: absolute;
    inset: 0;
    clip-path: polygon(0% 27.6%, 100% 1.2%, 100% 98.8%, 0% 66.5%);
    background:
      radial-gradient(ellipse 58% 66% at 54% 48%, rgba(18, 128, 255, 0.72) 0%, rgba(7, 68, 200, 0.55) 42%, rgba(3, 25, 92, 0.96) 100%),
      linear-gradient(125deg, #021244 0%, #042E94 52%, #055CE6 100%);
  }}
  /* Top bright cobalt ribbon border matching official MISIS slide 2 / colleague template */
  #top-accent {{
    position: absolute;
    inset: 0;
    clip-path: polygon(0% 26.7%, 100% 0.0%, 100% 1.4%, 0% 27.6%);
    background: linear-gradient(90deg, #0642E8 0%, #0A84FF 60%, #19C8FF 100%);
  }}
  /* Subtle perspective floor glow anchored right at y=1090..1210 where BOTH devices sit */
  #floor-glow {{
    position: absolute;
    left: 24%; top: 50%; width: 76%; height: 48%;
    background: radial-gradient(ellipse 68% 42% at 52% 42%, rgba(0, 210, 255, 0.28) 0%, rgba(12, 92, 235, 0.14) 52%, transparent 78%);
    pointer-events: none;
  }}
  canvas#fx {{
    position: absolute; inset: 0; width: {W}px; height: {H}px;
  }}
  /* Translucent cyan-glass HUD panels (MISIS slide 2 motif) */
  .hud-card {{
    position: absolute;
    background: linear-gradient(155deg, rgba(16, 115, 245, 0.30) 0%, rgba(6, 42, 130, 0.42) 100%);
    border: 2.5px solid rgba(90, 224, 255, 0.52);
    border-radius: 22px;
    box-shadow: 0 12px 36px rgba(2, 14, 62, 0.45), inset 0 0 28px rgba(0, 225, 255, 0.14);
    backdrop-filter: blur(8px);
  }}
  /* Left-top HUD: 3-Camera Multi-View Schematic */
  #hud-cams {{
    left: 145px; top: 530px; width: 690px; height: 325px;
    padding: 20px 24px; box-sizing: border-box;
  }}
  /* Left-bottom-1 HUD: Target Cube Localization */
  #hud-cube {{
    left: 145px; top: 890px; width: 325px; height: 300px;
  }}
  /* Left-bottom-2 HUD: 40Hz ACT Policy Telemetry Bars & Sine */
  #hud-wave {{
    left: 505px; top: 890px; width: 330px; height: 300px;
  }}

  /* Hardware shadows & luminous contact rings EXACTLY calibrated to base/cube/Aeris pixel bounds! */
  /* Arm at L=910, T=285, W=1090 (H=933): base bottom at cx=1105, cy=1076; cube base at cx=1860, cy=1122 */
  #arm-shadow {{
    position: absolute;
    left: 905px; top: 1015px; width: 410px; height: 120px;
    background: radial-gradient(ellipse at center, rgba(1, 10, 42, 0.78) 0%, rgba(1, 10, 42, 0.0) 72%);
  }}
  #cube-glow {{
    position: absolute;
    left: 1715px; top: 1055px; width: 290px; height: 130px;
    background: radial-gradient(ellipse at center, rgba(25, 232, 255, 0.65) 0%, rgba(5, 115, 255, 0.22) 48%, transparent 74%);
  }}
  /* Aeris at L=1895, T=735, W=990 (H=557): device bottom at cx=2375, cy=1195 */
  #aeris-shadow {{
    position: absolute;
    left: 1965px; top: 1110px; width: 810px; height: 165px;
    background: radial-gradient(ellipse at center, rgba(1, 10, 42, 0.80) 0%, rgba(1, 10, 42, 0.0) 72%);
  }}

  /* Real Hardware Renders */
  #robo-i-arm {{
    position: absolute;
    left: 910px;
    top: 285px;
    width: 1090px;
    height: auto;
    filter: drop-shadow(0 0 24px rgba(35, 218, 255, 0.42)) contrast(1.08) brightness(1.14) saturate(1.12);
  }}
  #aeris-dev {{
    position: absolute;
    left: 1895px;
    top: 735px;
    width: 990px;
    height: auto;
    filter: drop-shadow(0 0 26px rgba(0, 210, 255, 0.36)) contrast(1.06) brightness(1.05);
  }}

  /* Overlay SVG for vision beam, wireframe cube cage, telemetry spline from Aeris to Robo I, and bottom-right MISIS swoosh */
  #overlay-svg {{
    position: absolute; inset: 0; width: {W}px; height: {H}px; pointer-events: none;
  }}
</style>
</head>
<body>
<div id="stage">
  <div id="top-accent"></div>
  <div id="wedge">
    <div id="floor-glow"></div>
    <canvas id="fx" width="{W}" height="{H}"></canvas>

    <!-- Floating Translucent MISIS HUD Panels -->
    <div id="hud-cams" class="hud-card">
      <svg viewBox="0 0 640 280" width="100%" height="100%">
        <text x="8" y="26" fill="#8EEBFF" font-size="22" font-weight="600" letter-spacing="2">ROBO_I STUDIO • MULTI-CAM SYNC</text>
        <!-- 3 synchronized camera view frames -->
        <g stroke="#4BD8FF" stroke-width="2" fill="rgba(5,32,96,0.45)">
          <rect x="8" y="46" width="194" height="218" rx="12"/>
          <rect x="223" y="46" width="194" height="218" rx="12"/>
          <rect x="438" y="46" width="194" height="218" rx="12"/>
        </g>
        <!-- CAM 1: Stylized schematic robot profile -->
        <polyline points="55,215 95,120 155,158 178,195" fill="none" stroke="#36E2FF" stroke-width="3.5" stroke-linecap="round"/>
        <circle cx="95" cy="120" r="7" fill="#36E2FF"/><circle cx="155" cy="158" r="6" fill="#36E2FF"/>
        <rect x="150" y="202" width="24" height="24" fill="none" stroke="#8CF2FF" stroke-width="2"/>
        <text x="24" y="80" fill="#B2F3FF" font-size="18" font-weight="600">FRONT</text>

        <!-- CAM 2: Top-down crosshair workspace -->
        <circle cx="320" cy="158" r="56" fill="none" stroke="#36E2FF" stroke-width="1.8" stroke-dasharray="6 5"/>
        <line x1="252" y1="158" x2="388" y2="158" stroke="#36E2FF" stroke-width="1.5" opacity="0.6"/>
        <line x1="320" y1="90" x2="320" y2="226" stroke="#36E2FF" stroke-width="1.5" opacity="0.6"/>
        <rect x="330" y="138" width="24" height="24" rx="3" fill="#1AD6FF" fill-opacity="0.45" stroke="#8CF2FF" stroke-width="2"/>
        <text x="239" y="80" fill="#B2F3FF" font-size="18" font-weight="600">TOP</text>

        <!-- CAM 3: Wrist target detection bounding box -->
        <g stroke="#00EEFF" stroke-width="3" fill="none">
          <path d="M 488 125 L 488 108 L 505 108"/><path d="M 565 108 L 582 108 L 582 125"/>
          <path d="M 488 195 L 488 212 L 505 212"/><path d="M 565 212 L 582 212 L 582 195"/>
        </g>
        <polygon points="535,126 566,142 566,178 535,194 504,178 504,142" fill="rgba(0,225,255,0.28)" stroke="#9DF6FF" stroke-width="2.2"/>
        <text x="454" y="80" fill="#B2F3FF" font-size="18" font-weight="600">WRIST</text>
      </svg>
    </div>

    <div id="hud-cube" class="hud-card">
      <svg viewBox="0 0 320 300" width="100%" height="100%">
        <text x="24" y="42" fill="#8EEBFF" font-size="21" font-weight="600">TARGET POSE</text>
        <!-- Isometric wireframe voxel blocks echoing slide2_hero.png -->
        <g transform="translate(160, 165)" stroke="#70EEFF" stroke-width="2.5" fill="rgba(25,205,255,0.14)">
          <polygon points="0,-68 62,-34 0,0 -62,-34"/>
          <polygon points="-62,-34 0,0 0,68 -62,34"/>
          <polygon points="0,0 62,-34 62,34 0,68"/>
          <line x1="0" y1="0" x2="0" y2="-68" stroke-dasharray="5 5" opacity="0.5"/>
          <circle cx="0" cy="0" r="8" fill="#00F0FF" stroke="none"/>
        </g>
      </svg>
    </div>

    <div id="hud-wave" class="hud-card">
      <svg viewBox="0 0 330 300" width="100%" height="100%">
        <text x="24" y="42" fill="#8EEBFF" font-size="21" font-weight="600">ACT POLICY</text>
        <!-- Bar chart + trajectory curve matching MISIS style -->
        <g fill="url(#barG)">
          <defs>
            <linearGradient id="barG" x1="0" y1="1" x2="0" y2="0">
              <stop offset="0%" stop-color="#0C7BFF"/>
              <stop offset="100%" stop-color="#3BF0FF"/>
            </linearGradient>
          </defs>
          <rect x="34" y="196" width="32" height="58" rx="6" opacity="0.55"/>
          <rect x="78" y="168" width="32" height="86" rx="6" opacity="0.68"/>
          <rect x="122" y="138" width="32" height="116" rx="6" opacity="0.80"/>
          <rect x="166" y="112" width="32" height="142" rx="6" opacity="0.90"/>
          <rect x="210" y="92"  width="32" height="162" rx="6" opacity="0.96"/>
          <rect x="254" y="72"  width="32" height="182" rx="6"/>
        </g>
        <path d="M 32 175 C 95 160, 145 96, 205 112 C 245 122, 275 84, 295 72"
              fill="none" stroke="#B0F8FF" stroke-width="4" stroke-linecap="round"/>
      </svg>
    </div>

    <div id="arm-shadow"></div>
    <div id="cube-glow"></div>
    <div id="aeris-shadow"></div>

    <!-- Authentic Robo I + Wrist Camera + Blue Cube -->
    <img id="robo-i-arm" src="{arm_uri}"/>

    <!-- Authentic Aeris Unit -->
    <img id="aeris-dev" src="{aeris_uri}"/>

    <!-- Holographic Reticles, Vision Beam & Closed-Loop Telemetry Link inside Trapezoid -->
    <svg id="overlay-svg" viewBox="0 0 {W} {H}">
      <defs>
        <linearGradient id="beamG" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stop-color="#4CF4FF" stop-opacity="0.55"/>
          <stop offset="100%" stop-color="#00D9FF" stop-opacity="0.06"/>
        </linearGradient>
        <linearGradient id="linkG" x1="100%" y1="50%" x2="0%" y2="50%">
          <stop offset="0%" stop-color="#3CF5FF"/>
          <stop offset="50%" stop-color="#00B8FF"/>
          <stop offset="100%" stop-color="#3CF5FF"/>
        </linearGradient>
        <linearGradient id="swooshG" x1="0%" y1="100%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#0541F0"/>
          <stop offset="50%" stop-color="#00AEFF"/>
          <stop offset="100%" stop-color="#4DF2FF"/>
        </linearGradient>
      </defs>

      <!-- Holographic pedestal rings beneath Robo I real base (cx=1105, cy=1076) -->
      <g transform="translate(1105, 1076)" fill="none">
        <ellipse cx="0" cy="0" rx="220" ry="48" stroke="#1BE0FF" stroke-width="2.5" opacity="0.62"/>
        <ellipse cx="0" cy="0" rx="170" ry="34" stroke="#5BF0FF" stroke-width="2" stroke-dasharray="14 10" opacity="0.80"/>
      </g>

      <!-- Vision camera frustum scan cone right from wrist camera lens (1880, 775) down onto blue cube (1765..1945, 1118) -->
      <polygon points="1882,782 1775,1105 1938,1122" fill="url(#beamG)"/>
      <line x1="1882" y1="782" x2="1860" y2="1085" stroke="#9DF9FF" stroke-width="2.2" stroke-dasharray="8 8" opacity="0.72"/>

      <!-- Floor target lock reticle directly under the real blue cube (cx=1860, cy=1122) -->
      <g transform="translate(1860, 1122)" fill="none">
        <ellipse cx="0" cy="0" rx="115" ry="34" stroke="#3CF2FF" stroke-width="2.8" opacity="0.90"/>
        <ellipse cx="0" cy="0" rx="78" ry="22" stroke="#9DF9FF" stroke-width="2" stroke-dasharray="8 6" opacity="0.82"/>
      </g>

      <!-- Subtle technical protractor arc behind Robo I shoulder joint (cx=1230, cy=455) -->
      <circle cx="1235" cy="455" r="128" fill="none" stroke="#45E2FF" stroke-width="2" stroke-dasharray="10 14" opacity="0.48"/>

      <!-- Glowing closed-loop telemetry link sweeping smoothly from Aeris underside (2165, 1185) around foreground to Robo I base (1235, 1096) -->
      <path d="M 2165 1185 C 1940 1335, 1485 1305, 1235 1096"
            fill="none" stroke="url(#linkG)" stroke-width="4.5" stroke-dasharray="16 10" opacity="0.90"/>
      <circle cx="2165" cy="1185" r="9" fill="#47F3FF"/>
      <circle cx="1235" cy="1096" r="10" fill="#47F3FF"/>

      <!-- Aeris holographic turntable base ring directly beneath Aeris (cx=2375, cy=1188) -->
      <g transform="translate(2375, 1188)" fill="none">
        <ellipse cx="0" cy="0" rx="365" ry="70" stroke="#1CE2FF" stroke-width="2.5" opacity="0.52"/>
        <ellipse cx="0" cy="0" rx="300" ry="52" stroke="#62F2FF" stroke-width="2" stroke-dasharray="12 12" opacity="0.68"/>
      </g>

      <!-- Official MISIS bottom-right signature cyan curved ribbon overlay (stays cleanly lower-right corner) -->
      <path d="M 2445 1912 C 2540 1625, 2750 1445, 3072 1385 L 3072 1540 C 2835 1595, 2680 1720, 2600 1912 Z"
            fill="url(#swooshG)" opacity="0.95"/>
    </svg>
  </div>
</div>

<script>
const cvs = document.getElementById('fx');
const ctx = cvs.getContext('2d');
const W = {W}, H = {H};

// 1. Subtle architectural cyber grid on perspective horizon & upper sky
ctx.strokeStyle = 'rgba(72, 198, 255, 0.11)';
ctx.lineWidth = 1.6;
for (let x = 0; x <= W; x += 96) {{
  ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
}}
for (let y = 0; y <= H; y += 96) {{
  ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
}}

// Perspective floor grid lines converging on table/lab stage plane (y = 990..1900)
ctx.strokeStyle = 'rgba(55, 215, 255, 0.18)';
ctx.lineWidth = 2;
const vy = 760, vx = W * 0.56;
for (let gx = -1200; gx <= W + 1400; gx += 180) {{
  ctx.beginPath();
  ctx.moveTo(vx + (gx - vx) * 0.25, 980);
  ctx.lineTo(gx, H);
  ctx.stroke();
}}
for (let gy of [1005, 1060, 1125, 1205, 1300, 1415, 1555, 1730]) {{
  ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke();
}}

// 2. Signature MISIS flowing glowing dot-mesh wave behind hardware (dense smooth horizontal pitch!)
const waves = 20;
const cols = 320;
for (let row = 0; row < waves; row++) {{
  const v = row / (waves - 1);
  for (let col = 0; col <= cols; col++) {{
    const u = col / cols;
    const x = u * W;
    const ph = u * Math.PI * 3.1 + v * 1.4;
    const amp = 115 * Math.sin(u * Math.PI * 0.85 + 0.3) + 60;
    const y = 850 + Math.sin(ph) * amp + (v - 0.5) * 300 + Math.cos(u * 6.2 - v * 2.1) * 38;
    const edgeFade = Math.sin(v * Math.PI) * 0.72 + 0.14;
    const rad = 1.35 + 1.55 * Math.sin(u * Math.PI) * Math.sin(v * Math.PI);
    ctx.fillStyle = `rgba(${{Math.round(45 + 115*Math.sin(v*Math.PI))}}, 230, 255, ${{(0.44 * edgeFade).toFixed(3)}})`;
    ctx.beginPath();
    ctx.arc(x, y, rad, 0, Math.PI * 2);
    ctx.fill();
  }}
}}

// 3. Subtle PCB circuit accent traces on far right upper sky
ctx.strokeStyle = 'rgba(70, 220, 255, 0.24)';
ctx.lineWidth = 2.5;
const traces = [
  [[2450, 320], [2620, 320], [2680, 260], [2940, 260]],
  [[2500, 390], [2710, 390], [2770, 450], [2980, 450]],
  [[2580, 520], [2740, 520], [2810, 590], [3010, 590]],
  [[880, 390], [990, 390], [1040, 340], [1160, 340]]
];
for (const tr of traces) {{
  ctx.beginPath();
  ctx.moveTo(tr[0][0], tr[0][1]);
  for (let i = 1; i < tr.length; i++) ctx.lineTo(tr[i][0], tr[i][1]);
  ctx.stroke();
  ctx.fillStyle = 'rgba(110, 240, 255, 0.55)';
  ctx.beginPath(); ctx.arc(tr[0][0], tr[0][1], 5, 0, Math.PI*2); ctx.fill();
}}
</script>
</body></html>"""

    html_path = os.path.join(WORK_DIR, "_render_hero.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    raw_hero = os.path.join(WORK_DIR, "hero_robo_i_aeris_v1.png")
    subprocess.run([
        CHROME_EXE, "--headless=new", "--disable-gpu",
        "--default-background-color=00000000",
        f"--window-size={W},{H}", f"--screenshot={raw_hero}", html_path
    ], check=True)
    im = Image.open(raw_hero).convert("RGBA")
    print("Saved Hero RGBA:", raw_hero, im.size, "top-left corner alpha:", im.getpixel((0, 0)))

    # Save white-bg preview for crystal clear visual verification
    prev = Image.new("RGBA", im.size, (255, 255, 255, 255))
    prev.alpha_composite(im)
    prev.convert("RGB").save(os.path.join(WORK_DIR, "hero_robo_i_aeris_v1_preview.png"))


if __name__ == "__main__":
    build_robo_i_logo()
    build_embedded_chip_icon()
    build_hero_artwork()
