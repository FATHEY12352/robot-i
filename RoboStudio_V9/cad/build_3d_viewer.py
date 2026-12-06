"""
Generates a self-contained offline Interactive 3D Engineering Workbench HTML
(d:/projekt/ARM/RoboStudio_V9/cad/stand_and_gripper_3d_viewer.html)
featuring:
  - RoboStudio V14 Symmetric Industrial Parallel Gripper with ALL REAL MOTORS (Servo #6 + Servo #5 + Aluminum Horns + M3 Bolts)
  - LIVE real-time kinematics:
      * Gripper Open/Close slider (2.4 mm <-> 74.4 mm): synchronously rotates 16T Pinion & slides BOTH Carriages + Symmetric Jaws!
      * Servo #5 Wrist Roll slider (-160 deg <-> +160 deg): rotates the entire Gripper + Wrist Cam around Servo #5 axis to verify zero rubbing!
      * Auto-Play continuous animation toggle + 1-click Hide Front Cover (09) to watch gear meshing & dual rails live!
      * Exploded Assembly View + X-Ray mode + Camera Presets (Front/Top/Side/Rear-Wrist Closeup).
  - Overhead 65 cm Camera Stand + SO-101 Base + Servo #1 + Live Overhead Camera Pan/Tilt sliders.
"""

from __future__ import annotations

import base64
import io
import json
import math
from pathlib import Path
from typing import Dict, List

import numpy as np
import trimesh

import generate_overhead_cam_stand as oh
import generate_parallel_gripper_v14 as pg
import generate_wrist_cam_stand as wc

ASSETS_DIR = Path(r"D:\projekt\ARM\V2\assets")
OUT_HTML = Path(__file__).resolve().parent / "stand_and_gripper_3d_viewer.html"


def mesh_to_b64_stl(tm: trimesh.Trimesh) -> str:
    buf = io.BytesIO()
    tm.export(buf, file_type="stl")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def make_bolt_mesh(y0: float, length: float, xz: tuple[float, float], r_shaft: float = 1.5, r_head: float = 2.75, head_len: float = 3.0) -> trimesh.Trimesh:
    shaft = pg.cyl_y(r_shaft, length, y0, xz, segs=16)
    head = pg.cyl_y(r_head, head_len, y0 - head_len, xz, segs=16)
    return pg.to_trimesh(shaft + head)


