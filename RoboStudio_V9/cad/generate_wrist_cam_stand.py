"""
Parametric CAD Generator for Lightweight Adjustable SO-101 Bare-PCB Camera Stand.
Produces watertight printable STL files in d:/projekt/ARM/RoboStudio_V9/cad/wrist_cam_stand/
and renders a 3D dry-fit collision check against the official SO-101 wrist & moving jaw.

Hardware required (standard M3):
- 2x M3 x 8-10mm + 2x M3 hex nuts (already on SO-101 wrist recesses) -> Wrist Base
- 1x M3 x 10-12mm + 1x M3 hex nut (slides into side trap of Wrist Base) -> 360° Pan lock
- 1x M3 x 18-20mm + 1x M3 hex nut (right ear hex trap on Riser) -> Pitch tilt lock
- 3x M3 x 8mm + 3x M3 nuts (mounts bare 54.5 x 19.15 mm camera PCB on 3.5 mm standoffs)
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Tuple

import manifold3d as m3d
import numpy as np
import trimesh
from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parent / "wrist_cam_stand"
SCRATCH_DIR = Path(r"C:\Users\VOIDSTORE\.gemini\antigravity\brain\44278e10-0e06-4d8e-9520-202e46843c31\scratch")

# ---------------------------------------------------------------------------
# Measured Constants (mm)
# ---------------------------------------------------------------------------
# SO-101 wrist_roll_follower_so101_v1.stl top flat wall holes (on Y = -24.22):
WRIST_HOLE_L = (-5.00, 24.36)   # (X, Z) in wrist coords -> 8.16 mm apart
WRIST_HOLE_R = (3.16, 24.38)
WRIST_HOLE_PITCH = 8.16
WRIST_WALL_Y = -24.22

# User Bare Camera PCB (verified with digital caliper + photo calibration):
PCB_LEN = 54.50
PCB_WID = 19.15
PCB_THK = 1.60
PCB_LENS_SQ = (13.50, 13.25)
PCB_LENS_DIAM = 14.50
PCB_LENS_EARS_SPAN = 22.00
# 3 PCB M3 holes relative to PCB center (X along 54.50, Y along 19.15):
PCB_HOLE_SINGLE_X = -23.55      # 3.70 mm from JST end (-27.25)
PCB_HOLE_PAIR_X = 23.45         # 3.80 mm from USB wire end (+27.25), total span 47.0 mm
PCB_HOLE_PAIR_HALF_Y = 6.50     # 13.00 mm center-to-center across 19.15 mm width

# Fastener tolerances for 0.4 mm FDM nozzle:
M3_CLEAR_R = 3.40 / 2.0
M3_HEAD_R = 6.30 / 2.0
M3_NUT_AF = 5.80                # hex flat-to-flat (fits 5.5 mm M3 nut snugly)
M3_NUT_H = 2.60


def to_trimesh(sol: m3d.Manifold) -> trimesh.Trimesh:
    mesh = sol.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=True)


def rounded_rect_2d(w: float, h: float, r: float, segs: int = 24) -> m3d.CrossSection:
    r = min(r, w / 2.0 - 0.01, h / 2.0 - 0.01)
    hw, hh = w / 2.0 - r, h / 2.0 - r
    pts = []
    for cx, cy, a0 in ((hw, hh, 0), (-hw, hh, 90), (-hw, -hh, 180), (hw, -hh, 270)):
        for k in range(segs // 4 + 1):
            ang = np.deg2rad(a0 + 90.0 * k / (segs // 4))
            pts.append([cx + r * np.cos(ang), cy + r * np.sin(ang)])
    return m3d.CrossSection([pts])


def hex_prism(af: float, height: float) -> m3d.Manifold:
    radius = (af / 2.0) / np.cos(np.pi / 6.0)
    return m3d.Manifold.cylinder(height, radius, radius, circular_segments=6)


def capsule_2d(dx: float, dy: float, r: float, segs: int = 28) -> m3d.CrossSection:
    c1 = m3d.CrossSection.circle(r, segs).translate((-dx / 2.0, -dy / 2.0))
    c2 = m3d.CrossSection.circle(r, segs).translate((dx / 2.0, dy / 2.0))
    return m3d.CrossSection.batch_hull([c1, c2])


def cyl_z(r: float, h: float, z0: float = 0.0, pos: Tuple[float, float] = (0.0, 0.0), segs: int = 36) -> m3d.Manifold:
    return m3d.Manifold.cylinder(h, r, r, circular_segments=segs).translate((pos[0], pos[1], z0))


def build_part1_wrist_base() -> m3d.Manifold:
    """
    Part 1: Mounts flat onto SO-101 wrist_roll_follower top holes (8.16 mm pitch)
    with a cantilevered forward Pan-turret boss + side-entry M3 captive hex nut slot.
    Local coords: Z=0..6mm up (bed contact Z=0), Y forward toward fingers, X sideways.
    In local coords: wrist holes midpoint is at (X=0, Y=0); holes at (-4.08, 0) & (+4.08, 0).
    Pan turret sits at (X=-2.5, Y=+13.5) -> aligned closer to gripper throat & clear of wrist screws.
    """
    bolt_h = 4.0
    turret_h = 6.0
    pan_x, pan_y = -2.5, 14.5

    # 1. Rear mounting pad around 8.16 mm wrist holes + side fillets
    rear_pad = rounded_rect_2d(20.0, 13.0, 3.0).extrude(bolt_h).translate((0.0, 0.0, 0.0))

    # 2. Front Pan turret cylinder + side nut housing
    turret_cyl = cyl_z(9.0, turret_h, 0.0, (pan_x, pan_y), segs=48)
    nose_tab = rounded_rect_2d(12.0, 9.0, 2.5).extrude(turret_h).translate((pan_x, pan_y + 4.5, 0.0))
    # Smooth structural bridge connecting rear pad to turret boss (keeping Y=0..15 reinforced)
    bridge_bot = rounded_rect_2d(18.0, 10.0, 3.0).extrude(bolt_h).translate((0.0, 2.0, 0.0))
    bridge_top = cyl_z(8.5, turret_h, 0.0, (pan_x, pan_y), segs=36)
    arm_hull = m3d.Manifold.batch_hull(
        [
            cyl_z(6.0, bolt_h, 0.0, (-4.0, 0.0)),
            cyl_z(6.0, bolt_h, 0.0, (4.0, 0.0)),
            cyl_z(9.0, turret_h, 0.0, (pan_x, pan_y)),
        ]
    )

    body = rear_pad + bridge_bot + arm_hull + turret_cyl + nose_tab

    # Trim bottom under overhanging forward nose slightly? No, wrist wall drops 2-3mm past Y_local=+7.1
    # Keep bottom strictly flat Z=0 so it prints cleanly with ZERO supports, and trim right corner X>+7.0 at Y>+4
    # to guarantee wide clearance from Moving Jaw (X_jaw >= +7.9 in wrist coords, here X=0 matches wrist X=-0.92,
    # so wrist X=+7.9 is X_local=+8.82 -> our X_local spans -11.5..+10.0 only at Y_local=0, and turret is at X_local=-2.5!).
    # Wait trim right edge of nose slightly so X_local <= +7.5 past Y_local > +6!
    jaw_keepout = m3d.Manifold.cube([10.0, 25.0, 12.0]).translate((6.8, 5.5, -1.0))
    body = body - jaw_keepout

    # Subtract 2x wrist M3 mounting holes + top counterbores (spaced exact 8.16 mm apart)
    for hx in (-WRIST_HOLE_PITCH / 2.0, WRIST_HOLE_PITCH / 2.0):
        body -= cyl_z(M3_CLEAR_R, bolt_h + 4.0, -1.0, (hx, 0.0))
        body -= cyl_z(M3_HEAD_R, 4.0, 2.2, (hx, 0.0))  # leaves 2.2 mm strong plastic under screw head

    # Subtract Pan vertical M3 through-hole + side-entry captive M3 hex nut slot entering from front (+Y)
    body -= cyl_z(M3_CLEAR_R, turret_h + 2.0, -1.0, (pan_x, pan_y))
    # Hex nut pocket: vertical 2.7 mm slot at Z=1.5..4.2, flat-to-flat 5.85 mm, open to +Y edge!
    nut_trap = hex_prism(M3_NUT_AF + 0.1, M3_NUT_H + 0.15).translate((pan_x, pan_y, 1.5))
    nut_entry_slot = (
        m3d.Manifold.cube([M3_NUT_AF + 0.15, 14.0, M3_NUT_H + 0.15])
        .translate((pan_x - (M3_NUT_AF + 0.15) / 2.0, pan_y, 1.5))
    )
    body -= (nut_trap + nut_entry_slot)
    return body


def build_part2_pan_tilt_riser() -> m3d.Manifold:
    """
    Part 2: 360° Swivel Turret Foot + 18° Swept Riser Neck + Dual-Ear Tilt Clevis.
    Prints flat on circular turret base Z=0..4mm with ZERO supports!
    """
    foot_r = 9.0
    foot_h = 4.2
    pivot_y = 6.5      # leans 6.5 mm forward cleanly clearing the center Pan bolt
    pivot_z = 26.0     # raises camera hinge 26 mm above turret foot (32 mm above wrist)
    slot_w = 7.5       # center gap accepting 7.0 mm knuckle cleanly
    ear_t = 3.5        # left & right clevis cheek thickness -> total 14.5 mm
    ear_r = 6.2

    # 1. Circular Pan foot
    foot = cyl_z(foot_r, foot_h, 0.0, (0.0, 0.0), segs=48)

    # 2. Sweep two angled riser struts straight into the left & right U-clevis cheeks
    # Keeping an open center channel between X=-3.75..+3.75 allows easy screwdriver access to the Pan bolt!
    ears_and_legs = []
    for side in (-1.0, 1.0):
        x_in = side * (slot_w / 2.0)
        x_out = side * (slot_w / 2.0 + ear_t)
        x_mid = (x_in + x_out) / 2.0

        # Foot anchor column (behind Pan screw slightly so screw driver has wide center clearance)
        anchor_y = 1.5
        anchor = (
            m3d.Manifold.cylinder(1.0, 5.2, 5.2, 24)
            .rotate([0, 90, 0])
            .translate((min(x_in, x_out), anchor_y, 5.2))
        )
        # Blend foot rim into ear cylinder
        foot_pad = (
            m3d.Manifold.cube([ear_t, 11.0, foot_h])
            .translate((min(x_in, x_out), -3.0, 0.0))
        )
        ear_cyl = (
            m3d.Manifold.cylinder(ear_t, ear_r, ear_r, 36)
            .rotate([0, 90, 0])
            .translate((min(x_in, x_out), pivot_y, pivot_z))
        )
        leg = m3d.Manifold.batch_hull([foot_pad, ear_cyl])
        ears_and_legs.append(leg)

    # Stiffening cross-bridge low behind Pan screw access (Z=6.5..11.0 keeps >14mm radial clearance from pivot Z=26!)
    brace = m3d.Manifold.batch_hull([
        m3d.Manifold.cube([slot_w + 2 * ear_t, 5.5, 4.5]).translate((-(slot_w / 2.0 + ear_t), 4.0, 6.5)),
        m3d.Manifold.cube([slot_w + 2 * ear_t, 5.5, 4.5]).translate((-(slot_w / 2.0 + ear_t), 2.5, 9.0)),
    ])
    # Also bridge rear side of foot to keep turret ring rigid without blocking center M3 screw head
    rear_arch = (
        m3d.Manifold.cube([slot_w + 2 * ear_t, 3.8, 5.5])
        .translate((-(slot_w / 2.0 + ear_t), -foot_r + 1.5, 0.0))
    )

    body = foot + ears_and_legs[0] + ears_and_legs[1] + brace + rear_arch

    # Keep central pan screw access completely clear (cylindrical bore Ø7.5 mm above foot Z=2.2..20)
    body -= cyl_z(M3_CLEAR_R, foot_h + 2.0, -1.0, (0.0, 0.0))
    body -= cyl_z(3.8, 18.0, 2.2, (0.0, 0.0))

    # Horizontal M3 pitch bolt hole along X + captive M3 hex nut pocket on right outer ear
    half_total = slot_w / 2.0 + ear_t
    pitch_hole = (
        m3d.Manifold.cylinder(2 * half_total + 4.0, M3_CLEAR_R, M3_CLEAR_R, 32)
        .rotate([0, 90, 0])
        .translate((-half_total - 2.0, pivot_y, pivot_z))
    )
    nut_trap = (
        hex_prism(M3_NUT_AF + 0.1, M3_NUT_H + 0.6)
        .rotate([0, 90, 0])
        .translate((half_total - 2.4, pivot_y, pivot_z))
    )
    body -= (pitch_hole + nut_trap)
    return body


def build_part3_pcb_cradle() -> m3d.Manifold:
    """
    Part 3: Ultra-light Open Skeleton Carrier + 3 Raised M3 Standoffs + Bottom Pitch Knuckle.
    Prints 100% flat on bed Z=0 with ZERO supports!
    Local coords:
      X = PCB length axis (54.50 mm: -27.25 JST end .. +27.25 USB cable end)
      Y = PCB width axis (19.15 mm: -9.575 bottom .. +9.575 top)
      Z = up away from bed (plate Z=0..2.8, raised bosses Z=2.8..6.3 -> 3.5 mm PCB air gap)
      Pitch knuckle extends downward at Y=-17.5, Z=0..11.5 (flat bottom Z=0, width 7.0 mm along X).
    """
    plate_w = 57.5
    plate_h = 21.5
    plate_t = 2.8
    standoff_h = 3.5   # total boss height above bed = 6.3 mm
    boss_r = 3.45

    # 1. Outer rounded skeleton frame
    outer = rounded_rect_2d(plate_w, plate_h, 3.0).extrude(plate_t)

    # Large weight-reduction cutouts leaving 3.8 mm perimeter rails + center vertical spine
    cut_l = rounded_rect_2d(15.5, 13.0, 2.0).extrude(plate_t + 2.0).translate((-11.2, 0.0, -1.0))
    cut_r = rounded_rect_2d(15.5, 13.0, 2.0).extrude(plate_t + 2.0).translate((11.2, 0.0, -1.0))
    # Also trim U-notch at +X right edge (Y=-3.0..+3.0) so soldered 4-wire USB cable passes freely while keeping both +-6.5mm boss rings 100% intact!
    usb_notch = rounded_rect_2d(10.0, 6.0, 1.5).extrude(plate_t + 2.0).translate((26.5, 0.0, -1.0))

    plate = outer - cut_l - cut_r - usb_notch

    # 2. Cable strain-relief ear with zip-tie slot at +X cable side
    strain_arm = rounded_rect_2d(11.0, 6.2, 1.8).extrude(plate_t).translate((29.0, -7.45, 0.0))
    zip_slot = m3d.Manifold.cube([2.2, 3.6, plate_t + 2.0]).translate((30.4, -9.25, -1.0))
    plate = plate + strain_arm - zip_slot

    # 3. Three 3.5 mm tall raised M3 standoffs matching exact PCB holes
    # Single hole: X=-23.55, Y=0.0 | Pair holes: X=+23.45, Y=+-6.50
    boss1 = cyl_z(boss_r, plate_t + standoff_h, 0.0, (PCB_HOLE_SINGLE_X, 0.0))
    boss2 = cyl_z(boss_r, plate_t + standoff_h, 0.0, (PCB_HOLE_PAIR_X, PCB_HOLE_PAIR_HALF_Y))
    boss3 = cyl_z(boss_r, plate_t + standoff_h, 0.0, (PCB_HOLE_PAIR_X, -PCB_HOLE_PAIR_HALF_Y))
    # Reinforce center single-hole boss into left rail cleanly
    rail_l = m3d.Manifold.cube([6.5, 7.0, plate_t]).translate((-26.8, -3.5, 0.0))

    # 4. Bottom Pitch Knuckle: width 7.0 mm (X=-3.5..+3.5), pivot centered at (0, -17.0, Z=5.8)
    # Build as clean 2D YZ profile extruded along X for 100% flat Z=0 bed contact and zero tangent ambiguity!
    knuckle_w = 7.0
    knuckle_y = -17.0
    knuckle_r = 5.8
    knuckle_z = knuckle_r

    k_circle = m3d.CrossSection.circle(knuckle_r, 36).translate((knuckle_y, knuckle_z))
    k_foot = m3d.CrossSection.batch_hull([
        m3d.CrossSection.circle(1.5, 16).translate((knuckle_y - 3.5, 1.5)),
        m3d.CrossSection.circle(1.5, 16).translate((knuckle_y + 3.5, 1.5)),
        k_circle,
    ])
    k_neck = m3d.CrossSection.batch_hull([
        m3d.CrossSection.square([4.5, plate_t + 1.5]).translate((-11.2, 0.0)),
        k_circle,
    ])
    # Trim any sub-zero Z_world (< 0) via intersection with large upper half-plane
    upper_half = m3d.CrossSection.square([80.0, 40.0]).translate((-40.0, 0.0))
    k_prof = (k_foot + k_neck) ^ upper_half
    T_prof = np.array([
        [0, 0, 1, -knuckle_w / 2.0],
        [1, 0, 0, 0.0],
        [0, 1, 0, 0.0],
    ], dtype=float)
    knuckle = k_prof.extrude(knuckle_w).transform(T_prof)
    neck_anchor = m3d.Manifold.cube([knuckle_w, 4.0, plate_t + 2.5]).translate((-knuckle_w / 2.0, -10.5, 0.0))
    knuckle = knuckle + neck_anchor

    body = plate + rail_l + boss1 + boss2 + boss3 + knuckle

    # 5. Subtract slotted M3 PCB holes (zero-force tolerance +-0.45mm!)
    slot1 = capsule_2d(0.9, 0.0, M3_CLEAR_R).extrude(plate_t + standoff_h + 2.0).translate((PCB_HOLE_SINGLE_X, 0.0, -1.0))
    slot2 = capsule_2d(0.0, 0.9, M3_CLEAR_R).extrude(plate_t + standoff_h + 2.0).translate((PCB_HOLE_PAIR_X, PCB_HOLE_PAIR_HALF_Y, -1.0))
    slot3 = capsule_2d(0.0, 0.9, M3_CLEAR_R).extrude(plate_t + standoff_h + 2.0).translate((PCB_HOLE_PAIR_X, -PCB_HOLE_PAIR_HALF_Y, -1.0))

    # 6. Subtract horizontal M3 pivot bore along X through knuckle
    pivot_bore = (
        m3d.Manifold.cylinder(knuckle_w + 6.0, M3_CLEAR_R, M3_CLEAR_R, 32)
        .rotate([0, 90, 0])
        .translate((-(knuckle_w / 2.0 + 3.0), knuckle_y, knuckle_z))
    )

    body -= (slot1 + slot2 + slot3 + pivot_bore)
    return body


def build_pcb_mockup() -> trimesh.Trimesh:
    """1:1 Digital mockup of User's bare Camera PCB + M12 lens + JST + cable for dry-fit verification."""
    pcb = m3d.Manifold.cube([PCB_LEN, PCB_WID, PCB_THK]).translate((-PCB_LEN / 2, -PCB_WID / 2, 0.0))
    sq = m3d.Manifold.cube([PCB_LENS_SQ[0], PCB_LENS_SQ[1], 5.0]).translate((0.7 - PCB_LENS_SQ[0] / 2, -PCB_LENS_SQ[1] / 2, PCB_THK))
    ears = m3d.Manifold.cube([PCB_LENS_EARS_SPAN, 6.0, 3.5]).translate((0.7 - PCB_LENS_EARS_SPAN / 2, -3.0, PCB_THK))
    barrel = cyl_z(PCB_LENS_DIAM / 2.0, 14.0, PCB_THK + 4.0, (0.7, 0.0))
    jst = m3d.Manifold.cube([7.5, 4.5, 4.0]).translate((-PCB_LEN / 2 + 1.0, PCB_WID / 2 - 4.8, PCB_THK))
    return to_trimesh(pcb + sq + ears + barrel + jst)


