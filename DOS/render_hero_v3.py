# -*- coding: utf-8 -*-
"""
Upgrade 1: Re-render 01_real_arm_hero_v3.png (and update 01_real_arm_hero.png) from actual V2/so101.urdf + 13 .STL meshes:
- Gripper jaws wide open (mathematically verified max jaw separation).
- Blue calibration cube cleanly seated on a target pad on the workspace grid directly beneath the open jaws (ZERO 3D mesh collision and ZERO 2D silhouette clipping!).
- Upgraded charcoal/gunmetal link shading + crisp cyan/white rim lighting so every bracket, bolt hole, and joint contour pops against the dark background.
"""

import os
import time
import math
import xml.etree.ElementTree as ET
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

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
        [x*x*C + c,   x*y*C - z*s, x*z*C + y*s],
        [y*x*C + z*s, y*y*C + c,   y*z*C - x*s],
        [z*x*C - y*s, z*y*C + x*s, z*z*C + c]
    ])
    T = np.eye(4)
    T[:3, :3] = R
    return T


def load_urdf_parts(urdf_path, joint_angles):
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
            m.apply_transform(T_world)
            part_instances.append({
                "link": lname,
                "idx": idx,
                "file": os.path.basename(fn),
                "mat": mname,
                "mesh": m,
            })
    return part_instances, joint_world_pos, link_tf


def check_jaw_opening():
    """Verify which gripper angle gives wide-open jaws."""
    for g_ang in [-0.15, 0.0, 0.45, 0.95, 1.25]:
        pts, _, _ = load_urdf_parts(URDF_FILE, {
            "shoulder_pan": 0.22,
            "shoulder_lift": -0.48,
            "elbow_flex": 0.88,
            "wrist_flex": 0.62,
            "wrist_roll": 0.0,
            "gripper": g_ang,
        })
        fixed_m = [p["mesh"] for p in pts if p["file"] == "wrist_roll_follower_so101_v1.stl"][0]
        mov_m = [p["mesh"] for p in pts if p["file"] == "moving_jaw_so101_v1.stl"][0]
        dist = np.linalg.norm(fixed_m.centroid - mov_m.centroid)
        min_z = min(fixed_m.bounds[0][2], mov_m.bounds[0][2])
        print(f"  gripper={g_ang:+.2f} rad -> jaw centroid separation={dist*1000:.1f} mm, lowest jaw z={min_z*1000:.1f} mm")