def main() -> None:
    # === 1. OVERHEAD CAMERA STAND + SO-101 BASE + SERVO #1 ===
    p1 = oh.build_part1_base_foot()
    p2 = oh.build_part2_mast_column()
    p3 = oh.build_part3_top_elbow()
    p4 = oh.build_part4_overhead_boom()
    p5 = oh.build_part5_pan_tilt_head()
    p6 = oh.build_part3_pcb_cradle()

    manifolds, _, base_fit_items, _ = oh.assemble_world_preview(p1, p2, p3, p4, p5, p6)
    elbow_top_z = oh.TOWER_FLOOR_Z + 484.0 + 226.0
    boom_y = oh.MAST_Y + 95.0
    head_y = boom_y + 227.0
    head_z = elbow_top_z - 18.0
    cradle_y = head_y - 4.0
    cradle_z = head_z - 24.0
    pcb_oh = wc.build_pcb_mockup()
    pcb_oh.apply_translation([0.0, 0.0, 6.3])
    pcb_oh.apply_translation([0.0, 17.0, -5.8])
    pcb_oh.apply_transform(trimesh.transformations.rotation_matrix(np.deg2rad(-165.0), [1, 0, 0]))
    pcb_oh.apply_translation([0.0, cradle_y, cradle_z])

    stand_specs: List[Dict] = [
        {"name": "01_Stand_Base_Foot.stl (x1)", "tm": oh.to_trimesh(manifolds["p1_base"]), "color": "#3b6ea5", "explode": [0, 0, -40], "role": "static",
         "note": "القاعدة 210×205×15 مم — بـ 4 فتحات M3x30 + صواميل غاطسة تحت القاعدة (بدون خدش الترابيزة)"},
        {"name": "02_Mast_Column_x2.stl (#1)", "tm": oh.to_trimesh(manifolds["p2_col1"]), "color": "#3ea276", "explode": [0, 0, 50], "role": "static",
         "note": "العمود السفلي — بيدخل 72 مم في برج القاعدة وبيطلع منه لسان تعشيق مباشر صافي 35 مم"},
        {"name": "02_Mast_Column_x2.stl (#2)", "tm": oh.to_trimesh(manifolds["p2_col2"]), "color": "#3794b2", "explode": [0, 0, 140], "role": "static",
         "note": "العمود العلوي — يركب تعشيق مباشر فوق العمود الأول ويطلع بلسان صافي للكوع"},
        {"name": "03_Top_Corner_Elbow.stl (x1)", "tm": oh.to_trimesh(manifolds["p3_elbow"]), "color": "#da9b3a", "explode": [0, 0, 230], "role": "static",
         "note": "الكوع العلوي المقفول 90° — بزاوية داخلية مقفولة بالكامل + لسان تعشيق مباشر للذراع"},
        {"name": "04_Overhead_Boom_Arm.stl (x1)", "tm": oh.to_trimesh(manifolds["p4_boom"]), "color": "#9169c6", "explode": [0, 90, 230], "role": "static",
         "note": "الذراع الأفقية (245 مم) — تعشيق مباشر في الكوع وتحمل رأس توجيه الكاميرا"},
        {"name": "05_Overhead_Pan_Tilt_Head.stl (x1)", "tm": oh.to_trimesh(manifolds["p5_head"]), "color": "#cd5252", "explode": [0, 90, 185], "role": "oh_pan",
         "pivot": [0.0, head_y, head_z], "note": "رأس التوجيه — تقدر تجرب دورانه (Pan) مباشرة من السلايدر!"},
        {"name": "06_Overhead_CamPCB_Cradle.stl (x1)", "tm": oh.to_trimesh(manifolds["p6_cradle"]), "color": "#e6c648", "explode": [0, 90, 140], "role": "oh_tilt",
         "pivot": [0.0, cradle_y, cradle_z], "panPivot": [0.0, head_y, head_z], "note": "حامل بوردة الكاميرا الـ USB — تقدر تجرب ميله (Tilt) من السلايدر!"},
        {"name": "USB Camera PCB + Lens", "tm": pcb_oh, "color": "#2eb872", "explode": [0, 90, 110], "role": "oh_tilt",
         "pivot": [0.0, cradle_y, cradle_z], "panPivot": [0.0, head_y, head_z], "note": "بوردة الكاميرا 54.5×19.15 مم بالعدسة ~65.4 سم فوق الترابيزة"},
    ]
    bolt_meshes = trimesh.util.concatenate([tm for tm, _ in base_fit_items[1:5]])
    stand_specs.append({"name": "4x M3x30mm + Hex Nuts (Arm Bolts)", "tm": bolt_meshes, "color": "#e6af2d", "explode": [0, 0, 45], "role": "static",
                        "note": "4 مسامير M3x30 مم يربطوا قاعدة الـ SO-101 من فوق في 4 صواميل غاطسة تحت القاعدة"})

    so101_stl = ASSETS_DIR / "base_so101_v2.stl"
    if so101_stl.exists():
        rx90 = trimesh.transformations.rotation_matrix(np.deg2rad(90.0), [1, 0, 0])
        rz180 = trimesh.transformations.rotation_matrix(np.deg2rad(180.0), [0, 0, 1])
        so_mat = trimesh.transformations.concatenate_matrices(
            trimesh.transformations.translation_matrix([0.0, oh.SO101_Y_OFF, oh.BASE_T]), rz180, rx90
        )
        m_so = trimesh.load(so101_stl); m_so.apply_scale(1000.0); m_so.apply_transform(so_mat)
        stand_specs.append({"name": "SO-101 Arm Base (Installed)", "tm": m_so, "color": "#64748b", "explode": [0, 25, 35], "role": "static",
                            "note": "قاعدة ذراع الـ SO-101 مربوطة مباشر بالـ 4 مسامير M3x30"})
        # Add real STS3215 Servo #1 installed inside SO-101 Base!
        m_sts1 = trimesh.load(ASSETS_DIR / "sts3215_03a_v1.stl"); m_sts1.apply_scale(1000.0)
        m_sts1.apply_translation([0.0, 52.0, 66.5])
        stand_specs.append({"name": "STS3215 Servo #1 (Base Motor)", "tm": m_sts1, "color": "#262a33", "explode": [0, 25, 75], "role": "static",
                            "note": "موتور القاعدة رقم 1 (STS3215) راكب في مكانه الفعلي جوه قاعدة الـ SO-101"})

    # === 2. V14 SYMMETRIC INDUSTRIAL PARALLEL GRIPPER + BOTH SERVOS (#5 & #6) + HORNS + BOLTS ===
    # Export ALL movable gripper parts at ZERO position (s = 0.0) so JS animates real kinematics from 0..36 mm!
    m_house = pg.to_trimesh(pg.build_part1_housing_v14())
    m_car_l = pg.to_trimesh(pg.build_part2_left_carriage_v14(0.0))
    m_car_r = pg.to_trimesh(pg.build_part3_right_carriage_v14(0.0))
    m_pinion = pg.to_trimesh(pg.build_part4_heavy_pinion_v14())
    m_cam_v14 = pg.to_trimesh(pg.build_part5_cameraplate_v14())
    m_con_v14 = pg.to_trimesh(pg.build_part6_connectorplate_v14())
    m_jaw_l = pg.to_trimesh(pg.build_part7_jaw_finger_left_v14(0.0))
    m_jaw_r = pg.to_trimesh(pg.build_part8_jaw_finger_right_v14(0.0))
    m_cover = pg.to_trimesh(pg.build_part9_front_cover_v14())
    m_cable = pg.to_trimesh(
        pg.box(8.5, 10.0, 7.0, 13.0, 36.9, -7.0) + pg.box(9.0, 5.5, 15.0, 12.8, 41.5, -19.0)
    )

    # Real STS3215 Servo #6 (inside Gripper)
    m_sts6 = trimesh.load(ASSETS_DIR / "sts3215_03a_v1.stl"); m_sts6.apply_scale(1000.0)
    m_sts6.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))
    m_sts6.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    m_sts6.apply_translation([12.5, 17.5, 0.0])

    # Aluminum Round Servo Horns (Ø20 mm x 2.0 mm silver discs on Servo #6 & Servo #5)
    m_horn6 = pg.to_trimesh(pg.cyl_y(10.0, 2.0, -3.7, (0.0, 0.0), segs=36))
    m_horn5 = pg.to_trimesh(pg.cyl_y(10.0, 2.0, 56.5, (0.0, 0.0), segs=36))

    # Wrist Roll/Pitch Arm + Real STS3215 Servo #5 installed inside it (stationary base of Servo #5 axis!)
    home_wrp_rad = np.deg2rad(-52.5)
    m_wrp = trimesh.load(ASSETS_DIR / "wrist_roll_pitch_so101_v2.stl"); m_wrp.apply_scale(1000.0)
    m_wrp.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2.0, [1, 0, 0]))
    m_wrp.apply_translation([0.0, 93.97, 0.0])
    m_wrp.apply_transform(trimesh.transformations.rotation_matrix(home_wrp_rad, [0, 1, 0]))

    m_sts5 = trimesh.load(ASSETS_DIR / "sts3215_03a_v1.stl"); m_sts5.apply_scale(1000.0)
    m_sts5.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))
    m_sts5.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    m_sts5.apply_translation([12.5, 17.5 + 58.8, 0.0])
    m_sts5.apply_transform(trimesh.transformations.rotation_matrix(home_wrp_rad, [0, 1, 0]))

    # Realistic Hardware Bolts (6x Cover M3x16 + 2x Left Jaw M3x16 + 2x Right Jaw M3x16)
    cover_bolts = trimesh.util.concatenate([make_bolt_mesh(-15.2, 16.0, xz) for xz in pg.BRIDGE_BOLTS_XZ])
    jaw_bolts_l = trimesh.util.concatenate([make_bolt_mesh(-26.0, 16.0, (jx, pg.JAW_BOLT_Z)) for jx in pg.JAW_BOLT_XS])
    jaw_bolts_r = trimesh.util.concatenate([make_bolt_mesh(-26.0, 16.0, (-jx, -pg.JAW_BOLT_Z)) for jx in pg.JAW_BOLT_XS])

    # Wrist Camera Stand mounted upright on 05_Cameraplate shelf
    rot_180z = trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1])
    M_base = trimesh.transformations.translation_matrix([0.0, pg.SHELF_CY, pg.SHELF_Z0 + pg.SHELF_THK]) @ rot_180z
    M_riser = M_base @ trimesh.transformations.translation_matrix([-2.5, 14.5, 6.0])
    M_cradle = (
        M_riser
        @ trimesh.transformations.translation_matrix([0.0, 6.5, 26.0])
        @ trimesh.transformations.rotation_matrix(np.deg2rad(-52.0), [1, 0, 0])
        @ trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1])
        @ trimesh.transformations.rotation_matrix(np.pi / 2.0, [1, 0, 0])
        @ trimesh.transformations.translation_matrix([0.0, 17.0, -5.8])
    )
    w1 = trimesh.load(pg.WRIST_CAM_DIR / "01_SO101_Wrist_Base_Plate.stl"); w1.apply_transform(M_base)
    w2 = trimesh.load(pg.WRIST_CAM_DIR / "02_SO101_Pan_Tilt_Riser.stl"); w2.apply_transform(M_riser)
    w3 = trimesh.load(pg.WRIST_CAM_DIR / "03_CamPCB_Tilt_Cradle.stl"); w3.apply_transform(M_cradle)
    pcb_w = wc.build_pcb_mockup(); pcb_w.apply_translation([0.0, 0.0, 6.3]); pcb_w.apply_transform(M_cradle)

    # Kinematic roles for LIVE Three.js animation:
    #   "wrist_base"   -> Stationary Servo #5 + WRP arm
    #   "roll_body"    -> Rotates with Servo #5 Wrist Roll slider (-160..+160 deg)
    #   "roll_pinion"  -> Inside rollGroup + rotates around Y by -stroke / 14.0 rad!
    #   "roll_left"    -> Inside rollGroup + slides along -X by stroke mm!
    #   "roll_right"   -> Inside rollGroup + slides along +X by stroke mm!
    #   "roll_cover"   -> Inside rollGroup + toggleable by 1-click "Hide Cover 09" button!
    gripper_specs: List[Dict] = [
        {"name": "Wrist Roll/Pitch Arm (Stationary Base)", "tm": m_wrp, "color": "#94a3b8", "explode": [0, 118, 0], "role": "wrist_base",
         "note": "معصم الذراع الثابت ببنز الإيقاف — حرّك سلايدر دوران المفصل الخامس عشان تشوف الخلوص 3.34 مم وعدم الاحتكاك!"},
        {"name": "STS3215 Servo #5 (Wrist Roll Motor)", "tm": m_sts5, "color": "#262a33", "explode": [0, 118, 0], "role": "wrist_base",
         "note": "موتور المعصم رقم 5 (STS3215) راكب في مكانه الفعلي جوه المعصم وبيحرك الجريبر كله"},
        {"name": "Aluminum Servo Horn #5 (Ø20 mm)", "tm": m_horn5, "color": "#d1d5db", "explode": [0, 96, 0], "role": "roll_body",
         "note": "الدائرة الألومنيوم (الهورن) لموتور 5 — قاعدة 06 مرفوعة عليها 6.0 مم بالكامل لمنع أي احتكاك!"},
        {"name": "06_Connectorplate_V14_StopCollar.stl", "tm": m_con_v14, "color": "#cd5252", "explode": [0, 78, 0], "role": "roll_body",
         "note": "وصلة Servo #5 بقاعدة مرفوعة 6.0 مم (فراغ هواء 3.34 مم فوق البنز و 5.61 مم فوق الجسم!) + مصد ميكانيكي (<330°)"},
        {"name": "05_Cameraplate_V14_HeavyDuty.stl", "tm": m_cam_v14, "color": "#8c66c6", "explode": [0, 46, 0], "role": "roll_body",
         "note": "لوحة Servo #6 بسمك 1.80 مم تحت الـ 4 مسامير M2 (مناسبة لمسامير السيرفو 7 مم!) + شباك 19.6×20 مم + مخرج كابل سفلي"},
        {"name": "Servo #6 Cable + JST Exit Path", "tm": m_cable, "color": "#e53e3e", "explode": [0, 46, -22], "role": "roll_body",
         "note": "مسار خروج سلك الموتور والفيشة للأسفل بحرية تامة بين 05 و06 بدون أي عصر"},
        {"name": "STS3215 Servo #6 (Gripper Motor)", "tm": m_sts6, "color": "#262a33", "explode": [0, 20, 0], "role": "roll_body",
         "note": "موتور الجريبر رقم 6 (STS3215) راكب بـ 4/4 مسامير M2x7mm من قدام و 4/4 من ورا بنسبة ارتكاز 100%"},
        {"name": "Aluminum Servo Horn #6 (Ø20 mm)", "tm": m_horn6, "color": "#d1d5db", "explode": [0, -14, 0], "role": "roll_pinion",
         "note": "الدائرة الألومنيوم (الهورن) لموتور 6 — مربوطة في الترس الرئيسي 04 وتلف معاه لحظياً"},
        {"name": "01_Main_Housing_V14.stl", "tm": m_house, "color": "#30568a", "explode": [0, -6, 0], "role": "roll_body",
         "note": "جسم الجريبر 114×68 مم: أرضية مسامير M2 سوا واحد 1.80 مم (تقبل مسمار السيرفو 7 مم!) + مجرى خلفي مزدوج 0.20 مم"},
        {"name": "04_Heavy_Pinion_Gear_V14.stl", "tm": m_pinion, "color": "#e1d241", "explode": [0, -26, 0], "role": "roll_pinion",
         "note": "الترس الرئيسي 16 سنة (Module 1.75) — حرّك سلايدر الجريبر وشوف تعشيقه المباشر مع الجريدتين بدون أي تداخل!"},
        {"name": "02_Left_Rack_Carriage_V14.stl", "tm": m_car_l, "color": "#d7872d", "explode": [-14, -44, 0], "role": "roll_left",
         "note": "عربة الجريدة الشمال (87.5 مم) بمجرى قفل مزدوج (0.20 مم) + صامولتين M3 غاطستين من الضهر"},
        {"name": "03_Right_Rack_Carriage_V14.stl", "tm": m_car_r, "color": "#d7a52d", "explode": [14, -44, 0], "role": "roll_right",
         "note": "عربة الجريدة اليمين — نفس القفل المحكوم 0.20 مم فوق/تحت و 0.22 مم قدام/ورا"},
        {"name": "09_Front_Cover_V14.stl", "tm": m_cover, "color": "#3ea5b2", "explode": [0, -68, 0], "role": "roll_cover",
         "note": "الغطاء الأمامي 8 مم مسطح بـ 6 مسامير M3x15-18 ومجرى أمامي محكوم (اضغط زر إخفاء الغطاء لرؤية التروس وهي شغالة!)"},
        {"name": "6x M3x16mm Cover Bolts", "tm": cover_bolts, "color": "#eab308", "explode": [0, -86, 0], "role": "roll_cover",
         "note": "6 مسامير M3×15..18 مم لقفل الغطاء الأمامي 09 في صواميل الجسم 01"},
        {"name": "07_Jaw_Finger_Left_V14.stl", "tm": m_jaw_l, "color": "#2d323a", "explode": [-18, -102, 0], "role": "roll_left",
         "note": "الفك الشمال المتطابق (Z=-9.2..+9.2) — يطبع مسطح على وجه القبض بألياف أفقية متصلة (معامل أمان 11.9×) ويقفل بمسمارين M3"},
        {"name": "08_Jaw_Finger_Right_V14.stl", "tm": m_jaw_r, "color": "#3b424d", "explode": [18, -102, 0], "role": "roll_right",
         "note": "الفك اليمين المتطابق (Z=-9.2..+9.2) — يقفل مع الشمال سوا واحد 100% من فوق ومن تحت بدون أي فرق ارتفاع!"},
        {"name": "2x M3x16mm Left Jaw Bolts", "tm": jaw_bolts_l, "color": "#eab308", "explode": [-18, -124, 0], "role": "roll_left",
         "note": "مسمارين M3×15..20 مم يربطوا الفك الشمال عبر العربة 02 في صامولتين M3 بالضهر (مكشوفين تماماً للمفتاح الألين)"},
        {"name": "2x M3x16mm Right Jaw Bolts", "tm": jaw_bolts_r, "color": "#eab308", "explode": [18, -124, 0], "role": "roll_right",
         "note": "مسمارين M3×15..20 مم يربطوا الفك اليمين عبر العربة 03 في صامولتين M3 بالضهر"},
        {"name": "01_SO101_Wrist_Base_Plate.stl", "tm": w1, "color": "#4ec5e6", "explode": [0, 46, 35], "role": "roll_body",
         "note": "قاعدة حامل كاميرا المعصم (2x M3x10-12)"},
        {"name": "02_SO101_Pan_Tilt_Riser.stl", "tm": w2, "color": "#62d68a", "explode": [0, 46, 68], "role": "roll_body",
         "note": "رقبة توجيه كاميرا المعصم"},
        {"name": "03_CamPCB_Tilt_Cradle.stl", "tm": w3, "color": "#e8cf4f", "explode": [0, 46, 98], "role": "roll_body",
         "note": "حامل بوردة كاميرا المعصم المائلة"},
        {"name": "Wrist USB Camera PCB", "tm": pcb_w, "color": "#2eb872", "explode": [0, 46, 120], "role": "roll_body",
         "note": "بوردة كاميرا المعصم 54.5×19.15 مم موجهة مباشرة على منطقة القبض"},
    ]

    def encode_list(specs: List[Dict]) -> List[Dict]:
        out = []
        for s in specs:
            entry = {
                "name": s["name"],
                "color": s["color"],
                "explode": s["explode"],
                "role": s["role"],
                "note": s["note"],
                "b64": mesh_to_b64_stl(s["tm"]),
            }
            if "pivot" in s:
                entry["pivot"] = s["pivot"]
            if "panPivot" in s:
                entry["panPivot"] = s["panPivot"]
            out.append(entry)
        return out

    payload = {
        "gripper": encode_list(gripper_specs),
        "stand": encode_list(stand_specs),
    }

    three_js = (ASSETS_DIR / "three.min.js").read_text(encoding="utf-8")
    orbit_js = (ASSETS_DIR / "OrbitControls.js").read_text(encoding="utf-8")
    stl_js = (ASSETS_DIR / "STLLoader.js").read_text(encoding="utf-8")

    html = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8"/>
