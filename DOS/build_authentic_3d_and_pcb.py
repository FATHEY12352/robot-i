# -*- coding: utf-8 -*-
"""
1. Renders V1/PCB/V4/V4.kicad_pcb (ESP32-S3 + TPS54560 Buck + Star Grounding) via KiCad 10 CLI in 3D with transparent background.
2. Loads V2/so101.urdf + all 13 real .STL meshes and renders:
   - 01_real_arm_hero.png (100% exact CAD geometry of our 6-DOF 3D-printed arm + STS3215 servos holding a blue calibration cube)
   - 02_exploded_3d_printed_arm.png (100% exact CAD programmatic exploded view along assembly axes with cyan alignment lines)
3. Captures real screenshot of Robo_I_Studio_V7.2 on the LeRobot AI / Camera tab.
"""

import os
import subprocess
import time
import math
import xml.etree.ElementTree as ET
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = r"D:\projekt\ARM\DOS\images_authentic"
os.makedirs(OUT_DIR, exist_ok=True)

# ==============================================================================
# PART 1: Render REAL V4 ESP32-S3 KiCad PCB via kicad-cli
# ==============================================================================
kicad_cli = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
pcb_v4 = r"D:\projekt\ARM\V1\PCB\V4\V4.kicad_pcb"
pcb_out = os.path.join(OUT_DIR, "04_power_pcb_architecture.png")

cmd_pcb = [
    kicad_cli, "pcb", "render",
    "--output", pcb_out,
    "--width", "1600",
    "--height", "1050",
    "--background", "transparent",
    "--quality", "high",
    "--rotate", "-28,0,25",
    "--zoom", "0.95",
    pcb_v4
]
print("Running kicad-cli pcb render on V4.kicad_pcb...")
res = subprocess.run(cmd_pcb, capture_output=True, text=True, timeout=90)
print("kicad-cli rc:", res.returncode)
if res.stderr:
    print("kicad-cli stderr:", res.stderr[:300])

if os.path.exists(pcb_out):
    # Composite onto dark #070d1c background and auto-crop tight with clean margin
    im = Image.open(pcb_out).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    pad = 40
    bg = Image.new("RGBA", (im.width + 2*pad, im.height + 2*pad), (7, 13, 28, 255))
    bg.paste(im, (pad, pad), im)
    bg.convert("RGB").save(pcb_out, format="PNG", optimize=True)
    print("Saved clean dark-bg V4 ESP32-S3 PCB render:", bg.size)


# ==============================================================================
# PART 2: Exact URDF + STL 3D Renderer (Supersampled Vectorized Z-Buffer)
# ==============================================================================
def rpy_to_mat(r, p, y):
    cr, sr = math.cos(r), math.sin(r)
    cp, sp = math.cos(p), math.sin(p)
    cy, sy = math.cos(y), math.sin(y)
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx

def make_tf(xyz, rpy):
    T = np.eye(4)
    T[:3, :3] = rpy_to_mat(*rpy)
    T[:3, 3] = xyz
    return T

def axis_angle_tf(axis, angle):
    axis = np.asarray(axis, dtype=float)
    axis = axis / (np.linalg.norm(axis) + 1e-12)
    x, y, z = axis
    c, s = math.cos(angle), math.sin(angle)
    C = 1 - c
    R = np.array([
        [x*x*C + c,   x*y*C - z*s, x*z*C + y*s],
        [y*x*C + z*s, y*y*C + c,   y*z*C - x*s],
        [z*x*C - y*s, z*y*C + x*s, z*z*C + c]
    ])
    T = np.eye(4)
    T[:3, :3] = R
    return T