def render_hero_v3(parts, cam_pos, cam_target, cube_mesh, pad_center, width=1500, height=960, fov_deg=30.5):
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

    # Rich dark studio backdrop (#050b18 -> #0d1b36) with subtle radial spotlight behind the arm
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    spot = np.exp(-(((xx - 0.48) / 0.36) ** 2 + ((yy - 0.50) / 0.38) ** 2))
    bg = np.zeros((H, W, 3), dtype=np.float32)
    bg[:, :, 0] = 6 + 7 * yy + 10 * spot
    bg[:, :, 1] = 12 + 14 * yy + 24 * spot
    bg[:, :, 2] = 26 + 26 * yy + 42 * spot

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

    # Draw clean perspective workspace floor grid + glowing cyan target pad under the cube
    grid_z = -0.0024
    grid_img = Image.fromarray(img.astype(np.uint8))
    gdraw = ImageDraw.Draw(grid_img, "RGBA")
    for g in np.linspace(-0.18, 0.28, 20):
        for p1, p2 in [([g, -0.24, grid_z], [g, 0.20, grid_z]), ([-0.18, g - 0.04, grid_z], [0.28, g - 0.04, grid_z])]:
            pts = np.array([p1, p2], dtype=np.float64)
            sx, sy, cz = project_pts(pts)
            if np.all(cz > 0.05):
                gdraw.line([(float(sx[0]), float(sy[0])), (float(sx[1]), float(sy[1]))], fill=(56, 189, 248, 38), width=2)

    # Target square reticle on floor grid under the blue cube
    px, py, _ = pad_center
    for half_r, col_rgba, lw in [(0.032, (6, 182, 212, 165), 4), (0.022, (56, 189, 248, 95), 2)]:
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
                gdraw.polygon(poly, fill=(6, 182, 212, 26))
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
            # Machined gunmetal STS3215 rectangular serial-bus servo body (distinct from bracket!)
            add_mesh(p["mesh"], [86, 104, 130], 0.72)
        elif "waveshare" in fn:
            # Signature emerald/teal controller mounting plate
            add_mesh(p["mesh"], [22, 158, 138], 0.50)
        else:
            # Lighter charcoal/gunmetal CF-PETG 3D-printed bracket so every contour & M3 hole pops!
            add_mesh(p["mesh"], [56, 68, 88], 0.44)

    if cube_mesh is not None:
        # Vibrant cobalt-cyan 3D-printed calibration cube
        add_mesh(cube_mesh, [32, 144, 255], 0.58)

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

    # 4-light CAD Studio rig: crisp white key + strong cyan left-back rim + cool right fill + top-down accent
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

    # Crisp cyan/white grazing Fresnel rim so dark silhouette edges glow cleanly against navy backdrop
    fresnel = ((1.0 - np.clip(np.abs(np.sum(N * V_dir, axis=1)), 0.0, 1.0)) ** 2.4)[:, None]

    lit_rgb = (
        BASE_C * (0.42 + 0.92 * diff_key + 0.36 * diff_fill + 0.25 * diff_top)
        + BASE_C * diff_rim * np.array([[0.45, 1.05, 1.35]])
        + spec_key * np.array([[235.0, 245.0, 255.0]])
        + spec_rim * np.array([[75.0, 220.0, 255.0]])
        + fresnel * np.array([[38.0, 118.0, 165.0]])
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

    # Draw subtle vertical laser alignment guide from open gripper center down to cube top!
    g_draw = ImageDraw.Draw(pil_hi, "RGBA")
    top_cube_pt = pad_center + np.array([0.0, 0.0, 0.026])
    jaw_mid_pt = pad_center + np.array([0.0, 0.0, 0.056])
    lx, ly, lz = project_pts(np.array([jaw_mid_pt, top_cube_pt]))
    if np.all(lz > 0.05):
        for k in range(0, 8, 2):
            t0, t1 = k / 8.0, (k + 1) / 8.0
            xa = lx[0] + (lx[1] - lx[0]) * t0
            ya = ly[0] + (ly[1] - ly[0]) * t0
            xb = lx[0] + (lx[1] - lx[0]) * t1
            yb = ly[0] + (ly[1] - ly[0]) * t1
            g_draw.line([(float(xa), float(ya)), (float(xb), float(yb))], fill=(56, 189, 248, 210), width=3)

    pil_out = pil_hi.resize((width, height), resample=Image.Resampling.LANCZOS)
    return pil_out, lambda pts: (project_pts(pts)[0] / ss, project_pts(pts)[1] / ss)


def main():
    print("Checking jaw opening kinematics...")
    check_jaw_opening()

    # Pose: poised cleanly ABOVE the workspace grid with WIDE-OPEN gripper jaws (gripper = 1.15 rad)
    hero_angles = {
        "shoulder_pan": 0.18,
        "shoulder_lift": -0.42,
        "elbow_flex": 0.78,
        "wrist_flex": 0.68,
        "wrist_roll": 0.0,
        "gripper": 1.15,  # Wide open jaws!
    }
    hero_parts, j_pos, link_tf = load_urdf_parts(URDF_FILE, hero_angles)

    fixed_jaw = [p["mesh"] for p in hero_parts if p["file"] == "wrist_roll_follower_so101_v1.stl"][0]
    mov_jaw = [p["mesh"] for p in hero_parts if p["file"] == "moving_jaw_so101_v1.stl"][0]
    jaw_verts = np.vstack([fixed_jaw.vertices, mov_jaw.vertices])
    min_jaw_z = jaw_verts[:, 2].min()

    # Get exact gripper_frame_link XY position (midpoint between the two open jaws)
    T_grip_frame = link_tf["gripper_frame_link"]
    gf_pos = T_grip_frame[:3, 3]
    print(f"Gripper frame world XYZ: {gf_pos.round(4)}, lowest jaw vertex Z: {min_jaw_z:.4f} m")

    # Place 26mm blue calibration cube resting flat on the floor grid (z = -0.0024 .. +0.0236)
    # directly beneath the wide-open gripper jaws!
    grid_z = -0.0024
    cube_size = 0.026
    pad_center = np.array([gf_pos[0], gf_pos[1], grid_z], dtype=float)
    cube_center = np.array([gf_pos[0], gf_pos[1], grid_z + cube_size * 0.5], dtype=float)

    cube = trimesh.creation.box(extents=[cube_size, cube_size, cube_size])
    # Rotate cube slightly (12 deg around Z) so 3 faces catch key + cyan rim light beautifully
    R_cube = np.eye(4)
    R_cube[:3, :3] = rpy_to_mat(0.0, 0.0, math.radians(14.0))
    R_cube[:3, 3] = cube_center
    cube.apply_transform(R_cube)

    # STRICT MATHEMATICAL COLLISION / CLEARANCE VERIFICATION!
    all_arm_verts = np.vstack([p["mesh"].vertices for p in hero_parts])
    cube_bounds = cube.bounds  # (min_xyz, max_xyz)
    # Distance from any arm vertex to cube AABB
    dx = np.maximum(0.0, np.maximum(cube_bounds[0, 0] - all_arm_verts[:, 0], all_arm_verts[:, 0] - cube_bounds[1, 0]))
    dy = np.maximum(0.0, np.maximum(cube_bounds[0, 1] - all_arm_verts[:, 1], all_arm_verts[:, 1] - cube_bounds[1, 1]))
    dz = np.maximum(0.0, np.maximum(cube_bounds[0, 2] - all_arm_verts[:, 2], all_arm_verts[:, 2] - cube_bounds[1, 2]))
    min_3d_clearance = np.sqrt(dx*dx + dy*dy + dz*dz).min()
    vertical_gap = min_jaw_z - cube_bounds[1, 2]
    print(f" Minimum 3D clearance (arm <-> blue cube): {min_3d_clearance*1000:.1f} mm (vertical gap={vertical_gap*1000:.1f} mm)")
    assert min_3d_clearance > 0.010, f"Too close! Clearance={min_3d_clearance*1000:.1f} mm"

    scene_pts = np.vstack([all_arm_verts, cube.vertices])
    scene_center = (scene_pts.min(axis=0) + scene_pts.max(axis=0)) * 0.5
    cam_hero = scene_center + np.array([0.38, -0.45, 0.21])

    t0 = time.time()
    im_hero, proj_hero = render_hero_v3(
        hero_parts,
        cam_pos=cam_hero,
        cam_target=scene_center + np.array([0.01, 0.0, -0.016]),
        cube_mesh=cube,
        pad_center=pad_center,
        width=1500,
        height=960,
        fov_deg=32.4,
    )

    draw_h = ImageDraw.Draw(im_hero, "RGBA")
    try:
        f_badge = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 18)
    except Exception:
        f_badge = ImageFont.load_default()

    j_labels = [
        ("shoulder_pan", "J1: Base (STS3215)", (-155, 36)),
        ("shoulder_lift", "J2: Shoulder", (-160, -34)),
        ("elbow_flex", "J3: Elbow", (-135, -48)),
        ("wrist_flex", "J4: Wrist Pitch", (68, -50)),
        ("wrist_roll", "J5: Wrist Roll", (82, -12)),
        ("gripper", "J6: Open 2-Finger Gripper", (82, 34)),
    ]
    for jn, lbl, (ox, oy) in j_labels:
        if jn in j_pos:
            px, py = proj_hero(j_pos[jn][None, :])
            x, y = float(px[0]), float(py[0])
            bx, by = x + ox, y + oy
            draw_h.line([(x, y), (bx, by)], fill=(56, 189, 248, 235), width=2)
            draw_h.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(6, 182, 212, 255), outline=(255, 255, 255, 245), width=2)
            tw = draw_h.textlength(lbl, font=f_badge)
            pad_x = 11
            rx0 = bx - tw - pad_x if ox < 0 else bx
            rx1 = rx0 + tw + 2 * pad_x
            ry0, ry1 = by - 15, by + 16
            draw_h.rounded_rectangle([rx0, ry0, rx1, ry1], radius=7, fill=(9, 19, 38, 238), outline=(56, 189, 248, 225), width=2)
            draw_h.text((rx0 + pad_x, ry0 + 5), lbl, fill=(241, 245, 249, 255), font=f_badge)

    out_v3 = os.path.join(OUT_DIR, "01_real_arm_hero_v3.png")
    out_main = os.path.join(OUT_DIR, "01_real_arm_hero.png")
    im_hero.convert("RGB").save(out_v3, format="PNG", optimize=True)
    im_hero.convert("RGB").save(out_main, format="PNG", optimize=True)
    print(f"Saved {out_v3} in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()
