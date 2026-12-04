# -*- coding: utf-8 -*-
"""
Generates two crystal-clear, ZERO-TEXT 3D CAD renders directly from D:\projekt\ARM\V2\so101.urdf + 13 real .STL meshes:
1. Robo_I_Arm_3D_Clean.png          -> Assembled 6-DOF arm with open 2-finger gripper & blue calibration cube (NO text/labels).
2. Robo_I_Arm_3D_Exploded_Clean.png -> Exploded 6-DOF arm opened cleanly along assembly axes so all 6 STS3215 motors and brackets are clearly visible (NO text/labels).
"""

import os
import time
import math
import xml.etree.ElementTree as ET
import numpy as np
import trimesh
from PIL import Image, ImageDraw

OUT_DIR = r"D:\projekt\ARM\DOS\images_authentic"
URDF_FILE = r"D:\projekt\ARM\V2\so101.urdf"
os.makedirs(OUT_DIR, exist_ok=True)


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
        [x * x * C + c,     x * y * C - z * s, x * z * C + y * s],
        [y * x * C + z * s, y * y * C + c,     y * z * C - x * s],
        [z * x * C - y * s, z * y * C + x * s, z * z * C + c],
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
            xyz = [float(v) for v in orig.attrib.get("xyz", "0 0 0").split()] if orig is not None else [0, 0, 0]
            rpy = [float(v) for v in orig.attrib.get("rpy", "0 0 0").split()] if orig is not None else [0, 0, 0]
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
        xyz = [float(v) for v in orig.attrib.get("xyz", "0 0 0").split()] if orig is not None else [0, 0, 0]
        rpy = [float(v) for v in orig.attrib.get("rpy", "0 0 0").split()] if orig is not None else [0, 0, 0]
        ax_el = j_el.find("axis")
        axis = [float(v) for v in ax_el.attrib.get("xyz", "0 0 1").split()] if ax_el is not None else [0, 0, 1]
        joints[child] = (jname, jtype, parent, make_tf(xyz, rpy), axis)
        children_map.setdefault(parent, []).append(child)
        all_children.add(child)

    root_link = [l for l in links if l not in all_children][0]
    link_tf = {root_link: np.eye(4)}

    queue = [root_link]
    while queue:
        curr = queue.pop(0)
        for ch in children_map.get(curr, []):
            jname, jtype, parent, j_tf, axis = joints[ch]
            ang = joint_angles.get(jname, 0.0) if jtype == "revolute" else 0.0
            T_j = link_tf[parent] @ j_tf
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
            orig_center = (T_world @ np.append(m.centroid, 1.0))[:3]
            key = (lname, idx, os.path.basename(fn))
            if explode_offsets and key in explode_offsets:
                off = np.asarray(explode_offsets[key], dtype=float)
                T_shift = np.eye(4)
                T_shift[:3, 3] = off
                T_world = T_shift @ T_world
            new_center = (T_world @ np.append(m.centroid, 1.0))[:3]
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
    return part_instances, link_tf