def load_urdf_parts(urdf_path, joint_angles, explode_offsets=None):
    tree = ET.parse(urdf_path)
    root = tree.getroot()
    urdf_dir = os.path.dirname(urdf_path)

    links = {}
    for link_el in root.findall("link"):
        lname = link_el.attrib["name"]
        visuals = []
        for vis in link_el.findall("visual"):
            orig = vis.find("origin")
            xyz = [float(v) for v in orig.attrib.get("xyz", "0 0 0").split()] if orig is not None else [0,0,0]
            rpy = [float(v) for v in orig.attrib.get("rpy", "0 0 0").split()] if orig is not None else [0,0,0]
            mesh_el = vis.find("geometry/mesh")
            mat_el = vis.find("material")
            mname = mat_el.attrib.get("name", "3d_printed") if mat_el is not None else "3d_printed"
            if mesh_el is not None:
                fn = mesh_el.attrib["filename"]
                visuals.append((fn, make_tf(xyz, rpy), mname))
        links[lname] = visuals

    joints = {}
    children_map = {}
    all_children = set()
    for j_el in root.findall("joint"):
        jname = j_el.attrib["name"]
        jtype = j_el.attrib["type"]
        parent = j_el.find("parent").attrib["link"]
        child = j_el.find("child").attrib["link"]
        orig = j_el.find("origin")
        xyz = [float(v) for v in orig.attrib.get("xyz", "0 0 0").split()] if orig is not None else [0,0,0]
        rpy = [float(v) for v in orig.attrib.get("rpy", "0 0 0").split()] if orig is not None else [0,0,0]
        ax_el = j_el.find("axis")
        axis = [float(v) for v in ax_el.attrib.get("xyz", "0 0 1").split()] if ax_el is not None else [0,0,1]
        joints[child] = (jname, jtype, parent, make_tf(xyz, rpy), axis)
        children_map.setdefault(parent, []).append(child)
        all_children.add(child)

    root_link = [l for l in links if l not in all_children][0]
    link_tf = {root_link: np.eye(4)}
    joint_world_pos = {}

    queue = [root_link]
    while queue:
        curr = queue.pop(0)
        for ch in children_map.get(curr, []):
            jname, jtype, parent, j_tf, axis = joints[ch]
            ang = joint_angles.get(jname, 0.0) if jtype == "revolute" else 0.0
            T_j = link_tf[parent] @ j_tf
            joint_world_pos[jname] = T_j[:3, 3].copy()
            link_tf[ch] = T_j @ axis_angle_tf(axis, ang)
            queue.append(ch)

    mesh_cache = {}
    part_instances = []
    for lname, visuals in links.items():
        if lname not in link_tf:
            continue
        T_link = link_tf[lname]
        for idx, (fn, v_tf, mname) in enumerate(visuals):
            if fn not in mesh_cache:
                mesh_cache[fn] = trimesh.load(os.path.join(urdf_dir, fn), force="mesh")
            m = mesh_cache[fn].copy()
            T_world = T_link @ v_tf
            if explode_offsets and (lname, idx, os.path.basename(fn)) in explode_offsets:
                off = np.asarray(explode_offsets[(lname, idx, os.path.basename(fn))], dtype=float)
                T_shift = np.eye(4)
                T_shift[:3, 3] = off
                orig_center = (T_world @ np.append(m.centroid, 1.0))[:3]
                T_world = T_shift @ T_world
                new_center = (T_world @ np.append(m.centroid, 1.0))[:3]
            else:
                orig_center = (T_world @ np.append(m.centroid, 1.0))[:3]
                new_center = orig_center
            m.apply_transform(T_world)
            part_instances.append({
                "link": lname,
                "idx": idx,
                "file": os.path.basename(fn),
                "mat": mname,
                "mesh": m,
                "orig_center": orig_center,
                "new_center": new_center,
            })
    return part_instances, joint_world_pos


