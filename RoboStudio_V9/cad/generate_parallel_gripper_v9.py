"""
RoboStudio V9 — Parallel Dual-Rack Gripper Adapted for SO-101 Bare-PCB Wrist Camera + M3 <= 15mm Hardware.

Upgrades ggao50/SO101-Parallel-Gripper in 4 key ways (ZERO extra hardware purchases!):
  1. 05_Cameraplate_V9_WristCam.stl:
     - Replaces the incompatible M2 square camera plate with a gusseted horizontal 8.16 mm Dual-M3 shelf
       (with underside captive M3 hex-nut pockets) that accepts our exact custom Wrist Camera Stand:
       wrist_cam_stand/01_SO101_Wrist_Base_Plate.stl + 02_SO101_Pan_Tilt_Riser.stl + 03_CamPCB_Tilt_Cradle.stl.
     - Replaces the 4x 4.2 mm heat-set insert holes with 3.4 mm M3 bores + captive M3 hex-nut bosses
       (with the right-side pair shifted +2.25 mm outward to X=+39.5 mm for 4.3 mm clean servo clearance).
  2. 06_Connectorplate_V9_M3.stl:
     - Matches the 3.4 mm M3 bores & +39.5 mm right ears with 2.0 mm counterbore seats (fits M3 x 12..15 mm).
  3. 07/08_TPU_Soft_Grip_Sleeve_{Left,Right}.stl (OPTIONAL TPU 95A print):
     - Form-fitted slip-on ribbed sleeves molded cleanly via boolean subtraction from the tapered finger wedges.
  4. Re-orients every printable STL onto its lowest-overhang, flat Z=0 bed posture for clean printing.

Outputs watertight STLs into d:/projekt/ARM/RoboStudio_V9/cad/so101_parallel_gripper_v9/
and generates step-by-step exploded + assembled visual guides in SCRATCH_DIR.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import manifold3d as m3d
import numpy as np
import trimesh
from PIL import Image, ImageDraw

from solid_render import render_solid_cad
from generate_wrist_cam_stand import (
    M3_CLEAR_R,
    M3_HEAD_R,
    M3_NUT_AF,
    M3_NUT_H,
    WRIST_HOLE_PITCH,
    build_pcb_mockup,
    cyl_z,
    hex_prism,
    rounded_rect_2d,
    to_trimesh,
)

SRC_STL_DIR = Path(__file__).resolve().parent / "so101_parallel_gripper" / "STL"
WRIST_CAM_DIR = Path(__file__).resolve().parent / "wrist_cam_stand"
OUT_DIR = Path(__file__).resolve().parent / "so101_parallel_gripper_v9"
SCRATCH_DIR = Path(r"C:\Users\VOIDSTORE\.gemini\antigravity\brain\44278e10-0e06-4d8e-9520-202e46843c31\scratch")

# Corner bolt positions linking Connectorplate <-> Cameraplate (X=+37.25 shifted +2.25 -> +39.5 for clean servo clearance)
CORNER_BOLTS_XY = [(-15.75, -12.0), (-15.75, 12.0), (39.50, -12.0), (39.50, 12.0)]
OLD_RIGHT_BOLTS_XZ = [(37.25, -12.0), (37.25, 12.0)]

# Wrist-cam shelf coordinates on Cameraplate (horizontal Z=42..48, X centered=0, Y centered=+26.0)
SHELF_Z0 = 42.0
SHELF_THK = 6.0
SHELF_CY = 26.0


def box(dx: float, dy: float, dz: float, x0: float = 0.0, y0: float = 0.0, z0: float = 0.0) -> m3d.Manifold:
    return m3d.Manifold.cube([dx, dy, dz]).translate((x0, y0, z0))


def load_manifold(stl_path: Path) -> m3d.Manifold:
    tm = trimesh.load(stl_path)
    mesh = m3d.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32),
    )
    man = m3d.Manifold(mesh)
    assert man.status() == m3d.Error.NoError, f"Non-manifold import on {stl_path}: {man.status()}"
    return man


def cyl_y(r: float, length: float, y0: float, xz: Tuple[float, float], segs: int = 28) -> m3d.Manifold:
    """Cylinder along +Y starting at y=y0."""
    return (
        m3d.Manifold.cylinder(length, r, r, segs)
        .rotate([-90, 0, 0])
        .translate((xz[0], y0, xz[1]))
    )


def hex_y(af: float, depth: float, y0: float, xz: Tuple[float, float]) -> m3d.Manifold:
    """Hexagon prism along +Y starting at y=y0 (flat face aligned along X)."""
    return (
        hex_prism(af, depth)
        .rotate([-90, 0, 0])
        .translate((xz[0], y0, xz[1]))
    )


def build_cameraplate_v9() -> m3d.Manifold:
    """
    Modified Cameraplate in assembly coordinates (X=width, Y=depth back->front, Z=up):
      - Removes upper angled M2 plate (Z > 44 mm)
      - Adds gusseted horizontal mounting shelf (Z=42..48 mm) for wrist_cam_stand/01_SO101_Wrist_Base_Plate.stl
        with exact 8.16 mm dual M3 bores + underside captive M3 hex-nut slots
      - Converts the 4 corner holes to 3.4 mm M3 bores + captive M3 hex-nut bosses (with right holes shifted to X=39.5)
    """
    cam = load_manifold(SRC_STL_DIR / "Parallel Jaw Gripper - cameraplate.stl")

    # 1. Trim off original angled M2 upper arm above Z = 43.0 mm
    cut_top = box(100.0, 80.0, 120.0, -50.0, -20.0, 43.0)
    cam -= cut_top

    # 2. Horizontal Wrist-Cam Shelf (Z = 42.0..48.0, X = -14.5..+14.5, Y = 11.5..40.27)
    shelf = (
        rounded_rect_2d(29.0, 28.8, 3.0)
        .extrude(SHELF_THK)
        .translate((0.0, 25.9, SHELF_Z0))
    )
    # Two crisp 45-deg triangular structural support gussets beneath shelf (X = +-12.0) -> zero-support print on Y=40.27!
    ribs = []
    for sx in (-12.0, 12.0):
        rib = m3d.Manifold.batch_hull([
            box(5.0, 2.0, 2.0, sx - 2.5, 38.27, 20.0),
            box(5.0, 27.0, 2.0, sx - 2.5, 13.27, 42.0),
            box(5.0, 2.0, 22.0, sx - 2.5, 38.27, 22.0),
        ])
        ribs.append(rib)
    # Full rear neck spine tying both gussets cleanly down to main Cameraplate body (Z=15..42)
    spine = box(29.0, 3.0, 28.0, -14.5, 37.27, 15.0)

    body = cam + shelf + ribs[0] + ribs[1] + spine

    # 3. Bore 2x M3 holes spaced 8.16 mm apart at Y = SHELF_CY (26.0) + underside M3 nut slots open to Z < 42
    for hx in (-WRIST_HOLE_PITCH / 2.0, WRIST_HOLE_PITCH / 2.0):
        body -= cyl_z(M3_CLEAR_R, SHELF_THK + 2.0, SHELF_Z0 - 1.0, (hx, SHELF_CY))
        # Captive M3 hex nut recess open from below (Z = 41.8..44.6)
        body -= hex_prism(M3_NUT_AF + 0.25, M3_NUT_H + 0.5).translate((hx, SHELF_CY, SHELF_Z0 - 0.1))

    # 4. Corner M3 upgrade:
    # Fill old 4.2 mm holes at BOTH old locations + shift right ears +2.5 mm wider so X=39.5 has clean flange & nut pocket
    for ox, oz in [(-15.75, -12.0), (-15.75, 12.0)] + OLD_RIGHT_BOLTS_XZ:
        body += cyl_y(2.4, 3.0, 37.27, (ox, oz))
    for rx, rz in [(39.50, -12.0), (39.50, 12.0)]:
        ear_ext = cyl_y(4.5, 3.0, 37.27, (rx, rz))
        bridge = box(5.5, 3.0, 9.0, 35.0, 37.27, rz - 4.5)
        body += ear_ext + bridge

    # Add 4 captive M3 hex-nut bosses on the front (-Y) face (Y = 34.2..37.3) with zero collision with servo casing (X<=35.2)
    for bx, bz in CORNER_BOLTS_XY:
        nut_boss = hex_y(M3_NUT_AF + 2.6, 3.2, 34.2, (bx, bz))
        body += nut_boss
        body -= cyl_y(M3_CLEAR_R, 7.5, 33.8, (bx, bz))
        # Hex pocket open forward (-Y: Y = 34.1..37.0) so M3 nut drops cleanly into pocket
        body -= hex_y(M3_NUT_AF + 0.2, M3_NUT_H + 0.4, 34.1, (bx, bz))

    return body


def build_connectorplate_v9() -> m3d.Manifold:
    """
    Modified Connectorplate matching Cameraplate V9:
      - Plugs 4.2 mm holes -> 3.4 mm M3 bores + 2.0 mm counterbore seats at Y = 48.27
      - Widens right bolt bosses to X = +39.50 so all 4x M3 x 12..15 mm bolts clamp straight into Cameraplate nuts
    """
    con = load_manifold(SRC_STL_DIR / "Parallel Jaw Gripper - connectorplate.stl")

    # Extend right ears to cover X = +39.50 cleanly (from Y=40.27 to Y=50.27)
    for rz in (-12.0, 12.0):
        ear = cyl_y(4.6, 10.0, 40.27, (39.50, rz))
        tie = box(6.5, 10.0, 9.2, 34.0, 40.27, rz - 4.6)
        con += ear + tie

    # Fill all 4 original 4.2 mm holes
    for ox, oz in [(-15.75, -12.0), (-15.75, 12.0)] + OLD_RIGHT_BOLTS_XZ:
        con += cyl_y(2.5, 10.0, 40.27, (ox, oz))

    # Bore clean 3.4 mm M3 clearance + 2.0 mm counterbore seats (bolt head at Y = 48.27 -> 34.5 nut bottom = 13.77 mm!)
    for bx, bz in CORNER_BOLTS_XY:
        con -= cyl_y(M3_CLEAR_R, 11.0, 39.8, (bx, bz))
        con -= cyl_y(M3_HEAD_R, 2.5, 48.27, (bx, bz))

    return con


def build_tpu_grip_sleeve(side: str = "left") -> m3d.Manifold:
    """
    Optional TPU 95A Slip-On Soft Gripper Sleeve form-fitted to Left/Right Rack Finger wedges (Y = -85.2..-44.0).
    Uses pure constructive hull wedges matching the exact measured 1:4 slope of the blade (+0.20 mm slip fit)
    plus 5 horizontal sawtooth grip ribs protruding 1.4 mm from the inner clamping face. Zero glue, zero screws!
    """
    assert side in ("left", "right")
    sgn = -1.0 if side == "left" else 1.0  # sgn=-1: blade is -X side of clamping plane X_in=-49.40
    x_in = sgn * 49.40
    wall = 1.8
    clr = 0.20

    def blade_thick(y: float) -> float:
        return 1.90 + 0.25 * (y + 85.0)

    def blade_hz(y: float) -> float:
        return 4.20 + 0.378 * (y + 85.0)

    def wedge_slab(y0: float, y1: float, pad_x: float, pad_z: float) -> m3d.Manifold:
        def sec_box(y: float, dy: float) -> m3d.Manifold:
            t = blade_thick(y)
            hz = blade_hz(y) + pad_z
            xa = x_in - sgn * pad_x
            xb = x_in + sgn * (t + pad_x)
            return box(abs(xb - xa), dy, 2.0 * hz, min(xa, xb), y, -hz)
        return m3d.Manifold.batch_hull([sec_box(y0, 1.0), sec_box(y1, 1.0)])

    # Closed-nose outer shell (Y=-87.0..-44.0) minus hollow cavity open cleanly at Y=-43.0
    outer_shell = wedge_slab(-87.0, -44.0, wall + clr, wall + clr)
    inner_cav = wedge_slab(-85.0, -42.5, clr, clr)
    sleeve = outer_shell - inner_cav

    # Add 5 horizontal high-friction rubber grip ribs protruding 1.4 mm inward (toward center X=0)
    x_face = x_in - sgn * (wall + clr)
    for y_rib in (-82.5, -75.0, -67.5, -60.0, -52.5):
        hz_rib = max(3.5, blade_hz(y_rib) - 0.5)
        hz_tip = max(2.2, hz_rib - 1.2)
        x_b0, x_b1 = min(x_face, x_face + sgn * 0.6), max(x_face, x_face + sgn * 0.6)
        x_t0, x_t1 = min(x_face, x_face - sgn * 1.4), max(x_face, x_face - sgn * 1.4)
        rib = m3d.Manifold.batch_hull([
            box(abs(x_b1 - x_b0), 3.4, 2.0 * hz_rib, x_b0, y_rib - 1.7, -hz_rib),
            box(abs(x_t1 - x_t0), 1.4, 2.0 * hz_tip, x_t0, y_rib - 0.7, -hz_tip),
        ])
        sleeve += rib

    return sleeve


def orient_for_bed(sol: m3d.Manifold, rot_deg: Tuple[float, float, float]) -> Tuple[m3d.Manifold, trimesh.Trimesh]:
    oriented = sol.rotate(list(rot_deg))
    tm = to_trimesh(oriented)
    z0 = float(tm.bounds[0][2])
    oriented = oriented.translate((0.0, 0.0, -z0))
    tm.apply_translation([0.0, 0.0, -z0])
    return oriented, tm


def render_scene(items: List[Tuple[trimesh.Trimesh, Tuple[int, int, int]]], title: str, out_path: Path, mode: str = "ISO", annotations: List[Tuple[np.ndarray, str, Tuple[int, int, int]]] | None = None, size: int = 1000) -> None:
    def proj(v: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        if mode == "YZ":
            return v[:, 1], v[:, 2]
        elif mode == "XZ":
            return v[:, 0], v[:, 2]
        elif mode == "XY":
            return v[:, 0], v[:, 1]
        az, el = np.deg2rad(38.0), np.deg2rad(22.0)
        x, y, z = v[:, 0], v[:, 1], v[:, 2]
        return -x * np.cos(az) + y * np.sin(az), (-x * np.sin(az) - y * np.cos(az)) * np.sin(el) + z * np.cos(el)

    pts = [proj(m.vertices) for m, _ in items]
    ua = np.concatenate([u for u, _ in pts])
    va = np.concatenate([v for _, v in pts])
    span = max(float(np.ptp(ua)), float(np.ptp(va)), 1.0) * 1.18
    uc, vc = float((ua.min() + ua.max()) / 2.0), float((va.min() + va.max()) / 2.0)

    img = Image.new("RGB", (size, size), (15, 19, 25))
    draw = ImageDraw.Draw(img)
    to_px = lambda u, v: ((u - uc) / span * size + size / 2.0, size / 2.0 - (v - vc) / span * size)

    # Scale bar
    p0 = to_px(uc - span * 0.43, vc - span * 0.45)
    p1 = to_px(uc - span * 0.43 + 20.0, vc - span * 0.45)
    draw.line([p0, p1], fill=(230, 230, 230), width=3)
    draw.text((p0[0], p0[1] - 18), f"20 mm | {title}", fill=(230, 230, 230))

    for (mesh, col), (u, v) in zip(items, pts):
        edges = mesh.edges_unique
        step = 1 if len(edges) < 9000 else 2
        for a, b in edges[::step]:
            draw.line([to_px(u[a], v[a]), to_px(u[b], v[b])], fill=col, width=1)

    if annotations:
        for pos3, txt, col in annotations:
            pu, pv = proj(pos3.reshape(1, 3))
            px, py = to_px(float(pu[0]), float(pv[0]))
            draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=col)
            draw.text((px + 8, py - 7), txt, fill=col)

    img.save(out_path)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    m_back = load_manifold(SRC_STL_DIR / "Parallel Jaw Gripper - backplate.stl")
    m_left = load_manifold(SRC_STL_DIR / "Parallel Jaw Gripper - leftgripper.stl")
    m_right = load_manifold(SRC_STL_DIR / "Parallel Jaw Gripper - rightgripper.stl")
    m_pinion = load_manifold(SRC_STL_DIR / "Parallel Jaw Gripper - pinion.stl")
    m_cam_v9 = build_cameraplate_v9()
    m_con_v9 = build_connectorplate_v9()
    m_tpu_l = build_tpu_grip_sleeve("left")
    m_tpu_r = build_tpu_grip_sleeve("right")

    # Orient each STL into its flattest, lowest-overhang print orientation on Z=0
    export_specs = [
        ("01_Backplate_Main.stl", m_back, (0.0, -90.0, 0.0), 1),
        ("02_Left_Rack_Finger.stl", m_left, (-90.0, 0.0, 0.0), 1),
        ("03_Right_Rack_Finger.stl", m_right, (-90.0, 0.0, 0.0), 1),
        ("04_Center_Pinion_Gear.stl", m_pinion, (90.0, 0.0, 0.0), 1),
        ("05_Cameraplate_V9_WristCam.stl", m_cam_v9, (-90.0, 0.0, 0.0), 1),
        ("06_Connectorplate_V9_M3.stl", m_con_v9, (0.0, 0.0, 0.0), 1),
        ("07_TPU_GripSleeve_Left.stl", m_tpu_l, (90.0, 0.0, 0.0), 1),
        ("08_TPU_GripSleeve_Right.stl", m_tpu_r, (90.0, 0.0, 0.0), 1),
    ]

    for fname, man, rot, qty in export_specs:
        _, tm = orient_for_bed(man, rot)
        assert tm.is_watertight, f"{fname} is not watertight!"
        assert abs(tm.bounds[0][2]) < 0.05, f"{fname} z_min={tm.bounds[0][2]}"
        vol = man.volume() / 1000.0
        tm.export(OUT_DIR / fname)
        print(
            f"[EXPORT OK] {fname} (x{qty}): watertight={tm.is_watertight} "
            f"extents_mm={tm.extents.round(1).tolist()} z_min={tm.bounds[0][2]:.2f} vol={vol:.2f} cm3"
        )

    # Assemble full digital dry-fit (in gripper coordinate space) + Wrist Camera Stand + USB PCB
    tm_back = to_trimesh(m_back)
    tm_left = to_trimesh(m_left)
    tm_right = to_trimesh(m_right)
    tm_pinion = to_trimesh(m_pinion)
    tm_cam_v9 = to_trimesh(m_cam_v9)
    tm_con_v9 = to_trimesh(m_con_v9)
    tm_tpu_l = to_trimesh(m_tpu_l)
    tm_tpu_r = to_trimesh(m_tpu_r)

    # Load STS3215 servo & orient to match Gripper servo cavity (spline at X=0, horn facing -Y)
    sts_path = Path(r"D:\projekt\ARM\V2\assets\sts3215_03a_v1.stl")
    tm_sts = trimesh.load(sts_path)
    tm_sts.apply_scale(1000.0)
    # In sts STL: +Z is spline (+X=12.5, +Z=+20.2). Rotate Rz(180) first (spline -> -12.5), then Rx(+90) (+Z -> -Y facing Pinion!), shift (+12.5, +17.5, 0)
    tm_sts.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))
    tm_sts.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    tm_sts.apply_translation([12.5, 17.5, 0.0])

    # Load Wrist Cam Stand (01 + 02 + 03) on top of Cameraplate V9 shelf (Z=48, Y=26, facing -Y)
    rot_180z = trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1])
    M_base = trimesh.transformations.translation_matrix([0.0, SHELF_CY, SHELF_Z0 + SHELF_THK]) @ rot_180z
    M_riser = M_base @ trimesh.transformations.translation_matrix([-2.5, 14.5, 6.0])
    M_cradle = (
        M_riser
        @ trimesh.transformations.translation_matrix([0.0, 6.5, 26.0])
        @ trimesh.transformations.rotation_matrix(np.deg2rad(-125.0), [1, 0, 0])
        @ trimesh.transformations.translation_matrix([0.0, 17.0, -5.8])
    )
    w1 = trimesh.load(WRIST_CAM_DIR / "01_SO101_Wrist_Base_Plate.stl"); w1.apply_transform(M_base)
    w2 = trimesh.load(WRIST_CAM_DIR / "02_SO101_Pan_Tilt_Riser.stl"); w2.apply_transform(M_riser)
    w3 = trimesh.load(WRIST_CAM_DIR / "03_CamPCB_Tilt_Cradle.stl"); w3.apply_transform(M_cradle)
    pcb = build_pcb_mockup(); pcb.apply_translation([0.0, 0.0, 6.3]); pcb.apply_transform(M_cradle)

    # Verify clearance above backplate/jaws
    print(
        f"[CAMERA CLEARANCE] Backplate Z_max={tm_back.bounds[1][2]:.1f} | "
        f"PCB lowest Z={pcb.bounds[0][2]:.1f} | Cradle lowest Z={w3.bounds[0][2]:.1f}"
    )

    # Render Assembled views (ISO & YZ)
    assembled = [
        (tm_back, (70, 150, 240)),
        (tm_left, (200, 130, 240)),
        (tm_right, (240, 215, 85)),
        (tm_pinion, (235, 90, 90)),
        (tm_tpu_l, (60, 210, 195)),
        (tm_tpu_r, (60, 210, 195)),
        (tm_sts, (125, 135, 150)),
        (tm_cam_v9, (95, 220, 120)),
        (tm_con_v9, (240, 165, 70)),
        (w1, (85, 215, 245)),
        (w2, (115, 235, 165)),
        (w3, (245, 220, 95)),
        (pcb, (50, 240, 155)),
    ]
    render_scene(assembled, "V9 Parallel Gripper + Wrist Cam (ISO)", SCRATCH_DIR / "parallel_v9_full_iso.png", mode="ISO")
    render_scene(assembled, "V9 Parallel Gripper + Wrist Cam (Side YZ)", SCRATCH_DIR / "parallel_v9_full_yz.png", mode="YZ")

    # Render Exploded Assembly Diagram (spaced clearly along Y and Z so user sees EVERY screw & order!)
    def sh(m: trimesh.Trimesh, dy: float = 0.0, dz: float = 0.0) -> trimesh.Trimesh:
        c = m.copy(); c.apply_translation([0.0, dy, dz]); return c

    exploded = [
        (sh(tm_tpu_l, -55.0, 0.0), (60, 210, 195)),
        (sh(tm_tpu_r, -55.0, 0.0), (60, 210, 195)),
        (sh(tm_left, -25.0, 0.0), (200, 130, 240)),
        (sh(tm_right, -25.0, 0.0), (240, 215, 85)),
        (sh(tm_pinion, -12.0, 0.0), (235, 90, 90)),
        (sh(tm_back, 10.0, 0.0), (70, 150, 240)),
        (sh(tm_sts, 45.0, 0.0), (145, 155, 170)),
        (sh(tm_cam_v9, 85.0, 0.0), (95, 220, 120)),
        (sh(tm_con_v9, 135.0, 0.0), (240, 165, 70)),
        (sh(w1, 85.0, 32.0), (85, 215, 245)),
        (sh(w2, 85.0, 58.0), (115, 235, 165)),
        (sh(w3, 85.0, 82.0), (245, 220, 95)),
        (sh(pcb, 85.0, 92.0), (50, 240, 155)),
    ]
    annots = [
        (np.array([-50.0, -135.0, 0.0]), "7. TPU Sleeves (optional)", (60, 210, 195)),
        (np.array([-55.0, -65.0, -25.0]), "4. Left/Right Racks", (220, 180, 240)),
        (np.array([0.0, -16.0, 14.0]), "3. Pinion (horn screws)", (235, 90, 90)),
        (np.array([0.0, 10.0, -40.0]), "2. Backplate (4x M2)", (70, 150, 240)),
        (np.array([12.0, 67.0, -22.0]), "STS3215 Servo", (180, 190, 205)),
        (np.array([0.0, 125.0, -20.0]), "1. Cameraplate V9 (4x M3x12-15)", (95, 220, 120)),
        (np.array([0.0, 185.0, -16.0]), "Connector -> Wrist Horn", (240, 165, 70)),
        (np.array([0.0, 110.0, 92.0]), "5. Wrist Base (2x M3x8-10)", (85, 215, 245)),
        (np.array([0.0, 110.0, 165.0]), "6. Cam Cradle (3x M3x8)", (50, 240, 155)),
    ]
    render_scene(exploded, "EXPLODED ASSEMBLY (Steps 1 -> 7)", SCRATCH_DIR / "parallel_v9_exploded_yz.png", mode="YZ", annotations=annots)
    render_scene(exploded, "EXPLODED ASSEMBLY (ISO)", SCRATCH_DIR / "parallel_v9_exploded_iso.png", mode="ISO", annotations=annots)
    render_solid_cad(
        assembled,
        SCRATCH_DIR / "parallel_v9_solid_iso.png",
        title="Parallel Gripper V9 + Wrist Cam + TPU (Solid CAD)",
        az_deg=-52.0,
        el_deg=24.0,
    )
    render_solid_cad(
        exploded,
        SCRATCH_DIR / "parallel_v9_solid_exploded.png",
        title="Parallel Gripper V9 Exploded Assembly (Steps 1 -> 7)",
        az_deg=-58.0,
        el_deg=20.0,
        annotations=annots,
    )
    print("[RENDER OK] Saved solid + exploded diagrams to scratch directory.")


if __name__ == "__main__":
    main()
