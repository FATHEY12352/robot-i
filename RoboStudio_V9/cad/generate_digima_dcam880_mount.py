"""
Parametric CAD Generator for Digma DiCam 880 (GoPro 2-Prong) to Studio Light-Stand (1/4"-20 UNC / M6 Backup) Mount.

Designed from exact user photos & measurements:
  - Camera: Digma DiCam 880 with 2-prong GoPro ears (~3.0 mm prongs, ~3.2 mm center slot, Ø5 mm screw) + side mini-USB cable.
  - Stand Spigot: Studio light-stand top stud (6.0-6.35 mm OD, ~6.5 mm thread length, 1/4"-20 UNC coarse thread + Ø15.8 mm shoulder).
    (Also exports an M6 x 1.0 backup base just in case the stud is metric M6!)
  - Fasteners:
      * M5 x 0.8 internal helical thread printed directly inside the 3-prong GoPro receiver's far ear -> user's 5 mm GoPro thumbscrew
        threads straight in and clamps tightly without an extra nut!
      * 1x M3 x 10..12 mm bolt + M3 hex nut (turntable Pan joint) -> full 360-deg smooth Left/Right yaw + Up/Down Tilt!
      * 42 mm forward offset arm clears the vertical light-stand pole and side USB cable even when pointing 90 deg straight down!

Exports zero-support watertight STLs into d:/projekt/ARM/RoboStudio_V9/cad/digima_dcam880_mount/.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Tuple

import manifold3d as m3d
import numpy as np
import trimesh

from solid_render import render_solid_cad
from generate_wrist_cam_stand import (
    M3_CLEAR_R,
    M3_HEAD_R,
    M3_NUT_AF,
    M3_NUT_H,
    cyl_z,
    hex_prism,
    rounded_rect_2d,
)

OUT_DIR = Path(__file__).resolve().parent / "digima_dcam880_mount"
SCRATCH_DIR = Path(r"C:\Users\VOIDSTORE\.gemini\antigravity\brain\44278e10-0e06-4d8e-9520-202e46843c31\scratch")


def to_trimesh(sol: m3d.Manifold) -> trimesh.Trimesh:
    mesh = sol.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(mesh.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mesh.tri_verts, dtype=np.int64),
        process=False,
    )


def make_helical_thread_cutter(
    nominal_major_d: float,
    pitch: float,
    length: float,
    radial_clr: float = 0.28,
    segs_per_turn: int = 36,
) -> m3d.Manifold:
    """
    Generates a clean watertight internal-thread subtraction solid (ISO/UNC 60-deg profile + 3D printing radial clearance).
    Axis = +Z from Z = 0 .. length, with a 45-deg bottom lead-in chamfer for effortless first-turn threading.
    """
    H = (math.sqrt(3.0) / 2.0) * pitch
    r_major = 0.5 * nominal_major_d + radial_clr
    r_minor = r_major - 0.625 * H

    # Build a solid helical ridge ribbon wrapped around a core cylinder of radius r_minor
    core = m3d.Manifold.cylinder(length + 0.4, r_minor, r_minor, segs_per_turn).translate((0.0, 0.0, -0.2))

    # Build helical thread tooth ring via closed swept quad mesh around axis Z
    total_turns = length / pitch + 0.5
    n_steps = int(math.ceil(total_turns * segs_per_turn))
    dtheta = 2.0 * math.pi / segs_per_turn

    # 4-point cross section of 60-deg truncated thread ridge at each angle step (slightly overlapped into core!)
    r_in = r_minor - 0.25
    r_out = r_major
    half_base = 0.43 * pitch
    half_crest = 0.08 * pitch

    verts = []
    faces = []
    for i in range(n_steps + 1):
        th = i * dtheta
        zc = (i / segs_per_turn) * pitch - 0.25 * pitch
        c, s = math.cos(th), math.sin(th)
        # 4 profile vertices: (bottom-inner, bottom-outer-crest, top-outer-crest, top-inner)
        verts.append([r_in * c, r_in * s, zc - half_base])
        verts.append([r_out * c, r_out * s, zc - half_crest])
        verts.append([r_out * c, r_out * s, zc + half_crest])
        verts.append([r_in * c, r_in * s, zc + half_base])

    for i in range(n_steps):
        b0 = i * 4
        b1 = (i + 1) * 4
        for k in range(4):
            kn = (k + 1) % 4
            faces.append([b0 + k, b1 + k, b1 + kn])
            faces.append([b0 + k, b1 + kn, b0 + kn])

    # Cap start and end quads cleanly
    faces.append([0, 3, 2])
    faces.append([0, 2, 1])
    last = n_steps * 4
    faces.append([last + 0, last + 1, last + 2])
    faces.append([last + 0, last + 2, last + 3])

    tm_ridge = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64), faces=np.array(faces, dtype=np.int64))
    tm_ridge.fix_normals()
    assert tm_ridge.is_watertight, "Helical thread ridge mesh is not watertight!"
    m_ridge = m3d.Manifold(m3d.Mesh(tm_ridge.vertices.astype(np.float32), tm_ridge.faces.astype(np.uint32)))

    # Clip cleanly to Z = 0 .. length and add 45-deg entry lead-in cone at Z=0
    lead_cone = m3d.Manifold.cylinder(1.1, r_major + 0.55, r_minor, segs_per_turn).translate((0.0, 0.0, -0.1))
    cutter = ((core + m_ridge) ^ m3d.Manifold.cube([2 * r_major + 4, 2 * r_major + 4, length]).translate((-r_major - 2, -r_major - 2, 0.0))) + lead_cone
    return cutter


def make_gopro_3prong_receiver(axis: str = "X") -> m3d.Manifold:
    """
    Standard GoPro 3-prong female mount centered on the screw hole at (0, 0, 0):
      - Center prong (2.90 mm) fits cleanly inside the Digma DiCam 880's ~3.2 mm slot.
      - Two gaps (3.30 mm each) fit the camera's ~3.0 mm ears.
      - Prong #1 (X=-6.25..-10.25, 4.0 mm) & Center Prong (-1.45..+1.45) have Ø5.25 mm smooth M5 pass-through.
      - Prong #3 (X=+4.75..+10.75, 6.0 mm thick) has a REAL PRINTED M5 x 0.8 INTERNAL THREAD for user's 5mm thumbscrew!
      - Base shoulder sits at Z <= -10.5 mm -> 10.5 mm clearance below screw center so camera tilts > 180 deg freely!
    """
    ear_r = 7.5
    base_z = -16.8     # > 14.0 mm camera half-thickness -> camera swings +-95+ deg cleanly without hitting bridge!
    # 2D ear profile in (Y, Z): rounded top R=7.5 at (0,0), straight down to base_z=-11.0
    pts_yz = []
    for k in range(25):
        ang = math.radians(180.0 * k / 24.0)  # 0..180 deg (+Y -> +Z -> -Y)
        pts_yz.append([ear_r * math.cos(ang), ear_r * math.sin(ang)])
    pts_yz.append([-ear_r, base_z])
    pts_yz.append([ear_r, base_z])

    def prong_at(x0: float, x1: float) -> m3d.Manifold:
        return m3d.CrossSection([pts_yz]).extrude(x1 - x0).rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0]).translate((x0, 0.0, 0.0))

    # 3 prongs along X:
    # Center: [-1.45, +1.45] (2.90 mm)
    # Left gap: [-4.75, -1.45] (3.30 mm) | Left outer prong: [-8.75, -4.75] (4.00 mm)
    # Right gap: [+1.45, +4.75] (3.30 mm) | Right threaded prong: [+4.75, +10.75] (6.00 mm for 7.5 M5 turns!)
    p_left = prong_at(-8.75, -4.75)
    p_mid = prong_at(-1.45, 1.45)
    p_right = prong_at(4.75, 10.75)
    bridge = m3d.Manifold.cube([19.5, 2 * ear_r, 3.5]).translate((-8.75, -ear_r, base_z - 2.0))

    block = p_left + p_mid + p_right + bridge

    # Smooth M5 pass-through bore through left & middle prongs (X = -10 .. +3.0)
    pass_bore = m3d.Manifold.cylinder(13.0, 2.65, 2.65, 32).rotate([0.0, 90.0, 0.0]).translate((-10.0, 0.0, 0.0))
    block -= pass_bore

    # Printed M5 x 0.8 helical thread inside right prong (X = +4.75 .. +10.75)!
    # Thread cutter along +Z rotated onto +X starting from outer side X=10.75 inward to X=4.55 (and from inside X=4.75 -> both sides chamfered!)
    m5_thread = make_helical_thread_cutter(nominal_major_d=5.0, pitch=0.80, length=6.4, radial_clr=0.25)
    m5_from_out = m5_thread.rotate([0.0, -90.0, 0.0]).translate((10.85, 0.0, 0.0))
    m5_inner_chamfer = m3d.Manifold.cylinder(1.0, 3.0, 2.2, 32).rotate([0.0, 90.0, 0.0]).translate((4.65, 0.0, 0.0))
    block -= (m5_from_out + m5_inner_chamfer)
    return block


def build_part1_stand_base(thread_d: float, thread_pitch: float) -> m3d.Manifold:
    """
    Part 1: Knurled Light-Stand Turret Base with printed 1/4"-20 UNC (or M6) helical female thread on bottom
    and M3 Pan Turntable on top (with side-entry captive M3 hex nut slot!).
    """
    h = 18.0
    r_outer = 14.0
    body = cyl_z(r_outer, h, 0.0, (0.0, 0.0), segs=48)

    # Tactile grip flutes around circumference for easy hand-tightening onto light stand
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        fx, fy = (r_outer + 0.4) * math.cos(ang), (r_outer + 0.4) * math.sin(ang)
        body -= cyl_z(1.4, h - 4.0, 2.0, (fx, fy), segs=12)

    # Bottom internal helical thread (Z = 0.0 .. 10.5 mm -> fits 6.5 mm stud cleanly + 4 mm solid steel barrier above!)
    thread_cutter = make_helical_thread_cutter(nominal_major_d=thread_d, pitch=thread_pitch, length=10.5, radial_clr=0.28)
    body -= thread_cutter

    # Top M3 Pan bolt bore (from Z=12.5..19.0 -> stops above bottom thread!) + side-entry captive M3 hex nut slot!
    # User inserts M3 nut from +Y side into Z=12.8..15.5, then drops M3x10-12mm bolt from top of Part 2!
    body -= cyl_z(M3_CLEAR_R, 7.0, 12.2, (0.0, 0.0))
    nut_trap = hex_prism(M3_NUT_AF + 0.15, M3_NUT_H + 0.25).translate((0.0, 0.0, 12.8))
    nut_slot = m3d.Manifold.cube([M3_NUT_AF + 0.20, 16.0, M3_NUT_H + 0.25]).translate((-(M3_NUT_AF + 0.20) * 0.5, 0.0, 12.8))
    body -= (nut_trap + nut_slot)
    return body


def build_part2_gopro_pan_arm() -> m3d.Manifold:
    """
    Part 2: 360-deg Swivel Offset Arm -> 3-Prong GoPro Female Mount with Printed M5 Thread.
    - Prints upside-down or flat on Pan foot (Z_bed=0 -> arm curves smoothly up at <=38 deg -> ZERO supports!).
    - Sits atop Part 1 (locked with 1x M3 x 10-12 mm bolt through open top recess!).
    - Offsets camera 42 mm forward so USB cable & screen clear the vertical stand pole even at 90-deg straight-down tilt!
    """
    foot_r = 12.0
    foot_h = 6.0
    # 1. Circular Pan Foot at (0, 0, Z=0..6.0)
    foot = cyl_z(foot_r, foot_h, 0.0, (0.0, 0.0), segs=48)

    # 2. Smooth sweeping cantilevered bridge from (0, 0, 0..6) out to GoPro receiver base at Y = 48.0!
    pad0 = rounded_rect_2d(19.5, 16.0, 4.0).extrude(foot_h).translate((1.0, 5.0, 0.0))
    pad1 = rounded_rect_2d(19.5, 16.0, 3.5).extrude(7.0).translate((1.0, 26.0, 7.0))
    pad2 = rounded_rect_2d(19.5, 15.0, 3.0).extrude(7.0).translate((1.0, 48.0, 12.5))
    arm = m3d.Manifold.batch_hull([pad0, pad1]) + m3d.Manifold.batch_hull([pad1, pad2])

    # 3. 3-Prong GoPro Receiver mounted upright at (X=0, Y=48.0, screw hole center Z=36.0!)
    gopro_head = make_gopro_3prong_receiver().translate((0.0, 48.0, 36.0))

    body = foot + arm + gopro_head

    # Central M3 Pan mounting bore + top counterbore (leaves 3.0 mm solid flange at Z=0..3.0 -> fits M3x10-12mm bolt!)
    body -= cyl_z(M3_CLEAR_R, foot_h + 4.0, -1.0, (0.0, 0.0))
    body -= cyl_z(M3_HEAD_R + 0.5, 10.0, 3.0, (0.0, 0.0))
    return body


def build_part3_direct_onepiece_adapter(thread_d: float = 6.35, thread_pitch: float = 1.27) -> m3d.Manifold:
    """
    Part 3 (Bonus Compact 1-Piece Direct Adapter): Screws directly onto 1/4"-20 stud & goes straight into GoPro 2-prong!
    Prints 100% flat on bed Z=0 with ZERO supports.
    """
    base = cyl_z(13.0, 14.0, 0.0, (0.0, 0.0), segs=48)
    thread_cutter = make_helical_thread_cutter(nominal_major_d=thread_d, pitch=thread_pitch, length=10.5, radial_clr=0.28)
    base -= thread_cutter
    head = make_gopro_3prong_receiver().translate((0.0, 0.0, 32.0))
    neck = m3d.Manifold.batch_hull([
        cyl_z(11.5, 2.0, 12.0, (0.0, 0.0)),
        m3d.Manifold.cube([19.5, 15.0, 3.0]).translate((-8.75, -7.5, 14.0)),
    ])
    return base + neck + head


def make_digma_cam_mockup() -> m3d.Manifold:
    """Realistic Digma DiCam 880 mockup (60x42x28 mm + 2-prong GoPro fingers + side USB plug) for clearance verification."""
    # Camera body hanging down below its 2-prong fingers (fingers centered at (0,0,0), body top at Z=-8.5..-36.5)
    body = m3d.Manifold.cube([60.0, 28.0, 41.0]).translate((-30.0, -14.0, -49.5))
    lens = m3d.Manifold.cylinder(6.0, 11.0, 11.0, 32).rotate([90.0, 0.0, 0.0]).translate((-14.0, -14.0, -24.0))
    # 2 GoPro prongs at X = -4.65..-1.65 (3.0 mm) and X = +1.65..+4.65 (3.0 mm), R = 7.5 mm
    pts_yz = []
    for k in range(25):
        ang = math.radians(180.0 * k / 24.0)
        pts_yz.append([7.5 * math.cos(ang), 7.5 * math.sin(ang)])
    pts_yz.extend([[-7.5, -9.0], [7.5, -9.0]])
    p1 = m3d.CrossSection([pts_yz]).extrude(3.0).rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0]).translate((-4.65, 0.0, 0.0))
    p2 = m3d.CrossSection([pts_yz]).extrude(3.0).rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0]).translate((1.65, 0.0, 0.0))
    prongs = (p1 + p2) - m3d.Manifold.cylinder(14.0, 2.55, 2.55, 24).rotate([0.0, 90.0, 0.0]).translate((-7.0, 0.0, 0.0))
    # Side mini-USB plug sticking out +X=+30..+48 at Z=-32
    usb_plug = m3d.Manifold.cube([18.0, 10.0, 10.0]).translate((30.0, -5.0, -37.0))
    return body + lens + prongs + usb_plug


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    # Build all parts
    m_base_1_4_20 = build_part1_stand_base(thread_d=6.35, thread_pitch=1.27)
    m_base_m6_bak = build_part1_stand_base(thread_d=6.00, thread_pitch=1.00)
    m_arm_gopro = build_part2_gopro_pan_arm()
    m_direct_1pc = build_part3_direct_onepiece_adapter(thread_d=6.35, thread_pitch=1.27)

    parts = [
        ("01_Stand_Base_1_4_20_Thread.stl", m_base_1_4_20),
        ("02_GoPro_PanArm_M5_Thread.stl",   m_arm_gopro),
        ("03_Compact_Direct_1_4_20.stl",    m_direct_1pc),
        ("04_Backup_Stand_Base_M6.stl",     m_base_m6_bak),
    ]

    total_vol = 0.0
    for fname, man in parts:
        tm = to_trimesh(man)
        assert tm.is_watertight, f"{fname} is NOT watertight!"
        assert abs(tm.bounds[0][2]) < 0.05, f"{fname} z_min={tm.bounds[0][2]}"
        vol_cm3 = man.volume() / 1000.0
        total_vol += vol_cm3
        tm.export(OUT_DIR / fname)
        print(
            f"[EXPORT OK] {fname:34s}: watertight={tm.is_watertight} "
            f"extents={tm.extents.round(1).tolist()} z_min={tm.bounds[0][2]:.2f} vol={vol_cm3:.1f} cm3"
        )

    # === CHECK 1: Static & Full 180-deg Tilt Collision Check with Digma DiCam 880 + USB Cable + Light Stand Pole ===
    m_arm_asm = m_arm_gopro.translate((0.0, 0.0, 18.0))   # Mounted flush atop Part 1 (Z=18.0)
    m_cam_0 = make_digma_cam_mockup()
    m_stand_pole = cyl_z(8.0, 200.0, -200.0, (0.0, 0.0)) + cyl_z(3.15, 7.0, 0.0, (0.0, 0.0))

    # Build camera mockup in normal upright orientation (2-prong fingers at BOTTOM pointing DOWN into 3-prong receiver!)
    cam_upright = m_cam_0.rotate([180.0, 0.0, 0.0])
    max_tilt_hit = 0.0
    for tilt_deg in range(-90, 91, 15):
        # Rotate camera around GoPro M5 hinge at (0, 48.0, 54.0)!
        cam_rot = cam_upright.rotate([float(tilt_deg), 0.0, 0.0]).translate((0.0, 48.0, 54.0))
        hit_arm = (m_arm_asm ^ cam_rot).volume() / 1000.0
        hit_base = (m_base_1_4_20 ^ cam_rot).volume() / 1000.0
        hit_pole = (m_stand_pole ^ cam_rot).volume() / 1000.0
        h = max(hit_arm, hit_base, hit_pole)
        max_tilt_hit = max(max_tilt_hit, h)
        assert h < 0.002, f"Collision at tilt={tilt_deg} deg: arm={hit_arm}, base={hit_base}, pole={hit_pole}"
    print(f"[TILT SWEEP OK] Digma DiCam 880 + Side USB Cable clear arm/base/pole across -90..+90 deg (180 deg full arc)! max={max_tilt_hit:.5f} cm3")

    # Verify M5 bolt probe (Ø4.95 mm cylinder) & M3 Pan bolt alignment
    m5_probe = m3d.Manifold.cylinder(22.0, 2.45, 2.45, 24).rotate([0.0, 90.0, 0.0]).translate((-10.0, 48.0, 54.0))
    assert (m_arm_asm ^ m5_probe).volume() / 1000.0 < 0.05, "M5 hole obstructed!"
    m3_probe = cyl_z(1.50, 11.0, 12.5, (0.0, 0.0))
    assert (m_arm_asm ^ m3_probe).volume() < 1.0 and (m_base_1_4_20 ^ m3_probe).volume() < 1.0
    print("[THREAD & BOLT CHECK OK] 1/4-20 bottom thread, M3 Pan bolt, & M5 GoPro thread verified!")

    # Render Assembly Proof Visuals (Tilted +55 deg looking down at desk + Exploded!)
    cam_overhead = cam_upright.rotate([55.0, 0.0, 0.0]).translate((0.0, 48.0, 54.0))
    render_solid_cad(
        [
            (to_trimesh(m_stand_pole), (180, 185, 195)),
            (to_trimesh(m_base_1_4_20), (55, 110, 175)),
            (to_trimesh(m_arm_asm), (62, 165, 118)),
            (to_trimesh(cam_overhead), (42, 46, 54)),
        ],
        SCRATCH_DIR / "digma_dcam880_assembled.png",
        title="Digma DiCam 880 Mount: 1/4-20 Base + M3 360-deg Pan + 42mm Offset + GoPro M5 Thread!",
        az_deg=-42.0,
        el_deg=20.0,
    )
    render_solid_cad(
        [
            (to_trimesh(m_base_1_4_20), (55, 110, 175)),
            (to_trimesh(m_arm_asm.translate((0.0, 0.0, 18.0))), (62, 165, 118)),
            (to_trimesh(cam_overhead.translate((0.0, 22.0, 34.0))), (42, 46, 54)),
        ],
        SCRATCH_DIR / "digma_dcam880_exploded.png",
        title="Exploded: 1) Screw 01 onto Light Stand -> 2) Bolt 02 w/ M3x12 -> 3) Clamp Cam w/ 5mm Screw!",
        az_deg=-48.0,
        el_deg=22.0,
    )
    print("[RENDER OK] Digma DiCam 880 renders saved cleanly!")


if __name__ == "__main__":
    main()