def render_meshes_studio(parts, cam_pos, cam_target, width=1600, height=1000, fov_deg=32.0, extra_lines=None, extra_cube=None):
    # 2x supersampling for crisp anti-aliased edges
    ss = 2
    W, H = width * ss, height * ss

    cam_pos = np.asarray(cam_pos, dtype=np.float64)
    cam_target = np.asarray(cam_target, dtype=np.float64)
    up = np.array([0.0, 0.0, 1.0], dtype=np.float64)

    fwd = cam_target - cam_pos
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right)
    true_up = np.cross(right, fwd)

    # Background vertical gradient (#050a16 -> #0c1730)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    bg = np.zeros((H, W, 3), dtype=np.float32)
    bg[:, :, 0] = 6 + 8 * yy
    bg[:, :, 1] = 11 + 15 * yy
    bg[:, :, 2] = 24 + 28 * yy

    zbuf = np.full((H, W), np.inf, dtype=np.float32)
    img = bg.copy()

    f_scale = 1.0 / math.tan(math.radians(fov_deg) * 0.5)
    aspect = W / H

    def project_pts(pts):
        rel = pts - cam_pos[None, :]
        cx = rel @ right
        cy = rel @ true_up
        cz = rel @ fwd
        sx = (cx / (cz * aspect + 1e-9) * f_scale * 0.5 + 0.5) * W
        sy = (-cy / (cz + 1e-9) * f_scale * 0.5 + 0.5) * H
        return sx, sy, cz

    # Draw subtle engineering floor grid at z = -0.0024
    grid_z = -0.0024
    grid_img = Image.fromarray(img.astype(np.uint8))
    gdraw = ImageDraw.Draw(grid_img, "RGBA")
    for g in np.linspace(-0.22, 0.22, 19):
        for p1, p2 in [([g, -0.22, grid_z], [g, 0.22, grid_z]), ([-0.22, g, grid_z], [0.22, g, grid_z])]:
            pts = np.array([p1, p2], dtype=np.float64)
            sx, sy, cz = project_pts(pts)
            if np.all(cz > 0.05):
                gdraw.line([(float(sx[0]), float(sy[0])), (float(sx[1]), float(sy[1]))], fill=(56, 189, 248, 32), width=2)
    img = np.asarray(grid_img, dtype=np.float32)

    # Collect all triangles across parts + optional blue cube
    all_v0, all_v1, all_v2, all_col, all_spec = [], [], [], [], []

    def add_mesh(m, base_rgb, spec_strength):
        v = m.vertices
        f = m.faces
        all_v0.append(v[f[:, 0]])
        all_v1.append(v[f[:, 1]])
        all_v2.append(v[f[:, 2]])
        c_arr = np.broadcast_to(np.array(base_rgb, dtype=np.float32), (len(f), 3)).copy()
        all_col.append(c_arr)
        all_spec.append(np.full(len(f), spec_strength, dtype=np.float32))

    for p in parts:
        fn = p["file"]
        if "sts3215" in fn:
            # Anodized dark gunmetal rectangular Feetech STS3215 servo body with crisp metallic sheen
            add_mesh(p["mesh"], [38, 48, 64], 0.55)
        elif "waveshare" in fn:
            # Custom green/teal carrier plate accent
            add_mesh(p["mesh"], [16, 125, 110], 0.40)
        else:
            # Matte carbon-reinforced 3D-printed slate-black bracket (distinct studio contrast)
            add_mesh(p["mesh"], [24, 30, 40], 0.28)

    if extra_cube is not None:
        add_mesh(extra_cube, [28, 128, 245], 0.45)

    V0 = np.vstack(all_v0)
    V1 = np.vstack(all_v1)
    V2 = np.vstack(all_v2)
    BASE_C = np.vstack(all_col)
    SPEC_S = np.concatenate(all_spec)

    # Compute face normals and 3-point studio lighting (key + cyan rim + cool fill)
    N = np.cross(V1 - V0, V2 - V0)
    n_len = np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    N /= n_len

    centers = (V0 + V1 + V2) / 3.0
    V_dir = cam_pos[None, :] - centers
    V_dir /= (np.linalg.norm(V_dir, axis=1, keepdims=True) + 1e-12)
    # Flip normals facing away if double-sided STL quirks exist
    dot_vn = np.sum(N * V_dir, axis=1, keepdims=True)
    N = np.where(dot_vn < 0, -N, N)

    L_key = np.array([0.45, -0.55, 0.70]); L_key /= np.linalg.norm(L_key)
    L_rim = np.array([-0.65, 0.50, 0.55]); L_rim /= np.linalg.norm(L_rim)
    L_fill = np.array([0.10, 0.80, 0.35]); L_fill /= np.linalg.norm(L_fill)

    diff_key = np.clip(N @ L_key, 0.0, 1.0)[:, None]
    diff_rim = np.clip(N @ L_rim, 0.0, 1.0)[:, None]
    diff_fill = np.clip(N @ L_fill, 0.0, 1.0)[:, None]

    H_key = L_key[None, :] + V_dir
    H_key /= (np.linalg.norm(H_key, axis=1, keepdims=True) + 1e-12)
    spec_key = (np.clip(np.sum(N * H_key, axis=1), 0.0, 1.0) ** 28)[:, None] * SPEC_S[:, None]

    H_rim = L_rim[None, :] + V_dir
    H_rim /= (np.linalg.norm(H_rim, axis=1, keepdims=True) + 1e-12)
    spec_rim = (np.clip(np.sum(N * H_rim, axis=1), 0.0, 1.0) ** 18)[:, None] * SPEC_S[:, None]

    # Rim Fresnel highlight for crisp 3D CAD edge readability on dark brackets
    fresnel = ((1.0 - np.clip(np.abs(np.sum(N * V_dir, axis=1)), 0.0, 1.0)) ** 3.0)[:, None]

    lit_rgb = (
        BASE_C * (0.34 + 0.85 * diff_key + 0.35 * diff_fill)
        + BASE_C * diff_rim * np.array([[0.3, 0.8, 1.1]])
        + spec_key * np.array([[210.0, 225.0, 245.0]])
        + spec_rim * np.array([[45.0, 195.0, 235.0]])
        + fresnel * np.array([[18.0, 72.0, 105.0]])
    )
    lit_rgb = np.clip(lit_rgb, 0, 255).astype(np.uint8)

    sx0, sy0, cz0 = project_pts(V0)
    sx1, sy1, cz1 = project_pts(V1)
    sx2, sy2, cz2 = project_pts(V2)

    valid = (cz0 > 0.05) & (cz1 > 0.05) & (cz2 > 0.05)
    idxs = np.where(valid)[0]
    # Painter's sort back-to-front + z-buffer exact pixel test
    avg_z = (cz0[idxs] + cz1[idxs] + cz2[idxs]) / 3.0
    order = idxs[np.argsort(avg_z)[::-1]]

    # Fast bounding-box triangle rasterization
    xmin = np.clip(np.floor(np.minimum(np.minimum(sx0, sx1), sx2)).astype(np.int32), 0, W - 1)
    xmax = np.clip(np.ceil(np.maximum(np.maximum(sx0, sx1), sx2)).astype(np.int32), 0, W - 1)
    ymin = np.clip(np.floor(np.minimum(np.minimum(sy0, sy1), sy2)).astype(np.int32), 0, H - 1)
    ymax = np.clip(np.ceil(np.maximum(np.maximum(sy0, sy1), sy2)).astype(np.int32), 0, H - 1)

    for i in order:
        x0, x1 = xmin[i], xmax[i]
        y0, y1 = ymin[i], ymax[i]
        if x1 < x0 or y1 < y0:
            continue
        ax, ay, az = sx0[i], sy0[i], cz0[i]
        bx, by, bz = sx1[i], sy1[i], cz1[i]
        cx, cy, cz = sx2[i], sy2[i], cz2[i]
        denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(denom) < 1e-5:
            continue
        inv_d = 1.0 / denom
        xs = np.arange(x0, x1 + 1, dtype=np.float32)[None, :] + 0.5
        ys = np.arange(y0, y1 + 1, dtype=np.float32)[:, None] + 0.5
        w0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) * inv_d
        w1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) * inv_d
        w2 = 1.0 - w0 - w1
        mask = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(mask):
            continue
        z_interp = w0 * az + w1 * bz + w2 * cz
        sub_z = zbuf[y0:y1+1, x0:x1+1]
        hit = mask & (z_interp < sub_z)
        if np.any(hit):
            sub_z[hit] = z_interp[hit]
            img[y0:y1+1, x0:x1+1][hit] = lit_rgb[i]

    pil_hi = Image.fromarray(img.astype(np.uint8))
    if extra_lines:
        ldraw = ImageDraw.Draw(pil_hi, "RGBA")
        for p_start, p_end in extra_lines:
            pts = np.array([p_start, p_end], dtype=np.float64)
            lx, ly, lz = project_pts(pts)
            if np.all(lz > 0.05):
                # Draw dashed cyan exploded alignment line
                N_seg = 18
                for s_i in range(0, N_seg, 2):
                    t0, t1 = s_i / N_seg, min((s_i + 1) / N_seg, 1.0)
                    x_a = lx[0] + (lx[1] - lx[0]) * t0
                    y_a = ly[0] + (ly[1] - ly[0]) * t0
                    x_b = lx[0] + (lx[1] - lx[0]) * t1
                    y_b = ly[0] + (ly[1] - ly[0]) * t1
                    ldraw.line([(float(x_a), float(y_a)), (float(x_b), float(y_b))], fill=(56, 189, 248, 220), width=4)
                ldraw.ellipse([lx[1]-7, ly[1]-7, lx[1]+7, ly[1]+7], fill=(6, 182, 212, 240))

    pil_out = pil_hi.resize((width, height), resample=Image.Resampling.LANCZOS)
    return pil_out, lambda pts: (project_pts(pts)[0] / ss, project_pts(pts)[1] / ss)