def render_clean_studio(
    parts,
    cam_pos,
    cam_target,
    width=1800,
    height=1150,
    fov_deg=31.0,
    extra_cube=None,
    pad_center=None,
    guide_pairs=None,
    highlight_motors=False,
):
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

    # Studio navy-slate backdrop with soft spotlight
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    spot = np.exp(-(((xx - 0.50) / 0.38) ** 2 + ((yy - 0.50) / 0.38) ** 2))
    bg = np.zeros((H, W, 3), dtype=np.float32)
    bg[:, :, 0] = 6 + 7 * yy + 10 * spot
    bg[:, :, 1] = 12 + 14 * yy + 24 * spot
    bg[:, :, 2] = 26 + 26 * yy + 44 * spot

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

    # Perspective floor grid
    grid_z = -0.0024
    grid_img = Image.fromarray(img.astype(np.uint8))
    gdraw = ImageDraw.Draw(grid_img, "RGBA")
    for g in np.linspace(-0.24, 0.30, 21):
        for p1, p2 in [([g, -0.26, grid_z], [g, 0.24, grid_z]), ([-0.24, g - 0.02, grid_z], [0.30, g - 0.02, grid_z])]:
            pts = np.array([p1, p2], dtype=np.float64)
            sx, sy, cz = project_pts(pts)
            if np.all(cz > 0.05):
                gdraw.line([(float(sx[0]), float(sy[0])), (float(sx[1]), float(sy[1]))], fill=(56, 189, 248, 36), width=2)

    if pad_center is not None:
        px, py, _ = pad_center
        for half_r, col_rgba, lw in [(0.032, (6, 182, 212, 175), 4), (0.022, (56, 189, 248, 105), 2)]:
            corners = np.array([
                [px - half_r, py - half_r, grid_z + 0.0003],
                [px + half_r, py - half_r, grid_z + 0.0003],
                [px + half_r, py + half_r, grid_z + 0.0003],
                [px - half_r, py + half_r, grid_z + 0.0003],
            ])
            sx, sy, cz = project_pts(corners)
            if np.all(cz > 0.05):
                poly = [(float(sx[k]), float(sy[k])) for k in range(4)]
                if half_r > 0.03:
                    gdraw.polygon(poly, fill=(6, 182, 212, 28))
                gdraw.line(poly + [poly[0]], fill=col_rgba, width=lw)

    img = np.asarray(grid_img, dtype=np.float32)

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
            if highlight_motors:
                # Distinct anodized brushed steel-blue/amber-gold contrast? Let's use crisp warm titanium-gold OR metallic steel-cyan!
                # Anodized steel-blue/cobalt makes each of the 6 motors unmistakably stand out from charcoal brackets!
                add_mesh(p["mesh"], [48, 132, 198], 0.80)
            else:
                add_mesh(p["mesh"], [92, 112, 140], 0.72)
        elif "waveshare" in fn:
            add_mesh(p["mesh"], [22, 165, 142], 0.52)
        else:
            add_mesh(p["mesh"], [54, 65, 84], 0.44)

    if extra_cube is not None:
        add_mesh(extra_cube, [32, 144, 255], 0.58)

    V0 = np.vstack(all_v0)
    V1 = np.vstack(all_v1)
    V2 = np.vstack(all_v2)
    BASE_C = np.vstack(all_col)
    SPEC_S = np.concatenate(all_spec)

    N = np.cross(V1 - V0, V2 - V0)
    N /= (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)

    centers = (V0 + V1 + V2) / 3.0
    V_dir = cam_pos[None, :] - centers
    V_dir /= (np.linalg.norm(V_dir, axis=1, keepdims=True) + 1e-12)
    dot_vn = np.sum(N * V_dir, axis=1, keepdims=True)
    N = np.where(dot_vn < 0, -N, N)

    L_key = np.array([0.48, -0.58, 0.66]); L_key /= np.linalg.norm(L_key)
    L_rim = np.array([-0.72, 0.42, 0.55]); L_rim /= np.linalg.norm(L_rim)
    L_fill = np.array([0.25, 0.78, 0.42]); L_fill /= np.linalg.norm(L_fill)
    L_top = np.array([0.0, -0.15, 0.98]); L_top /= np.linalg.norm(L_top)

    diff_key = np.clip(N @ L_key, 0.0, 1.0)[:, None]
    diff_rim = np.clip(N @ L_rim, 0.0, 1.0)[:, None]
    diff_fill = np.clip(N @ L_fill, 0.0, 1.0)[:, None]
    diff_top = np.clip(N @ L_top, 0.0, 1.0)[:, None]

    H_key = L_key[None, :] + V_dir
    H_key /= (np.linalg.norm(H_key, axis=1, keepdims=True) + 1e-12)
    spec_key = (np.clip(np.sum(N * H_key, axis=1), 0.0, 1.0) ** 26)[:, None] * SPEC_S[:, None]

    H_rim = L_rim[None, :] + V_dir
    H_rim /= (np.linalg.norm(H_rim, axis=1, keepdims=True) + 1e-12)
    spec_rim = (np.clip(np.sum(N * H_rim, axis=1), 0.0, 1.0) ** 14)[:, None] * SPEC_S[:, None]

    fresnel = ((1.0 - np.clip(np.abs(np.sum(N * V_dir, axis=1)), 0.0, 1.0)) ** 2.4)[:, None]

    lit_rgb = (
        BASE_C * (0.42 + 0.92 * diff_key + 0.36 * diff_fill + 0.25 * diff_top)
        + BASE_C * diff_rim * np.array([[0.45, 1.05, 1.35]])
        + spec_key * np.array([[235.0, 245.0, 255.0]])
        + spec_rim * np.array([[75.0, 220.0, 255.0]])
        + fresnel * np.array([[36.0, 114.0, 160.0]])
    )
    lit_rgb = np.clip(lit_rgb, 0, 255).astype(np.uint8)

    sx0, sy0, cz0 = project_pts(V0)
    sx1, sy1, cz1 = project_pts(V1)
    sx2, sy2, cz2 = project_pts(V2)

    valid = (cz0 > 0.05) & (cz1 > 0.05) & (cz2 > 0.05)
    idxs = np.where(valid)[0]
    avg_z = (cz0[idxs] + cz1[idxs] + cz2[idxs]) / 3.0
    order = idxs[np.argsort(avg_z)[::-1]]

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
        sub_z = zbuf[y0:y1 + 1, x0:x1 + 1]
        hit = mask & (z_interp < sub_z)
        if np.any(hit):
            sub_z[hit] = z_interp[hit]
            img[y0:y1 + 1, x0:x1 + 1][hit] = lit_rgb[i]

    pil_hi = Image.fromarray(img.astype(np.uint8))

    if guide_pairs:
        ldraw = ImageDraw.Draw(pil_hi, "RGBA")
        for p_start, p_end in guide_pairs:
            pts = np.array([p_start, p_end], dtype=np.float64)
            lx, ly, lz = project_pts(pts)
            if np.all(lz > 0.05):
                N_seg = 16
                for s_i in range(0, N_seg, 2):
                    t0, t1 = s_i / N_seg, min((s_i + 1) / N_seg, 1.0)
                    xa = lx[0] + (lx[1] - lx[0]) * t0
                    ya = ly[0] + (ly[1] - ly[0]) * t0
                    xb = lx[0] + (lx[1] - lx[0]) * t1
                    yb = ly[0] + (ly[1] - ly[0]) * t1
                    ldraw.line([(float(xa), float(ya)), (float(xb), float(yb))], fill=(56, 189, 248, 220), width=4)
                ldraw.ellipse([lx[0] - 5, ly[0] - 5, lx[0] + 5, ly[0] + 5], fill=(56, 189, 248, 200))
                ldraw.ellipse([lx[1] - 7, ly[1] - 7, lx[1] + 7, ly[1] + 7], fill=(6, 182, 212, 245))

    return pil_hi.resize((width, height), resample=Image.Resampling.LANCZOS)