<title>RoboStudio V14 — محاكي التجميع والحركة ثلاثي الأبعاد</title>
<style>
  * {{ box-sizing: border-box; font-family: 'Segoe UI', Tahoma, sans-serif; }}
  body {{ margin: 0; overflow: hidden; background: #141923; color: #eef2f7; display: flex; height: 100vh; }}
  #sidebar {{ width: 370px; background: #18202c; border-left: 1px solid #2d3748; padding: 12px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; }}
  #viewport {{ flex: 1; position: relative; }}
  h2 {{ margin: 0; font-size: 16px; color: #63b3ed; }}
  .tabs {{ display: flex; gap: 6px; }}
  .tab {{ flex: 1; padding: 7px 6px; border: 1px solid #39465c; background: #232c3d; color: #cbd5e0; cursor: pointer; border-radius: 6px; font-weight: 600; font-size: 12px; transition: 0.15s; }}
  .tab:hover {{ background: #2c384f; }}
  .tab.active {{ background: #2b6cb0; color: #fff; border-color: #63b3ed; }}
  .btn-play {{ background: #16a34a; border-color: #4ade80; color: #fff; }}
  .btn-play.playing {{ background: #dc2626; border-color: #f87171; }}
  .btn-sec {{ background: #0f766e; border-color: #2dd4bf; color: #fff; }}
  .ctrl {{ background: #212a3a; padding: 10px; border-radius: 8px; border: 1px solid #323e54; font-size: 12.5px; display: flex; flex-direction: column; gap: 8px; }}
  .slider-row label {{ display: flex; justify-content: space-between; align-items: center; font-weight: 600; }}
  .badge {{ background: #0f172a; color: #fbbf24; padding: 2px 7px; border-radius: 4px; font-size: 11.5px; font-family: monospace; }}
  input[type=range] {{ width: 100%; margin-top: 4px; accent-color: #f0732d; cursor: pointer; }}
  .part-row {{ display: flex; align-items: center; gap: 8px; padding: 5px 6px; border-radius: 5px; cursor: pointer; font-size: 11.5px; border: 1px solid transparent; }}
  .part-row:hover {{ background: #263144; }}
  .part-row.selected {{ border-color: #f6ad55; background: #2c374c; }}
  .swatch {{ width: 13px; height: 13px; border-radius: 3px; flex-shrink: 0; border: 1px solid rgba(255,255,255,0.28); }}
  .part-list {{ display: flex; flex-direction: column; gap: 3px; max-height: 33vh; overflow-y: auto; }}
  #info {{ background: #131c29; border: 1px solid #f0732d; padding: 9px; border-radius: 8px; font-size: 12px; line-height: 1.5; min-height: 62px; }}
  .hint {{ font-size: 11px; color: #94a3b8; }}
  #hud {{ position: absolute; top: 12px; left: 12px; background: rgba(15,23,42,0.86); padding: 8px 12px; border-radius: 7px; font-size: 12px; pointer-events: none; border: 1px solid #334155; }}
</style>
</head>
<body>
<div id="viewport"><div id="hud">اسحب بالماوس للدوران 360° | البكرة للتقريب | كليك يمين للتحريك | جرّب سلايدرات الحركة على اليمين!</div></div>
<div id="sidebar">
  <h2>محاكي التجميع والحركة — RoboStudio V14</h2>
  <div class="tabs">
    <button id="tabGripper" class="tab active" onclick="switchScene('gripper', this)">الجريبر V14 + المواتير</button>
    <button id="tabStand" class="tab" onclick="switchScene('stand', this)">الستاند 65 سم + SO-101</button>
  </div>
  <div class="tabs">
    <button class="tab" onclick="setCamView('iso_top')">منظور أمامي</button>
    <button class="tab" onclick="setCamView('front')">من الوش</button>
    <button class="tab" onclick="setCamView('side')">جنب (فحص الخلوص)</button>
    <button class="tab" onclick="setCamView('top')">من فوق</button>
  </div>

  <!-- LIVE KINEMATICS PANEL FOR GRIPPER -->
  <div id="gripperControls" class="ctrl">
    <div class="slider-row">
      <label><span>🤏 فتح / غلق الجريبر</span><span class="badge" id="gapReadout">2.4 mm (مغلق)</span></label>
      <input id="strokeSlider" type="range" min="0" max="36" step="0.5" value="0" oninput="onKinematicInput()"/>
    </div>
    <div class="slider-row">
      <label><span>🔄 دوران المفصل الخامس (Servo #5)</span><span class="badge" id="rollReadout">0°</span></label>
      <input id="rollSlider" type="range" min="-160" max="160" step="1" value="0" oninput="onKinematicInput()"/>
    </div>
    <div class="tabs">
      <button id="btnAuto" class="tab btn-play" onclick="toggleAutoPlay()">▶ تشغيل حركة تلقائية</button>
      <button id="btnCover" class="tab btn-sec" onclick="toggleCover()">👁️ إخفاء الغطاء 09</button>
    </div>
  </div>

  <!-- LIVE KINEMATICS PANEL FOR STAND -->
  <div id="standControls" class="ctrl" style="display:none;">
    <div class="slider-row">
      <label><span>🎥 ميل الكاميرا العلوية (Tilt)</span><span class="badge" id="ohTiltReadout">0°</span></label>
      <input id="ohTiltSlider" type="range" min="-45" max="45" step="1" value="0" oninput="onStandKinematicInput()"/>
    </div>
    <div class="slider-row">
      <label><span>🔄 دوران رأس الكاميرا (Pan)</span><span class="badge" id="ohPanReadout">0°</span></label>
      <input id="ohPanSlider" type="range" min="-180" max="180" step="1" value="0" oninput="onStandKinematicInput()"/>
    </div>
  </div>

  <div class="ctrl">
    <div class="slider-row">
      <label><span>💥 تفكيك القطع (Exploded View)</span><span class="badge" id="expPct">0%</span></label>
      <input id="expSlider" type="range" min="0" max="100" value="0" oninput="updateTransforms()"/>
    </div>
    <label style="display:flex;align-items:center;gap:6px;cursor:pointer;">
      <input id="xrayChk" type="checkbox" onchange="setXray(this.checked)"/>
      <span>وضع الشفافية (X-Ray) لفحص التداخلات والمسامير</span>
    </label>
  </div>

  <div id="info">اضغط على أي قطعة في القائمة أو الشكل 3D لمعرفة تفاصيلها ومسمارها، أو حرّك السلايدرات فوق لاختبار الحركة المباشرة.</div>
  <div class="part-list" id="partList"></div>
  <div class="hint">يعمل بالكامل بدون إنترنت — كل المواتير (Servo #1, #5, #6) راكبة في مقاساتها الحقيقية.</div>
</div>

<script>{three_js}</script>
<script>{orbit_js}</script>
<script>{stl_js}</script>
<script>
const SCENES = {json.dumps(payload)};
const R_PITCH = {pg.R_PITCH:.4f};

const vp = document.getElementById('viewport');
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xeef2f6);

const camera = new THREE.PerspectiveCamera(42, vp.clientWidth / vp.clientHeight, 1, 5000);
const renderer = new THREE.WebGLRenderer({{ antialias: true }});
renderer.setSize(vp.clientWidth, vp.clientHeight);
renderer.setPixelRatio(window.devicePixelRatio || 1);
vp.appendChild(renderer.domElement);

const controls = new THREE.OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

scene.add(new THREE.AmbientLight(0xffffff, 0.58));
const dir1 = new THREE.DirectionalLight(0xffffff, 0.78); dir1.position.set(400, 800, 600); scene.add(dir1);
const dir2 = new THREE.DirectionalLight(0xdbeafe, 0.48); dir2.position.set(-500, 300, -400); scene.add(dir2);

const worldGroup = new THREE.Group();
worldGroup.rotation.x = -Math.PI / 2; // Maps CAD +Z UP -> Three.js +Y UP
scene.add(worldGroup);

const grid = new THREE.GridHelper(900, 18, 0x94a3b8, 0xcbd5e1);
scene.add(grid);

const loader = new THREE.STLLoader();
let activeMeshes = [];
let rollGroup = null;
let currentKey = 'gripper';
let sceneCenter = new THREE.Vector3();
let sceneSize = 300;
let autoPlaying = false;
let autoPhase = 0;
let coverHidden = false;

function setCamView(mode) {{
  const frontZ = (currentKey === 'stand') ? -1 : 1;
  const s = sceneSize;
  controls.target.copy(sceneCenter);
  camera.up.set(0, 1, 0);
  if (mode === 'top') {{
    camera.position.set(sceneCenter.x, sceneCenter.y + s * 1.15, sceneCenter.z + frontZ * s * 0.12);
  }} else if (mode === 'front') {{
    camera.position.set(sceneCenter.x, sceneCenter.y + s * 0.16, sceneCenter.z + frontZ * s * 1.05);
  }} else if (mode === 'side') {{
    camera.position.set(sceneCenter.x + s * 1.05, sceneCenter.y + s * 0.15, sceneCenter.z);
  }} else {{
    camera.position.set(sceneCenter.x + s * 0.62, sceneCenter.y + s * 0.56, sceneCenter.z + frontZ * s * 0.78);
  }}
  dir1.position.set(camera.position.x + 250, camera.position.y + 450, camera.position.z + 250);
  controls.update();
}}

function b64ToBuf(b64) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes.buffer;
}}

function switchScene(key, btn) {{
  currentKey = key;
  autoPlaying = false;
  updateAutoBtn();
  coverHidden = false;
  document.getElementById('btnCover').textContent = '👁️ إخفاء الغطاء 09';

  document.getElementById('tabGripper').classList.toggle('active', key === 'gripper');
  document.getElementById('tabStand').classList.toggle('active', key === 'stand');
  document.getElementById('gripperControls').style.display = (key === 'gripper') ? 'flex' : 'none';
  document.getElementById('standControls').style.display = (key === 'stand') ? 'flex' : 'none';

  while (worldGroup.children.length) worldGroup.remove(worldGroup.children[0]);
  activeMeshes = [];
  rollGroup = new THREE.Group();
  worldGroup.add(rollGroup);

  const listEl = document.getElementById('partList');
  listEl.innerHTML = '';

  const items = SCENES[key];
  items.forEach((item, idx) => {{
    const geom = loader.parse(b64ToBuf(item.b64));
    const isMetal = item.color === '#d1d5db' || item.color === '#eab308' || item.color === '#e6af2d';
    const mat = new THREE.MeshStandardMaterial({{
      color: new THREE.Color(item.color),
      roughness: isMetal ? 0.25 : 0.44,
      metalness: isMetal ? 0.72 : 0.08,
      transparent: document.getElementById('xrayChk').checked,
      opacity: document.getElementById('xrayChk').checked ? 0.48 : 1.0,
    }});
    const mesh = new THREE.Mesh(geom, mat);
    mesh.userData = {{ idx, item }};
    if (key === 'gripper' && item.role !== 'wrist_base') {{
      rollGroup.add(mesh);
    }} else {{
      worldGroup.add(mesh);
    }}
    activeMeshes.push(mesh);

    const row = document.createElement('div');
    row.className = 'part-row';
    row.innerHTML = `<div class="swatch" style="background:${{item.color}}"></div>
      <div style="flex:1;font-weight:600">${{item.name}}</div>
      <input type="checkbox" checked onclick="event.stopPropagation(); activeMeshes[${{idx}}].visible = this.checked;"/>`;
    row.onclick = () => selectPart(idx, row);
    listEl.appendChild(row);
  }});

  updateTransforms();
  worldGroup.updateMatrixWorld(true);
  const wb = new THREE.Box3().setFromObject(worldGroup);
  sceneCenter = wb.getCenter(new THREE.Vector3());
  sceneSize = wb.getSize(new THREE.Vector3()).length();
  setCamView('iso_top');
  grid.position.y = wb.min.y;
}}

function updateTransforms() {{
  const expVal = parseFloat(document.getElementById('expSlider').value);
  document.getElementById('expPct').textContent = Math.round(expVal) + '%';
  const f = expVal / 100.0;

  if (currentKey === 'gripper') {{
    const stroke = parseFloat(document.getElementById('strokeSlider').value);
    const rollDeg = parseFloat(document.getElementById('rollSlider').value);
    const gapMm = (2.4 + 2.0 * stroke).toFixed(1);
    document.getElementById('gapReadout').textContent = gapMm + ' mm' + (stroke === 0 ? ' (مغلق سوا واحد)' : '');
    document.getElementById('rollReadout').textContent = Math.round(rollDeg) + '°';

    // Rotate entire gripper assembly around Servo #5 axis (CAD Y axis)
    if (rollGroup) {{
      rollGroup.rotation.set(0, THREE.MathUtils.degToRad(rollDeg), 0);
    }}

    const pinionRad = -stroke / R_PITCH; // Exact gear pitch-radius kinematics!
    activeMeshes.forEach(m => {{
      const it = m.userData.item;
      const e = it.explode;
      let tx = e[0] * f, ty = e[1] * f, tz = e[2] * f;
      m.rotation.set(0, 0, 0);
      if (it.role === 'roll_left') {{
        tx -= stroke;
      }} else if (it.role === 'roll_right') {{
        tx += stroke;
      }} else if (it.role === 'roll_pinion') {{
        m.rotation.set(0, pinionRad, 0);
      }}
      m.position.set(tx, ty, tz);
    }});
  }} else {{
    const tiltDeg = parseFloat(document.getElementById('ohTiltSlider').value);
    const panDeg = parseFloat(document.getElementById('ohPanSlider').value);
    document.getElementById('ohTiltReadout').textContent = Math.round(tiltDeg) + '°';
    document.getElementById('ohPanReadout').textContent = Math.round(panDeg) + '°';
    const panRad = THREE.MathUtils.degToRad(panDeg);
    const tiltRad = THREE.MathUtils.degToRad(tiltDeg);

    activeMeshes.forEach(m => {{
      const it = m.userData.item;
      const e = it.explode;
      m.position.set(0, 0, 0);
      m.rotation.set(0, 0, 0);
      m.matrixAutoUpdate = true;
      if (it.role === 'oh_pan' && it.pivot) {{
        const p = new THREE.Vector3(it.pivot[0], it.pivot[1], it.pivot[2]);
        const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), panRad);
        const offset = p.clone().negate().applyQuaternion(q).add(p);
        m.quaternion.copy(q);
        m.position.set(offset.x + e[0] * f, offset.y + e[1] * f, offset.z + e[2] * f);
      }} else if (it.role === 'oh_tilt' && it.pivot && it.panPivot) {{
        const pt = new THREE.Vector3(it.pivot[0], it.pivot[1], it.pivot[2]);
        const pp = new THREE.Vector3(it.panPivot[0], it.panPivot[1], it.panPivot[2]);
        const qTilt = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), tiltRad);
        const qPan = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), panRad);
        const qAll = qPan.clone().multiply(qTilt);
        // Apply tilt around pt, then pan around pp
        const v0 = pt.clone().negate().applyQuaternion(qTilt).add(pt);
        const v1 = v0.clone().sub(pp).applyQuaternion(qPan).add(pp);
        m.quaternion.copy(qAll);
        m.position.set(v1.x + e[0] * f, v1.y + e[1] * f, v1.z + e[2] * f);
      }} else {{
        m.position.set(e[0] * f, e[1] * f, e[2] * f);
      }}
    }});
  }}
}}

function onKinematicInput() {{
  autoPlaying = false;
  updateAutoBtn();
  updateTransforms();
}}

function onStandKinematicInput() {{
  updateTransforms();
}}

function toggleAutoPlay() {{
  autoPlaying = !autoPlaying;
  updateAutoBtn();
}}

function updateAutoBtn() {{
  const btn = document.getElementById('btnAuto');
  btn.classList.toggle('playing', autoPlaying);
  btn.textContent = autoPlaying ? '⏹ إيقاف الحركة' : '▶ تشغيل حركة تلقائية';
}}

function toggleCover() {{
  coverHidden = !coverHidden;
  const rows = document.getElementById('partList').children;
  activeMeshes.forEach((m, i) => {{
    if (m.userData.item.role === 'roll_cover') {{
      m.visible = !coverHidden;
      if (rows[i]) {{
        const chk = rows[i].querySelector('input[type=checkbox]');
        if (chk) chk.checked = !coverHidden;
      }}
    }}
  }});
  document.getElementById('btnCover').textContent = coverHidden ? '👁️ إظهار الغطاء 09' : '👁️ إخفاء الغطاء 09';
}}

function setXray(on) {{
  activeMeshes.forEach(m => {{
    m.material.transparent = on;
    m.material.opacity = on ? 0.45 : 1.0;
    m.material.needsUpdate = true;
  }});
}}

function selectPart(idx, rowEl) {{
  document.querySelectorAll('.part-row').forEach(r => r.classList.remove('selected'));
  if (rowEl) rowEl.classList.add('selected');
  activeMeshes.forEach((m, i) => {{
    m.material.emissive.setHex(i === idx ? 0x3b2a10 : 0x000000);
  }});
  const item = activeMeshes[idx].userData.item;
  document.getElementById('info').innerHTML = `<b style="color:${{item.color}}">${{item.name}}</b><br>${{item.note}}`;
}}

const raycaster = new THREE.Raycaster();
const mouse = new THREE.Vector2();
renderer.domElement.addEventListener('pointerdown', e => {{
  const rect = renderer.domElement.getBoundingClientRect();
  mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
  mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(mouse, camera);
  const visibleMeshes = activeMeshes.filter(m => m.visible);
  const hits = raycaster.intersectObjects(visibleMeshes);
  if (hits.length) {{
    const idx = hits[0].object.userData.idx;
    selectPart(idx, document.getElementById('partList').children[idx]);
  }}
}});

window.addEventListener('resize', () => {{
  camera.aspect = vp.clientWidth / vp.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(vp.clientWidth, vp.clientHeight);
}});

switchScene('gripper', document.getElementById('tabGripper'));
(function animate() {{
  requestAnimationFrame(animate);
  if (autoPlaying && currentKey === 'gripper') {{
    autoPhase += 0.025;
    const stroke = 18.0 * (1.0 - Math.cos(autoPhase));
    const roll = 75.0 * Math.sin(autoPhase * 0.45);
    document.getElementById('strokeSlider').value = stroke.toFixed(1);
    document.getElementById('rollSlider').value = roll.toFixed(0);
    updateTransforms();
  }}
  controls.update();
  renderer.render(scene, camera);
}})();
</script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"[VIEWER OK] Wrote interactive animated 3D HTML ({OUT_HTML.stat().st_size / 1024:.0f} KB) -> {OUT_HTML}")


if __name__ == "__main__":
    main()