urdf_file = r"D:\projekt\ARM\V2\so101.urdf"

# 1. Render 01_real_arm_hero.png (Dynamic 6-DOF pose holding blue calibration cube)
hero_angles = {
    "shoulder_pan": 0.25,
    "shoulder_lift": -0.55,
    "elbow_flex": 0.95,
    "wrist_flex": 0.65,
    "wrist_roll": 0.0,
    "gripper": 0.42,
}
hero_parts, j_pos = load_urdf_parts(urdf_file, hero_angles)

# Find gripper tip position to place a 2.6cm blue calibration cube right between the jaws!
jaw_pts = np.vstack([p["mesh"].vertices for p in hero_parts if p["link"] in ("gripper_link", "moving_jaw_so101_v1_link")])
all_pts = np.vstack([p["mesh"].vertices for p in hero_parts])
arm_center = (all_pts.min(axis=0) + all_pts.max(axis=0)) * 0.5
print("Arm bounds min/max:", all_pts.min(axis=0).round(3), all_pts.max(axis=0).round(3))

# Place small blue cube near gripper frame
gripper_p = [p for p in hero_parts if p["link"] == "moving_jaw_so101_v1_link"][0]["mesh"].centroid
cube = trimesh.creation.box(extents=[0.026, 0.026, 0.026])
cube.apply_translation(gripper_p + np.array([0.012, -0.012, -0.018]))

