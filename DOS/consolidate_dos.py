# -*- coding: utf-8 -*-
import os
import shutil
from PIL import Image

dos_dir = r'D:\projekt\ARM\DOS'
archive_dir = os.path.join(dos_dir, 'archived_docs')
img_dir = os.path.join(dos_dir, 'images')
os.makedirs(archive_dir, exist_ok=True)

# 1. Convert all 6 images in DOS/images to genuine PNG files
img_names = [
    'robo_i_full_overview',
    'robo_i_exploded_lateral_view',
    'robo_i_joint_encoder_macro',
    'robo_i_dual_arm_workspace',
    'robo_i_studio_software_ui',
    'robo_i_industry_and_education',
]
for name in img_names:
    jpg_p = os.path.join(img_dir, name + '.jpg')
    png_p = os.path.join(img_dir, name + '.png')
    src = jpg_p if os.path.exists(jpg_p) else png_p
    with Image.open(src) as im:
        im.convert('RGB').save(png_p, format='PNG', optimize=True)
    with Image.open(png_p) as check_im:
        print(f'Verified PNG: {name}.png -> format={check_im.format}, size={check_im.size}, bytes={os.path.getsize(png_p)}')

# 2. Archive all key project .md and .txt files into DOS/archived_docs/
docs_to_archive = [
    ('V1_Amazing_Hand.md', r'D:\projekt\ARM\V1 Amazing Hand\V1 Amazing Hand.md'),
    ('V3_README.md', r'D:\projekt\ARM\V3\README.md'),
    ('V3_TRAINING_GUIDE.md', r'D:\projekt\ARM\V3\learning\TRAINING_GUIDE.md'),
    ('V3_README_ISAAC_SIM.md', r'D:\projekt\ARM\V3\simulation\README_ISAAC_SIM.md'),
    ('V4_PROJECT_MAP.md', r'D:\projekt\ARM\v4\PROJECT_MAP.md'),
    ('V4_README.md', r'D:\projekt\ARM\v4\README.md'),
    ('V4_CHANGELOG.md', r'D:\projekt\ARM\v4\docs\CHANGELOG.md'),
    ('V4_GUIDE_AND_FIXES.md', r'D:\projekt\ARM\v4\docs\GUIDE_AND_FIXES.md'),
    ('V4_PLAN.md', r'D:\projekt\ARM\v4\docs\PLAN.md'),
    ('V5_CHANGELOG.md', r'D:\projekt\ARM\v5\docs\CHANGELOG_V5.md'),
    ('V5_USER_MANUAL.md', r'D:\projekt\ARM\v5\docs\V5_USER_MANUAL.md'),
    ('V6_PROJECT_LOG_CHANGELOG.md', r'D:\projekt\ARM\Robo_I_Studio_V6\PROJECT_LOG_CHANGELOG.md'),
    ('V7_PROJECT_LOG_CHANGELOG.md', r'D:\projekt\ARM\Robo_I_Studio_V7\PROJECT_LOG_CHANGELOG.md'),
    ('V7.2_PROJECT_LOG_CHANGELOG.md', r'D:\projekt\ARM\Robo_I_Studio_V7.2\PROJECT_LOG_CHANGELOG.md'),
    ('V7.2_requirements.txt', r'D:\projekt\ARM\Robo_I_Studio_V7.2\requirements.txt'),
    ('SO101_MVP_README.md', r'D:\projekt\ARM\so101_mvp\README.md'),
]

archived_count = 0
for dest_name, src_path in docs_to_archive:
    if os.path.exists(src_path):
        shutil.copy2(src_path, os.path.join(archive_dir, dest_name))
        archived_count += 1
print(f'Archived {archived_count} documentation files into {archive_dir}')

# 3. Rebuild chronological V1 -> V7.2 master PROJECT_BACKUP.md
sections = [
    ('V1 — Genesis & Amazing Hand Foundation', 'v1', r'D:\projekt\ARM\V1 Amazing Hand\V1 Amazing Hand.md'),
    ('V3 — Simulation & Early Learning Pipeline', 'v3', r'D:\projekt\ARM\V3\README.md'),
    ('V4 — Mechatronics, Power Electronics & GUI Foundation', 'v4', r'D:\projekt\ARM\v4\docs\CHANGELOG.md'),
    ('V5 — Dual-Arm Teleoperation & Imitation Learning Integration', 'v5', r'D:\projekt\ARM\v5\docs\CHANGELOG_V5.md'),
    ('V6 — 12-Bit Calibration, AS5600 Magnet Health, EEPROM Limits & Grant Thesis', 'v6', r'D:\projekt\ARM\Robo_I_Studio_V6\PROJECT_LOG_CHANGELOG.md'),
    ('V7 / V7.2 — Robo_I_Studio_V7.2 Flagship Control Center, ESP32 Leader Plugin & Presentation', 'v7', r'D:\projekt\ARM\Robo_I_Studio_V7.2\PROJECT_LOG_CHANGELOG.md'),
]

header = """# 🛡️ PROJECT_BACKUP — Master Chronological Archive (Robo I: V1 → V7.2)
> **Last Updated:** 2026-11-27
> **Active Flagship Release:** `Robo_I_Studio_V7.2`
> **Archive Location:** `D:\\projekt\\ARM\\DOS\\PROJECT_BACKUP.md`

---

## 📋 Table of Contents
1. [V1 — Genesis & Amazing Hand Foundation](#v1)
2. [V3 — Simulation & Early Learning Pipeline](#v3)
3. [V4 — Mechatronics, Power Electronics & GUI Foundation](#v4)
4. [V5 — Dual-Arm Teleoperation & Imitation Learning Integration](#v5)
5. [V6 — 12-Bit Calibration, AS5600 Magnet Health, EEPROM Limits & Grant Thesis](#v6)
6. [V7 / V7.2 — Robo_I_Studio_V7.2 Flagship Control Center, ESP32 Leader Plugin & Presentation](#v7)

---
"""

parts = [header]
for title, anc, path in sections:
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            txt = f.read().strip()
        parts.append(f'\n<a id="{anc}"></a>\n# =====================================================================\n# {title}\n# Source: `{path}`\n# =====================================================================\n\n{txt}\n')

master_content = '\n'.join(parts)
master_path = os.path.join(dos_dir, 'PROJECT_BACKUP.md')
with open(master_path, 'w', encoding='utf-8') as f:
    f.write(master_content)
shutil.copy2(master_path, r'D:\projekt\ARM\Robo_I_Studio_V7.2\PROJECT_BACKUP.md')
print(f'Updated master PROJECT_BACKUP.md ({len(master_content)} chars, {os.path.getsize(master_path)} bytes)')

# 4. Check Arabic fonts available locally
fonts_dir = r'C:\Windows\Fonts'
ar_fonts = [f for f in os.listdir(fonts_dir) if any(k in f.lower() for k in ['segoe', 'cairo', 'tajawal', 'tahoma', 'arial', 'almarai', 'ibm', 'noto'])]
print('Local fonts sample:', sorted(ar_fonts)[:20])