def main():
    # ==========================================================================
    # IMAGE 1: Assembled 3D Arm (Zero Text!)
    # ==========================================================================
    hero_angles = {
        "shoulder_pan": 0.18,
        "shoulder_lift": -0.42,
        "elbow_flex": 0.78,
        "wrist_flex": 0.68,
        "wrist_roll": 0.0,
        "gripper": 1.15,
    }
    hero_parts, link_tf = load_urdf_parts(URDF_FILE, hero_angles)
    gf_pos = link_tf["gripper_frame_link"][:3, 3]
    grid_z = -0.0024
    cube_size = 0.026
    pad_center = np.array([gf_pos[0], gf_pos[1], grid_z], dtype=float)
    cube_center = np.array([gf_pos[0], gf_pos[1], grid_z + cube_size * 0.5], dtype=float)

    cube = trimesh.creation.box(extents=[cube_size, cube_size, cube_size])
    R_cube = np.eye(4)
    R_cube[:3, :3] = rpy_to_mat(0.0, 0.0, math.radians(14.0))
    R_cube[:3, 3] = cube_center
    cube.apply_transform(R_cube)

    scene_pts = np.vstack([p["mesh"].vertices for p in hero_parts] + [cube.vertices])
    scene_center = (scene_pts.min(axis=0) + scene_pts.max(axis=0)) * 0.5
    cam_hero = scene_center + np.array([0.38, -0.45, 0.21])

    t0 = time.time()
    im1 = render_clean_studio(
        hero_parts,
        cam_pos=cam_hero,
        cam_target=scene_center + np.array([0.01, 0.0, -0.016]),
        width=1800,
        height=1150,
        fov_deg=32.4,
        extra_cube=cube,
        pad_center=pad_center,
        guide_pairs=[(pad_center + np.array([0.0, 0.0, 0.056]), pad_center + np.array([0.0, 0.0, 0.026]))],
        highlight_motors=False,
    )
    out1 = os.path.join(OUT_DIR, "Robo_I_Arm_3D_Clean.png")
    im1.convert("RGB").save(out1, format="PNG", optimize=True)
    print(f"Saved {out1} in {time.time() - t0:.1f}s")

    # ==========================================================================
    # IMAGE 2: Clean Exploded 3D View Showing All 6 Motors & Brackets Open (Zero Text!)
    # ==========================================================================
    exp_angles = {
        "shoulder_pan": 0.12,
        "shoulder_lift": -0.38,
        "elbow_flex": 0.82,
        "wrist_flex": 0.58,
        "wrist_roll": 0.0,
        "gripper": 0.85,
    }
    # Carefully tuned separation vectors so ALL 6 blue/steel-highlighted STS3215 motors pull cleanly
    # out of their respective brackets along local assembly directions with ZERO overlap!
    explode_map = {
        # J1 Base cluster
        ("base_link", 1, "base_so101_v2.stl"): [0.000, 0.000, -0.055],
        ("base_link", 0, "base_motor_holder_so101_v1.stl"): [-0.045, 0.030, -0.015],
        ("base_link", 3, "waveshare_mounting_plate_so101_v2.stl"): [-0.115, 0.055, 0.020],
        ("base_link", 2, "sts3215_03a_v1.stl"): [0.075, -0.065, 0.010],  # Motor 1 pulled front-right
        # J2 Shoulder cluster
        ("shoulder_link", 1, "motor_holder_so101_base_v1.stl"): [-0.070, 0.070, 0.045],
        ("shoulder_link", 0, "sts3215_03a_v1.stl"): [0.040, -0.095, 0.035],  # Motor 2 pulled forward
        ("shoulder_link", 2, "rotation_pitch_so101_v1.stl"): [0.045, 0.060, 0.045],
        # J3 Elbow / Upper Arm cluster
        ("upper_arm_link", 1, "upper_arm_so101_v1.stl"): [-0.040, 0.085, 0.085],
        ("upper_arm_link", 0, "sts3215_03a_v1.stl"): [-0.025, -0.110, 0.075],  # Motor 3 pulled forward-left
        # J4 Lower Arm / Wrist Pitch cluster
        ("lower_arm_link", 0, "under_arm_so101_v1.stl"): [0.025, 0.095, 0.110],
        ("lower_arm_link", 1, "motor_holder_so101_wrist_v1.stl"): [0.055, 0.040, 0.125],
        ("lower_arm_link", 2, "sts3215_03a_v1.stl"): [0.055, -0.115, 0.120],  # Motor 4 pulled forward-right
        # J5 Wrist Roll cluster
        ("wrist_link", 1, "wrist_roll_pitch_so101_v2.stl"): [0.105, 0.080, 0.125],
        ("wrist_link", 0, "sts3215_03a_no_horn_v1.stl"): [0.105, -0.090, 0.145],  # Motor 5 pulled out
        # J6 Gripper & Jaw cluster
        ("gripper_link", 1, "wrist_roll_follower_so101_v1.stl"): [0.175, 0.045, 0.105],
        ("gripper_link", 0, "sts3215_03a_v1.stl"): [0.165, -0.090, 0.105],  # Motor 6 pulled forward from gripper body
        ("moving_jaw_so101_v1_link", 0, "moving_jaw_so101_v1.stl"): [0.245, -0.015, 0.075],
    }

    exp_parts, _ = load_urdf_parts(URDF_FILE, exp_angles, explode_offsets=explode_map)
    exp_lines = [
        (p["orig_center"], p["new_center"])
        for p in exp_parts
        if np.linalg.norm(p["new_center"] - p["orig_center"]) > 0.012
    ]
    exp_pts = np.vstack([p["mesh"].vertices for p in exp_parts])
    exp_center = (exp_pts.min(axis=0) + exp_pts.max(axis=0)) * 0.5
    cam_exp = exp_center + np.array([0.54, -0.66, 0.35])

    t1 = time.time()
    im2 = render_clean_studio(
        exp_parts,
        cam_pos=cam_exp,
        cam_target=exp_center + np.array([0.0, 0.0, -0.01]),
        width=1800,
        height=1150,
        fov_deg=32.5,
        guide_pairs=exp_lines,
        highlight_motors=True,
    )
    out2 = os.path.join(OUT_DIR, "Robo_I_Arm_3D_Exploded_Clean.png")
    im2.convert("RGB").save(out2, format="PNG", optimize=True)
    print(f"Saved {out2} in {time.time() - t1:.1f}s")


if __name__ == "__main__":
    main()