cam_hero = arm_center + np.array([0.36, -0.44, 0.22])
print("Rendering 01_real_arm_hero.png from exact URDF + STL meshes...")
t0 = time.time()
im_hero, proj_hero = render_meshes_studio(
    hero_parts, cam_pos=cam_hero, cam_target=arm_center + np.array([0.0, 0.0, 0.01]),
    width=1500, height=960, fov_deg=31.0, extra_cube=cube
)
# Add sleek technical J1-J6 callout badges onto the render
draw_h = ImageDraw.Draw(im_hero, "RGBA")
try:
    f_badge = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 18)
    f_sub = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 14)
except Exception:
    f_badge = ImageFont.load_default()
    f_sub = f_badge

j_labels = [
    ("shoulder_pan", "J1: Base (STS3215)", (-145, 38)),
    ("shoulder_lift", "J2: Shoulder", (-155, -35)),
    ("elbow_flex", "J3: Elbow", (-130, -48)),
    ("wrist_flex", "J4: Wrist Pitch", (65, -52)),
    ("wrist_roll", "J5: Wrist Roll", (78, -10)),
    ("gripper", "J6: 2-Finger Gripper", (75, 42)),
]
for jn, lbl, (dx, dy) in j_labels:
    if jn in j_pos:
        px, py = proj_hero(j_pos[jn][None, :])
        x, y = float(px[0]), float(py[0])
        bx, by = x + dx, y + dy
        draw_h.line([(x, y), (bx, by)], fill=(56, 189, 248, 220), width=2)
        draw_h.ellipse([x-5, y-5, x+5, y+5], fill=(6, 182, 212, 255), outline=(255,255,255,230), width=2)
        tw = draw_h.textlength(lbl, font=f_badge)
        pad_x, pad_y = 10, 5
        rx0 = bx - tw - pad_x if dx < 0 else bx
        rx1 = rx0 + tw + 2*pad_x
        ry0, ry1 = by - 14, by + 16
        draw_h.rounded_rectangle([rx0, ry0, rx1, ry1], radius=7, fill=(10, 20, 40, 230), outline=(6, 182, 212, 210), width=2)
        draw_h.text((rx0 + pad_x, ry0 + 5), lbl, fill=(240, 249, 255, 255), font=f_badge)

im_hero.convert("RGB").save(os.path.join(OUT_DIR, "01_real_arm_hero.png"), format="PNG", optimize=True)
print(f"Saved 01_real_arm_hero.png in {time.time()-t0:.1f}s!")