def render_orthographic(meshes_and_colors, out_path: Path, proj: str = "XZ", size: int = 900) -> None:
    """proj in {'XY', 'XZ', 'YZ'}: renders wireframe + filled points neatly."""
    idx_map = {"XY": (0, 1), "XZ": (0, 2), "YZ": (1, 2)}[proj]
    a1, a2 = idx_map
    all_v = np.vstack([m.vertices for m, _ in meshes_and_colors])
    u_all, v_all = all_v[:, a1], all_v[:, a2]
    span = max(u_all.max() - u_all.min(), v_all.max() - v_all.min(), 1.0) * 1.15
    uc, vc = (u_all.min() + u_all.max()) / 2.0, (v_all.min() + v_all.max()) / 2.0

    img = Image.new("RGB", (size, size), (16, 20, 27))
    draw = ImageDraw.Draw(img)
    to_px = lambda u, v: ((u - uc) / span * size + size / 2.0, size / 2.0 - (v - vc) / span * size)

    # 10mm scale bar
    p_s0 = to_px(uc - span * 0.42, vc - span * 0.44)
    p_s1 = to_px(uc - span * 0.42 + 10.0, vc - span * 0.44)
    draw.line([p_s0, p_s1], fill=(220, 220, 220), width=3)
    draw.text((p_s0[0], p_s0[1] - 16), "10 mm", fill=(220, 220, 220))

    for mesh, col in meshes_and_colors:
        u, v = mesh.vertices[:, a1], mesh.vertices[:, a2]
        step = 1 if len(mesh.faces) < 12000 else 2
        for f in mesh.faces[::step]:
            p0, p1, p2 = to_px(u[f[0]], v[f[0]]), to_px(u[f[1]], v[f[1]]), to_px(u[f[2]], v[f[2]])
            draw.line([p0, p1, p2, p0], fill=col, width=1)
    img.save(out_path)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    p1 = build_part1_wrist_base()
    p2 = build_part2_pan_tilt_riser()
    p3 = build_part3_pcb_cradle()

    parts = [
        ("01_SO101_Wrist_Base_Plate.stl", p1),
        ("02_SO101_Pan_Tilt_Riser.stl", p2),
        ("03_CamPCB_Tilt_Cradle.stl", p3),
    ]

    total_vol_cm3 = 0.0
    tmeshes = {}
    for fname, sol in parts:
        tm = to_trimesh(sol)
        assert tm.is_watertight, f"{fname} is not watertight!"
        vol_cm3 = sol.volume() / 1000.0
        total_vol_cm3 += vol_cm3
        mass_g = vol_cm3 * 1.24 * 0.65  # PLA 1.24 g/cm3 @ typical 40-50% infill + walls ~65% effective
        tm.export(OUT_DIR / fname)
        tmeshes[fname] = tm
        print(f"[EXPORT ✓] {fname}: watertight={tm.is_watertight} bounds_mm={tm.extents.round(2)} "
              f"vol={vol_cm3:.2f} cm3 est_PLA={mass_g:.1f}g (100% solid={vol_cm3*1.24:.1f}g)")

    # Combined single print-bed plate (all 3 parts laid cleanly on Z=0)
    bed = (
        p1.translate((-26.0, -5.0, 0.0))
        + p2.translate((5.0, -5.0, 0.0))
        + p3.translate((-5.0, 32.0, 0.0))
    )
    bed_tm = to_trimesh(bed)
    assert bed_tm.is_watertight
    bed_tm.export(OUT_DIR / "ALL_IN_ONE_Print_Plate.stl")
    print(f"[EXPORT ✓] ALL_IN_ONE_Print_Plate.stl: extents={bed_tm.extents.round(2)} "
          f"total_vol={total_vol_cm3:.2f} cm3 est_total_PLA={total_vol_cm3*1.24*0.65:.1f}g "
          f"(solid max={total_vol_cm3*1.24:.1f}g)")

    # Render Print Bed Layout
    render_orthographic([(bed_tm, (90, 210, 160))], SCRATCH_DIR / "cad_print_bed_xy.png", "XY")

    # Assemble 3D Dry-Fit on Real SO-101 Wrist + Moving Jaw (in wrist coords: top=-Y, fingers=+Z)
    w_raw = trimesh.load(r"D:\projekt\ARM\V2\assets\wrist_roll_follower_so101_v1.stl"); w_raw.apply_scale(1000.0)
    j_raw = trimesh.load(r"D:\projekt\ARM\V2\assets\moving_jaw_so101_v1.stl"); j_raw.apply_scale(1000.0)

    def T_mat(angles, xyz):
        return trimesh.transformations.compose_matrix(angles=angles, translate=xyz)

    # Jaw closed (0 deg) & open (50 deg)
    T_g_w = T_mat((-np.pi, 0, 0), [0, -0.218214, 0.949706])
    T_w_g = np.linalg.inv(T_g_w)
    jaw_open = j_raw.copy()
    jaw_open.apply_transform(T_w_g @ T_mat((np.pi/2, 0, 0), [20.2, 18.8, -23.4]) @ T_mat((0, 0, np.deg2rad(45)), [0,0,0]) @ T_mat((0,0,0), [0,0,18.9]))

    # Transform Part 1 onto wrist top wall (Y = -24.22, local Z up -> wrist -Y, local Y forward -> wrist +Z):
    # Rotate +90° around X: (x, y, z) -> (x, -z, y)!
    # Holes at local (0, 0, 0) map to wrist (-0.92, -24.22, 24.37)!
    R_mount = T_mat((np.pi/2, 0, 0), (-0.92, -24.22, 24.37))
    m_p1 = tmeshes["01_SO101_Wrist_Base_Plate.stl"].copy(); m_p1.apply_transform(R_mount)

    # Part 2 sits on top of Part 1 Pan turret at local (-2.5, 14.5, 6.0)
    T_p2 = R_mount @ T_mat((0, 0, 0), (-2.5, 14.5, 6.0))
    m_p2 = tmeshes["02_SO101_Pan_Tilt_Riser.stl"].copy(); m_p2.apply_transform(T_p2)

    # Part 3 hinges inside Part 2 clevis at local (0, 6.5, 26.0)!
    # First bring Part 3 knuckle center (0, -17.0, 5.8) to origin, rotate PCB upright (standing looking +Y forward, then tilt -40° down toward fingers!)
    # When Part 3 local +Z faces forward (+Y_p2, i.e., +Z_wrist fingers) and +Y faces UP (+Z_p2, i.e., -Y_wrist):
    # Rot_x(-90°): local (x, y, z) -> (x, z, -y)! Wait check: +Z -> -Y? No, Rot_x(+90°): (x, y, z) -> (x, -z, y) -> so local +Z goes to -Y (backward).
    # Want local +Z (lens direction!) -> +Y_p2 (+Z_wrist, toward fingers!), local +Y -> +Z_p2 (UP)!
    # That's Rot_x(-90°): (x, y, z) -> (x, z, -y)? Wait: cos(-90)=0, sin(-90)=-1:
    # y' = y*0 - z*(-1) = +z (local +Z -> +Y_p2 forward!!), z' = y*(-1) + z*0 = -y (so flip 180° around Z or mirror? Rot_z(180)@Rot_x(+90): (x,y,z) -Rx90-> (x,-z,y) -Rz180-> (-x,+z,+y)!!).
    # YES! Rot_z(180) @ Rot_x(+90): local +Z (lens!) -> +Y_p2 (forward!), local +Y -> +Z_p2 (UP!!)!
    # Pitch down by 40° around X: Rot_x(-40°) after facing forward (since in wrist/p2 coords +Y is forward and +Z is UP, pitching lens down means +Y -> -Z -> Rot_x(-40°)!).
    tilt_deg = -40.0
    T_knuckle_to_origin = T_mat((0, 0, 0), (0.0, 17.0, -5.8))
    T_stand_upright = T_mat((0, 0, np.pi), (0,0,0)) @ T_mat((np.pi/2, 0, 0), (0,0,0))
    T_tilt = T_mat((np.deg2rad(tilt_deg), 0, 0), (0, 0, 0))
    T_to_clevis = T_mat((0, 0, 0), (0.0, 6.5, 26.0))
    T_p3 = T_p2 @ T_to_clevis @ T_tilt @ T_stand_upright @ T_knuckle_to_origin

    m_p3 = tmeshes["03_CamPCB_Tilt_Cradle.stl"].copy(); m_p3.apply_transform(T_p3)
    m_pcb = build_pcb_mockup(); m_pcb.apply_transform(T_p3 @ T_mat((0, 0, 0), (0.0, 0.0, 6.3)))

    # Remap wrist coords (X, Y, Z) -> display coords (Z forward=+X_disp, -Y up=+Z_disp, X_wrist=+Y_disp) so XZ looks like side profile!
    T_disp = np.array([
        [0, 0, 1, 0],
        [1, 0, 0, 0],
        [0, -1, 0, 0],
        [0, 0, 0, 1],
    ], dtype=float)
    scene_meshes = [
        (w_raw.copy().apply_transform(T_disp), (70, 150, 210)),     # Blue: SO-101 wrist
        (jaw_open.copy().apply_transform(T_disp), (95, 115, 140)),  # Slate: Open jaw 45°
        (m_p1.copy().apply_transform(T_disp), (90, 210, 140)),      # Green: Part 1 Base
        (m_p2.copy().apply_transform(T_disp), (240, 190, 80)),      # Amber: Part 2 Pan-Tilt Riser
        (m_p3.copy().apply_transform(T_disp), (235, 110, 90)),      # Coral: Part 3 PCB Cradle
        (m_pcb.copy().apply_transform(T_disp), (230, 230, 240)),    # White: User's 54.5x19.15 PCB + Lens
    ]
    render_orthographic(scene_meshes, SCRATCH_DIR / "cad_assembly_side.png", "XZ")
    render_orthographic(scene_meshes, SCRATCH_DIR / "cad_assembly_top.png", "XY")
    render_orthographic(scene_meshes, SCRATCH_DIR / "cad_assembly_front.png", "YZ")
    print("Rendered dry-fit checks cleanly.")


if __name__ == "__main__":
    main()
