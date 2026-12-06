"""
Generates a self-contained offline Interactive 3D Assembly Explorer HTML
(d:/projekt/ARM/RoboStudio_V9/cad/stand_and_gripper_3d_viewer.html)
using local Three.js + OrbitControls + STLLoader with zero server or internet required.
"""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path
from typing import Dict, List, Tuple

import math
import numpy as np
import trimesh

import generate_overhead_cam_stand as oh
import generate_parallel_gripper_v13 as pg
import generate_wrist_cam_stand as wc

ASSETS_DIR = Path(r"D:\projekt\ARM\V2\assets")
OUT_HTML = Path(__file__).resolve().parent / "stand_and_gripper_3d_viewer.html"


def mesh_to_b64_stl(tm: trimesh.Trimesh) -> str:
    buf = io.BytesIO()
    tm.export(buf, file_type="stl")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main() -> None:
    # 1. Build & assemble Overhead Stand parts cleanly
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

    stand_specs = [
        ("01_Stand_Base_Foot.stl (x1)", oh.to_trimesh(manifolds["p1_base"]), "#3b6ea5", [0, 0, -40], "القاعدة 210×205×15 مم — بدون تعديل عن المقاس السابق، بـ 4 فتحات M3x30 + صواميل غاطسة تحت القاعدة (بدون خدش الترابيزة)"),
        ("02_Mast_Column_x2.stl (#1)", oh.to_trimesh(manifolds["p2_col1"]), "#3ea276", [0, 0, 50], "العمود السفلي (242 مم) — بيدخل 72 مم في برج القاعدة وبيطلع منه لسان تعشيق مباشر صافي 35 مم (بدون موصلات وبدون حروف زائدة)"),
        ("02_Mast_Column_x2.stl (#2)", oh.to_trimesh(manifolds["p2_col2"]), "#3794b2", [0, 0, 140], "العمود العلوي (242 مم) — يركب تعشيق مباشر فوق العمود الأول (2x M3x10-12) ويطلع بلسان صافي للكوع"),
        ("03_Top_Corner_Elbow.stl (x1)", oh.to_trimesh(manifolds["p3_elbow"]), "#da9b3a", [0, 0, 230], "الكوع العلوي المقفول 90° — تم تقفيل الزاوية الداخلية بالكامل بدون أي فراغ مفتوح + لسان تعشيق مباشر للأمام بدون موصلات"),
        ("04_Overhead_Boom_Arm.stl (x1)", oh.to_trimesh(manifolds["p4_boom"]), "#9169c6", [0, 90, 230], "الذراع الأفقية (245 مم) — بتركب تعشيق مباشر في الكوع (2x M3x10-12) وتشيل بوردة الكاميرا"),
        ("05_Overhead_Pan_Tilt_Head.stl (x1)", oh.to_trimesh(manifolds["p5_head"]), "#cd5252", [0, 90, 185], "رأس التوجيه (دوران 360° + ميل حر بدون احتكاك)"),
        ("06_Overhead_CamPCB_Cradle.stl (x1)", oh.to_trimesh(manifolds["p6_cradle"]), "#e6c648", [0, 90, 140], "حامل بوردة الكاميرا الـ USB (3x M3x8 + 1x M3x15 للميل)"),
        ("USB Camera PCB + Lens", pcb_oh, "#2eb872", [0, 90, 110], "بوردة الكاميرا 54.5×19.15 مم بالعدسة ~65.4 سم فوق الترابيزة"),
    ]
    # Add 4x M3x30 hardware bolts + nuts (items 1..4 inside base_fit_items)
    bolt_meshes = trimesh.util.concatenate([tm for tm, _ in base_fit_items[1:5]])
    stand_specs.append(("4x M3x30mm + Hex Nuts (Arm Bolts)", bolt_meshes, "#e6af2d", [0, 0, 45], "4 مسامير M3x30 مم يربطوا الـ SO-101 من فوق في 4 صواميل غاطسة تحت القاعدة (ينتهوا +0.5 مم فوق الترابيزة بدون خدش!)"))

    so101_stl = ASSETS_DIR / "base_so101_v2.stl"
    if so101_stl.exists():
        rx90 = trimesh.transformations.rotation_matrix(np.deg2rad(90.0), [1, 0, 0])
        rz180 = trimesh.transformations.rotation_matrix(np.deg2rad(180.0), [0, 0, 1])
        so_mat = trimesh.transformations.concatenate_matrices(
            trimesh.transformations.translation_matrix([0.0, oh.SO101_Y_OFF, oh.BASE_T]), rz180, rx90
        )
        m_so = trimesh.load(so101_stl); m_so.apply_scale(1000.0); m_so.apply_transform(so_mat)
        stand_specs.append(("SO-101 Arm Base (Reference)", m_so, "#b85c8e", [0, 25, 35], "قاعدة ذراع الـ SO-101 مربوطة مباشر بالـ 4 مسامير M3x30"))

    # 2. Build & assemble V13 Industrial Modular Parallel Gripper + Wrist Cam Stand + WRP Arm
    s_demo = 18.0
    m_back = pg.to_trimesh(pg.build_part1_housing_v13())
    m_car_l = pg.to_trimesh(pg.build_part2_left_carriage_v13(s_demo))
    m_car_r = pg.to_trimesh(pg.build_part3_right_carriage_v13(s_demo))
    m_pinion = pg.to_trimesh(pg.build_part4_heavy_pinion_v13().rotate([0.0, -math.degrees(s_demo / pg.R_PITCH), 0.0]))
    m_cam_v13 = pg.to_trimesh(pg.build_part5_cameraplate_v13())
    m_con_v13 = pg.to_trimesh(pg.build_part6_connectorplate_v13())
    m_jaw_l = pg.to_trimesh(pg.build_part7_jaw_finger_left_v13(s_demo))
    m_jaw_r = pg.to_trimesh(pg.build_part8_jaw_finger_right_v13(s_demo))
    m_bridge = pg.to_trimesh(pg.build_part9_front_cover_v13())
    m_cable = pg.to_trimesh(
        pg.box(7.5, 11.5, 6.5, 13.0, 36.9, -6.5) + pg.box(8.0, 5.5, 15.0, 12.8, 41.5, -19.0)
    )

    m_sts = trimesh.load(ASSETS_DIR / "sts3215_03a_v1.stl"); m_sts.apply_scale(1000.0)
    m_sts.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))
    m_sts.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    m_sts.apply_translation([12.5, 17.5, 0.0])

    m_wrp = trimesh.load(ASSETS_DIR / "wrist_roll_pitch_so101_v2.stl"); m_wrp.apply_scale(1000.0)
    m_wrp.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2.0, [1, 0, 0]))
    m_wrp.apply_translation([0.0, 93.97, 0.0])
    m_wrp.apply_transform(trimesh.transformations.rotation_matrix(np.deg2rad(-52.5), [0, 1, 0]))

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

    gripper_specs = [
        ("Wrist Roll/Pitch (Servo #5)", m_wrp, "#9ea6b3", [0, 118, 0], "معصم الذراع ببنز الإيقاف (<360°) الذي يضبط حركة Servo #5 مع المصد 06"),
        ("06_Connectorplate_V13_StopCollar.stl", m_con_v13, "#cd5252", [0, 82, 0], "وصلة Servo #5 سميكة 12.3 مم + مصد ميكانيكي (<320°) + جيب خلفي واسع 19.6×20 مم + مخرج كابل سفلي 13.5 مم"),
        ("05_Cameraplate_V13_HeavyDuty.stl", m_cam_v13, "#8c66c6", [0, 48, 0], "لوحة Servo #6 سميكة 6 مم + 4/4 مسامير M2 كاملة + شباك واسع 19.6×20 مم (يستوعب 18×13.5 في أي اتجاه) + قناة سلك سفلية"),
        ("Servo #6 Cable + JST Exit Path", m_cable, "#e53e3e", [0, 48, -22], "مسار خروج سلك الموتور والفيشة للأسفل بحرية تامة بين 05 و06 بدون أي ضغط"),
        ("STS3215 Servo #6 (Existing)", m_sts, "#3d424a", [0, 22, 0], "موتور الجريبر الـ STS3215 يركب بكل الـ 4 مسامير M2 من قدام ومن ورا بنسبة ارتكاز 100%"),
        ("01_Main_Housing_V13.stl", m_back, "#30568a", [0, -6, 0], "جسم صناعي 114×68 مم بمجرى خلفي عميق محكوم من فوق وتحت (خلوص 0.20 مم — صفر لقلقة!) + 4/4 مسامير M2 + 6 صواميل M3"),
        ("04_Heavy_Pinion_Gear_V13.stl", m_pinion, "#e1d241", [0, -28, 0], "ترس مقوّى 16 سنة + عمود أمامي Ø10.4 مم ارتكاز مزدوج (حشو 100% إلزامي!)"),
        ("02_Left_Rack_Carriage_V13.stl", m_car_l, "#d7872d", [-18, -46, 0], "عربة الجريدة الشمال (87.5 مم طولاً) بمجرى قفل أمامي وخلفي + بروز مستطيل 23×9.8 مم + صامولتين M3 غاطستين من الضهر"),
        ("03_Right_Rack_Carriage_V13.stl", m_car_r, "#d7a52d", [18, -46, 0], "عربة الجريدة اليمين — نفس القفل المحكوم 0.20 مم بدون أي لقلقة وبدون عنق ضعيف"),
        ("09_Front_Cover_V13.stl", m_bridge, "#3ea5b2", [0, -72, 0], "الغطاء الأمامي الصناعي 8 مم مسطح بـ 6 مسامير M3x15-18 ومجرى قفل أمامي محكوم (0.20 مم فوق/تحت و 0.22 مم أمام/خلف)"),
        ("07_Jaw_Finger_Left_V13.stl", m_jaw_l, "#2d323a", [-22, -104, 0], "الفك الصناعي الشمال — يطبع مسطح 100% على البيد بألياف أفقية متصلة (معامل أمان 15.5×!) ويربط بمسمارين M3x15-20 عبر العربة"),
        ("08_Jaw_Finger_Right_V13.stl", m_jaw_r, "#373c44", [22, -104, 0], "الفك الصناعي اليمين — نفس الطباعة المسطحة القوية بدون سبورت، ومسنن داخلياً للقبض المحكم (مدى فتح 2.4..74.4 مم)"),
        ("01_SO101_Wrist_Base_Plate.stl", w1, "#4ec5e6", [0, 48, 35], "قاعدة حامل كاميرا المعصم (2x M3x10-12)"),
        ("02_SO101_Pan_Tilt_Riser.stl", w2, "#62d68a", [0, 48, 68], "رقبة توجيه كاميرا المعصم"),
        ("03_CamPCB_Tilt_Cradle.stl", w3, "#e8cf4f", [0, 48, 98], "حامل البوردة المائلة"),
        ("Wrist USB Camera PCB", pcb_w, "#2eb872", [0, 48, 120], "بوردة كاميرا المعصم 54.5×19.15 مم"),
    ]

    def encode_list(specs):
        out = []
        for name, tm, color, exp, note in specs:
            out.append({
                "name": name,
                "color": color,
                "explode": exp,
                "note": note,
                "b64": mesh_to_b64_stl(tm),
            })
        return out

    payload = {
        "stand": encode_list(stand_specs),
        "gripper": encode_list(gripper_specs),
    }

    three_js = (ASSETS_DIR / "three.min.js").read_text(encoding="utf-8")
    orbit_js = (ASSETS_DIR / "OrbitControls.js").read_text(encoding="utf-8")
    stl_js = (ASSETS_DIR / "STLLoader.js").read_text(encoding="utf-8")

    html = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8"/>