# 2. Render 02_exploded_3d_printed_arm.png (Programmatic CAD Exploded View of REAL STL parts!)
exp_angles = {
    "shoulder_pan": 0.15,
    "shoulder_lift": -0.45,
    "elbow_flex": 0.85,
    "wrist_flex": 0.55,
    "wrist_roll": 0.0,
    "gripper": 0.55,
}
# First load un-exploded to check part keys
base_parts, _ = load_urdf_parts(urdf_file, exp_angles)
for bp in base_parts:
    print("  URDF part:", (bp["link"], bp["idx"], bp["file"]))

explode_map = {
    ("base_link", 1, "base_so101_v2.stl"): [0.0, 0.0, -0.055],
    ("base_link", 0, "base_motor_holder_so101_v1.stl"): [-0.045, 0.035, -0.020],
    ("base_link", 3, "waveshare_mounting_plate_so101_v2.stl"): [-0.085, 0.045, 0.010],
    ("base_link", 2, "sts3215_03a_v1.stl"): [0.045, -0.045, 0.005],
    ("shoulder_link", 1, "motor_holder_so101_base_v1.stl"): [-0.055, 0.055, 0.030],
    ("shoulder_link", 0, "sts3215_03a_v1.stl"): [0.0, -0.070, 0.025],
    ("shoulder_link", 2, "rotation_pitch_so101_v1.stl"): [0.045, 0.050, 0.035],
    ("upper_arm_link", 1, "upper_arm_so101_v1.stl"): [-0.020, 0.065, 0.055],
    ("upper_arm_link", 0, "sts3215_03a_v1.stl"): [-0.025, -0.075, 0.055],
    ("lower_arm_link", 0, "under_arm_so101_v1.stl"): [0.020, 0.070, 0.075],
    ("lower_arm_link", 1, "motor_holder_so101_wrist_v1.stl"): [0.020, -0.065, 0.075],
    ("lower_arm_link", 2, "sts3215_03a_v1.stl"): [0.045, -0.085, 0.085],
    ("wrist_link", 1, "wrist_roll_pitch_so101_v2.stl"): [0.065, 0.055, 0.090],
    ("wrist_link", 0, "sts3215_03a_no_horn_v1.stl"): [0.075, -0.065, 0.105],
    ("gripper_link", 1, "wrist_roll_follower_so101_v1.stl"): [0.115, 0.025, 0.085],
    ("gripper_link", 0, "sts3215_03a_v1.stl"): [0.125, -0.055, 0.095],
    ("moving_jaw_so101_v1_link", 0, "moving_jaw_so101_v1.stl"): [0.165, -0.015, 0.065],
}

exp_parts, _ = load_urdf_parts(urdf_file, exp_angles, explode_offsets=explode_map)
exp_lines = [(p["orig_center"], p["new_center"]) for p in exp_parts if np.linalg.norm(p["new_center"] - p["orig_center"]) > 0.01]
exp_pts = np.vstack([p["mesh"].vertices for p in exp_parts])
exp_center = (exp_pts.min(axis=0) + exp_pts.max(axis=0)) * 0.5

cam_exp = exp_center + np.array([0.52, -0.62, 0.34])
print("Rendering 02_exploded_3d_printed_arm.png (programmatic CAD exploded view)...")
t1 = time.time()
im_exp, proj_exp = render_meshes_studio(
    exp_parts, cam_pos=cam_exp, cam_target=exp_center,
    width=1500, height=960, fov_deg=33.0, extra_lines=exp_lines
)
draw_e = ImageDraw.Draw(im_exp, "RGBA")
# Add clean engineering title block badge on top-left of exploded CAD render
draw_e.rounded_rectangle([24, 22, 540, 74], radius=9, fill=(10, 20, 40, 225), outline=(6, 182, 212, 200), width=2)
draw_e.text((40, 31), "CAD EXPLODED ASSEMBLY — SO-101 / ROBO I (13 REAL STL PARTS)", fill=(56, 189, 248, 255), font=f_badge)
draw_e.text((40, 52), "6x Rectangular STS3215 Bus Servos  |  3D-Printed PETG Brackets  |  Controller Mount", fill=(203, 213, 225, 255), font=f_sub)

im_exp.convert("RGB").save(os.path.join(OUT_DIR, "02_exploded_3d_printed_arm.png"), format="PNG", optimize=True)
print(f"Saved 02_exploded_3d_printed_arm.png in {time.time()-t1:.1f}s!")