<title>RoboStudio V11 — Interactive 3D Assembly Viewer</title>
<style>
  * {{ box-sizing: border-box; font-family: 'Segoe UI', Tahoma, sans-serif; }}
  body {{ margin: 0; overflow: hidden; background: #141923; color: #eef2f7; display: flex; height: 100vh; }}
  #sidebar {{ width: 340px; background: #1b2230; border-left: 1px solid #2d3748; padding: 14px; overflow-y: auto; display: flex; flex-direction: column; gap: 12px; }}
  #viewport {{ flex: 1; position: relative; }}
  h2 {{ margin: 0; font-size: 16px; color: #63b3ed; }}
  .tabs {{ display: flex; gap: 6px; }}
  .tab {{ flex: 1; padding: 8px 6px; border: 1px solid #39465c; background: #232c3d; color: #cbd5e0; cursor: pointer; border-radius: 6px; font-weight: 600; font-size: 12px; }}
  .tab.active {{ background: #2b6cb0; color: #fff; border-color: #63b3ed; }}
  .ctrl {{ background: #232c3d; padding: 10px; border-radius: 8px; border: 1px solid #323e54; font-size: 13px; }}
  input[type=range] {{ width: 100%; margin-top: 6px; accent-color: #f0732d; }}
  .part-row {{ display: flex; align-items: center; gap: 8px; padding: 6px; border-radius: 5px; cursor: pointer; font-size: 12px; border: 1px solid transparent; }}
  .part-row:hover {{ background: #263144; }}
  .part-row.selected {{ border-color: #f6ad55; background: #2c374c; }}
  .swatch {{ width: 14px; height: 14px; border-radius: 3px; flex-shrink: 0; border: 1px solid rgba(255,255,255,0.25); }}
  .part-list {{ display: flex; flex-direction: column; gap: 4px; max-height: 46vh; overflow-y: auto; }}
  #info {{ background: #16202e; border: 1px solid #f0732d; padding: 10px; border-radius: 8px; font-size: 12px; line-height: 1.5; min-height: 68px; }}
  .hint {{ font-size: 11px; color: #9aa7b8; }}
  #hud {{ position: absolute; top: 12px; left: 12px; background: rgba(20,25,35,0.82); padding: 8px 12px; border-radius: 6px; font-size: 12px; pointer-events: none; border: 1px solid #334155; }}
</style>
</head>
<body>
<div id="viewport"><div id="hud">اسحب بالماوس للدوران 360° | البكرة للتقريب | كليك يمين للتحريك</div></div>
<div id="sidebar">
  <h2>معاينة التجميع ثلاثية الأبعاد (V11)</h2>
  <div class="tabs">
    <button class="tab active" onclick="switchScene('stand', this)">الستاند 65 سم + قاعدة M3x30</button>
    <button class="tab" onclick="switchScene('gripper', this)">الجريبر المُحكم V11 + الكابل</button>
  </div>
  <div class="tabs">
    <button class="tab" onclick="setCamView('iso_top')">من قدام وفوق</button>
    <button class="tab" onclick="setCamView('top')">من فوق (Top)</button>
    <button class="tab" onclick="setCamView('front')">من الوش</button>
    <button class="tab" onclick="setCamView('side')">من الجنب</button>
  </div>
  <div class="ctrl">
    <label>تفكيك القطع (Exploded View): <b id="expPct">0%</b></label>
    <input id="expSlider" type="range" min="0" max="100" value="0" oninput="setExplode(this.value)"/>
    <label style="display:flex;align-items:center;gap:6px;margin-top:8px;cursor:pointer;">
      <input id="xrayChk" type="checkbox" onchange="setXray(this.checked)"/>
      <span>وضع الشفافية (X-Ray) لرؤية تعشيق الوصلات</span>
    </label>
  </div>
  <div id="info">اضغط على أي قطعة في القائمة أو الشكل لقراءة تفاصيل تركيبها والمسمار المناسب لها.</div>
  <div class="part-list" id="partList"></div>
  <div class="hint">يعمل بالكامل بدون إنترنت.</div>
</div>

<script>{three_js}</script>
<script>{orbit_js}</script>
<script>{stl_js}</script>
<script>
const SCENES = {json.dumps(payload)};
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

scene.add(new THREE.AmbientLight(0xffffff, 0.55));
const dir1 = new THREE.DirectionalLight(0xffffff, 0.75); dir1.position.set(400, 800, 600); scene.add(dir1);
const dir2 = new THREE.DirectionalLight(0xdbeafe, 0.45); dir2.position.set(-500, 300, -400); scene.add(dir2);

const worldGroup = new THREE.Group();
worldGroup.rotation.x = -Math.PI / 2; // Maps CAD +Z UP -> Three.js +Y UP
scene.add(worldGroup);

const grid = new THREE.GridHelper(900, 18, 0x94a3b8, 0xcbd5e1);
scene.add(grid);

const loader = new THREE.STLLoader();
let activeMeshes = [];
let currentKey = 'stand';
let sceneCenter = new THREE.Vector3();
let sceneSize = 500;

function setCamView(mode) {{
  const frontZ = (currentKey === 'stand') ? -1 : 1; // stand fronts toward -Z (CAD +Y), gripper jaws point +Z (CAD -Y)
  const s = sceneSize;
  controls.target.copy(sceneCenter);
  camera.up.set(0, 1, 0);
  if (mode === 'top') {{
    camera.position.set(sceneCenter.x, sceneCenter.y + s * 1.15, sceneCenter.z + frontZ * s * 0.12);
  }} else if (mode === 'front') {{
    camera.position.set(sceneCenter.x, sceneCenter.y + s * 0.28, sceneCenter.z + frontZ * s * 1.12);
  }} else if (mode === 'side') {{
    camera.position.set(sceneCenter.x + s * 1.10, sceneCenter.y + s * 0.35, sceneCenter.z);
  }} else {{
    // Default: crisp isometric looking clearly from FRONT and ABOVE
    camera.position.set(sceneCenter.x + s * 0.65, sceneCenter.y + s * 0.72, sceneCenter.z + frontZ * s * 0.72);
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
  document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  while (worldGroup.children.length) worldGroup.remove(worldGroup.children[0]);
  activeMeshes = [];
  const listEl = document.getElementById('partList');
  listEl.innerHTML = '';

  const items = SCENES[key];
  const boxAll = new THREE.Box3();
  items.forEach((item, idx) => {{
    const geom = loader.parse(b64ToBuf(item.b64));
    const mat = new THREE.MeshStandardMaterial({{
      color: new THREE.Color(item.color),
      roughness: 0.45,
      metalness: 0.08,
      transparent: document.getElementById('xrayChk').checked,
      opacity: document.getElementById('xrayChk').checked ? 0.52 : 1.0,
    }});
    const mesh = new THREE.Mesh(geom, mat);
    mesh.userData = {{ idx, item }};
    worldGroup.add(mesh);
    activeMeshes.push(mesh);
    boxAll.expandByObject(mesh);

    const row = document.createElement('div');
    row.className = 'part-row';
    row.innerHTML = `<div class="swatch" style="background:${{item.color}}"></div>
      <div><div style="font-weight:600">${{item.name}}</div></div>
      <input type="checkbox" checked style="margin-right:auto" onclick="event.stopPropagation(); activeMeshes[${{idx}}].visible = this.checked;"/>`;
    row.onclick = () => selectPart(idx, row);
    listEl.appendChild(row);
  }});

  worldGroup.updateMatrixWorld(true);
  const wb = new THREE.Box3().setFromObject(worldGroup);
  sceneCenter = wb.getCenter(new THREE.Vector3());
  sceneSize = wb.getSize(new THREE.Vector3()).length();
  setCamView('iso_top');
  grid.position.y = wb.min.y;
  setExplode(document.getElementById('expSlider').value);
}}

function setExplode(val) {{
  document.getElementById('expPct').textContent = val + '%';
  const f = val / 100.0;
  activeMeshes.forEach(m => {{
    const e = m.userData.item.explode;
    m.position.set(e[0] * f, e[1] * f, e[2] * f);
  }});
}}

function setXray(on) {{
  activeMeshes.forEach(m => {{
    m.material.transparent = on;
    m.material.opacity = on ? 0.48 : 1.0;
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
  const hits = raycaster.intersectObjects(activeMeshes);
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

switchScene('stand', document.querySelector('.tab'));
(function animate() {{ requestAnimationFrame(animate); controls.update(); renderer.render(scene, camera); }})();
</script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"[VIEWER OK] Wrote interactive 3D HTML ({OUT_HTML.stat().st_size / 1024:.0f} KB) -> {OUT_HTML}")


if __name__ == "__main__":
    main()
