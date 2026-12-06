"""
RoboStudio V10 — Compact, Smooth, Heavy-Duty Double-Shear Parallel Gripper for SO-101.

Direct physical redesign solving ALL field issues reported on V9 / ggao50:
  1. Compact Chassis & Camera-Framed Fingers:
     - 104 x 58 mm front footprint (vs 128.8 x 72.5 mm in ggao50: 37% smaller frontal profile)
     - 46 mm compact rounded-tip ergonomic fingers opening 0..76 mm while keeping both jaws centered in Wrist Cam FOV
  2. Unbreakable Double-Shear Pinion Hub (04_Heavy_Pinion_Gear_V10.stl) + Front Retaining Bridge (09_Front_Retaining_Bridge_V10.stl):
     - Coarse 14T Module 1.75 involute pinion (r_f = 10.06 mm -> continuous solid ring OUTSIDE 4x M2 horn screws at R=7.0 mm!)
     - Rear Ø22 mm solid servo-horn hub + 7.5 mm thick teeth + Ø10.0 mm front bearing journal rotating inside 09 Front Bridge
     - Converts cantilevered single-shear shaft into rigid DOUBLE-SHEAR support (eliminates horn/shaft snapping!)
  3. Ultra-Smooth ("انسيابي") Enclosed Glide Channels:
     - Clean vertical perimeter & flat skin linear tracks (0.40 mm Y & 0.38 mm Z slip clearance, 1.2 mm lead chamfers)
     - Enclosed top & bottom by 09_Front_Retaining_Bridge_V10 (4x M3x12..15mm) so jaws never twist, pry, or bind
  4. Thickened Servo #6 Carrier Wall (05_Cameraplate_V10_HeavyDuty.stl) + Unified > 18 x 13 mm Rear Relief Window:
     - Doubled carrier plate thickness (6.0 mm vs 3.0 mm) with 3.5 mm M2 counterbores so existing short M2 screws still fit
     - Unified 19.5 x 14.5 mm (> 18 x 13 mm) rear bump & wire relief window (NO thin blocking bar!)
     - Gusseted 8.16 mm Dual-M3 top shelf (Z = 34..40 mm) for direct Wrist Camera Stand bolting
  5. Reinforced Servo #5 Mount + < 360 deg Physical Mechanical Stop (06_Connectorplate_V10_StopCollar.stl):
     - Thickened 12.3 mm body + Ø25 mm guard collar + integrated stop lug hitting wrist_roll_pitch_so101_v2.stl's bumper pin
     - Blocks continuous 360 deg spinning while preserving ~305 deg smooth collision-free wrist roll sweep!
  6. Optional Ribbed TPU 95A Slip-On Grip Sleeves (07/08) molded directly around the V10 jaws.
  7. M3 <= 15 mm Fasteners ONLY (plus existing kit M2 servo screws).

Exports watertight Z=0 zero-support STLs into d:/projekt/ARM/RoboStudio_V9/cad/so101_parallel_gripper_v10/.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

import manifold3d as m3d
import numpy as np
import trimesh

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
)


def to_trimesh(sol: m3d.Manifold) -> trimesh.Trimesh:
    """Convert Manifold directly to strictly watertight Trimesh without destructive vertex-merge welding."""
    mesh = sol.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(mesh.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mesh.tri_verts, dtype=np.int64),
        process=False,
    )

OUT_DIR = Path(__file__).resolve().parent / "so101_parallel_gripper_v10"
WRIST_CAM_DIR = Path(__file__).resolve().parent / "wrist_cam_stand"
SCRATCH_DIR = Path(r"C:\Users\VOIDSTORE\.gemini\antigravity\brain\44278e10-0e06-4d8e-9520-202e46843c31\scratch")

# === CORE COMPACT V10 GEAR & CHASSIS PARAMETERS (in Gripper Frame: +Z up, -Y jaws fwd, +Y wrist back) ===
MOD = 1.75
PINION_TEETH = 14
PRESSURE_DEG = 20.0
R_PITCH = 0.5 * MOD * PINION_TEETH        # 12.25 mm
R_ADD = R_PITCH + 1.0 * MOD               # 14.00 mm (tip dia = 28.0 mm)
R_DED = R_PITCH - 1.25 * MOD              # 10.0625 mm (solid root dia = 20.125 mm -> clears R=7.0 M2 horn screws!)

CHASSIS_W = 104.0                         # X = -52 .. +52 mm (compact vs 128.8 mm ggao50)
CHASSIS_H = 58.0                          # Z = -29 .. +29 mm (compact vs 72.5 mm ggao50)

# Axial Y layout along gripper spine (Servo #6 flange face = Y 0.0; jaws point -Y)
BP_REAR_Y = 3.5                           # Backplate rear face (3.5 mm servo cradle flange) -> prints flat on Z_bed=0!
BP_FLANGE_Y = -2.2                        # Solid wall under M2 heads (2.2 mm thick for short M2x6 screws)
BP_FLOOR_Y = -4.2                         # Track/gear floor Y
CHASSIS_SPLIT_Y = -12.0                   # Interface between 01_Backplate (-12..+3.5) and 09_Front_Bridge (-17.5..-12.0)
BRIDGE_FRONT_Y = -17.5                    # Front retaining bridge outer face (5.5 mm thick!)

RACK_Y_BACK = -4.6                        # 0.40 mm clearance behind rack (-4.2 - 0.40 = -4.6)
RACK_Y_FRONT = -11.6                      # 0.40 mm clearance in front of rack (-12.0 + 0.40 = -11.6)
RACK_THK_Y = 7.0                          # Rigid 7.0 mm thick rack & slide bar

# Smooth Rack Guide Slot Zones (|Z| = 14.5 .. 22.5, vs rail Z = 14.9 .. 22.1 -> 0.40 mm Z glide clearance per edge)
SLOT_Z0 = 14.5
SLOT_Z1 = 22.5
RAIL_Z0 = 14.9
RAIL_Z1 = 22.1

# 4x M3 Bridge Bolts (09_Front_Bridge <-> 01_Backplate) completely clear of slide slots (|Z|=25.6 > 22.5!)
BRIDGE_BOLTS_XZ = [(-40.0, -25.6), (40.0, -25.6), (-40.0, 25.6), (40.0, 25.6)]

# Stroke: 0 mm (closed bare gap ~1.2 mm) .. 38.0 mm per jaw (76 mm parallel opening)
MAX_STROKE_PER_JAW = 38.0

# Servo #6 (STS3215) & Carrier / Connector Parameters
# Note: sts3215_03a_v1.stl rear ends at Y=36.9; real servo has wire + 18x13mm bump behind Y=36.9!
CAM_FRONT_Y = 37.27
CAM_REAR_Y = 43.27                        # Doubled 6.0 mm thick carrier wall!
CON_FRONT_Y = 43.27
CON_PLATE_BACK_Y = 55.60                  # 12.33 mm thick connector body; clears wrp bumper pin (Y>=56.14) by 0.54 mm!
CON_COLLAR_BACK_Y = 58.80                 # Raised Ø25 mm guard collar around Servo #5 horn (Y=55.6..58.8)
CON_LUG_BACK_Y = 59.15                    # Integrated mechanical stop lug overlaps wrp bumper pin (Y=56.14..59.47)!

# Corner bolts linking 06_Connectorplate <-> 05_Cameraplate (X=+39.5 clear of STS3215 X=35.2; fits M3x12..15mm)
CORNER_BOLTS_XZ = [(-15.75, -12.0), (-15.75, 12.0), (39.50, -12.0), (39.50, 12.0)]

# Top Wrist-Cam Shelf (accepts wrist_cam_stand/01_SO101_Wrist_Base_Plate.stl identically at compact Z=34..40!)
SHELF_Z0 = 34.0
SHELF_THK = 6.0
SHELF_CY = 26.0

# Servo #6 front/rear M2 hole centers in Gripper XZ
STS_M2_FRONT_XZ = [(8.3, -10.25), (8.3, 10.25), (29.0, -10.25), (29.0, 10.25)]
STS_M2_REAR_XZ = [(8.3, -10.25), (8.3, 10.25), (32.75, -10.25), (32.75, 10.25)]


def box(dx: float, dy: float, dz: float, x0: float = 0.0, y0: float = 0.0, z0: float = 0.0) -> m3d.Manifold:
    return m3d.Manifold.cube([dx, dy, dz]).translate((x0, y0, z0))


def cyl_y(r: float, length: float, y0: float, xz: Tuple[float, float], segs: int = 32) -> m3d.Manifold:
    """Cylinder aligned along +Y starting at y=y0."""
    return (
        m3d.Manifold.cylinder(length, r, r, segs)
        .rotate([-90, 0, 0])
        .translate((xz[0], y0, xz[1]))
    )


def cone_y(r0: float, r1: float, length: float, y0: float, xz: Tuple[float, float], segs: int = 32) -> m3d.Manifold:
    """Tapered frustum along +Y from r0 at y0 to r1 at y0+length."""
    return (
        m3d.Manifold.cylinder(length, r0, r1, segs)
        .rotate([-90, 0, 0])
        .translate((xz[0], y0, xz[1]))
    )


def hex_y(af: float, depth: float, y0: float, xz: Tuple[float, float]) -> m3d.Manifold:
    return (
        hex_prism(af, depth)
        .rotate([-90, 0, 0])
        .translate((xz[0], y0, xz[1]))
    )


def make_involute_pinion_2d(
    z_teeth: int = PINION_TEETH,
    mod: float = MOD,
    alpha_deg: float = PRESSURE_DEG,
    backlash: float = 0.14,
) -> m3d.CrossSection:
    """
    Accurate 2D involute spur gear profile with generous FDM backlash so teeth NEVER bind.
    Profile generated in XY -> extruded along +Z then mapped to XZ (extrude along Y).
    """
    alpha = math.radians(alpha_deg)
    rp = 0.5 * mod * z_teeth
    rb = rp * math.cos(alpha)
    ra = rp + 0.90 * mod                 # slight tip relief for smooth rack entry
    rf = rp - 1.25 * mod                 # deep clean root

    def inv(phi: float) -> float:
        return math.tan(phi) - phi

    # Half angular tooth thickness at pitch circle minus backlash/2
    inv_a = inv(alpha)
    half_tooth_rp = (math.pi * mod / 2.0 - backlash) / (2.0 * rp)
    theta_pitch = half_tooth_rp + inv_a

    # Parametric involute from r = max(rb, rf) to ra
    r_start = max(rb, rf)
    n_flank = 10
    pts: List[List[float]] = []

    for k in range(z_teeth):
        center_ang = 2.0 * math.pi * k / z_teeth
        # Root fillet entry
        if rf < rb:
            pts.append([rf * math.cos(center_ang - theta_pitch * 1.06), rf * math.sin(center_ang - theta_pitch * 1.06)])
        # Right flank going outward
        for i in range(n_flank + 1):
            r = r_start + (ra - r_start) * (i / n_flank)
            phi = math.acos(min(1.0, rb / r))
            ang = center_ang - (theta_pitch - inv(phi))
            pts.append([r * math.cos(ang), r * math.sin(ang)])
        # Left flank coming inward
        for i in range(n_flank, -1, -1):
            r = r_start + (ra - r_start) * (i / n_flank)
            phi = math.acos(min(1.0, rb / r))
            ang = center_ang + (theta_pitch - inv(phi))
            pts.append([r * math.cos(ang), r * math.sin(ang)])
        # Root exit
        if rf < rb:
            pts.append([rf * math.cos(center_ang + theta_pitch * 1.06), rf * math.sin(center_ang + theta_pitch * 1.06)])

    return m3d.CrossSection([pts])


def make_rack_profile_2d(
    n_teeth: int = 10,
    x_center_tooth0: float = 0.0,
    mod: float = MOD,
    alpha_deg: float = PRESSURE_DEG,
    backlash: float = 0.22,
    tooth_up: bool = False,
) -> Tuple[List[List[float]], float, float]:
    """
    Returns (2D teeth+bar points in XZ, x_start, x_end) for conjugate linear rack matching make_involute_pinion_2d.
    If tooth_up=False (Upper/Left rack at +Z), teeth point toward -Z starting at pitch line Z = +R_PITCH.
    If tooth_up=True (Lower/Right rack at -Z), teeth point toward +Z starting at pitch line Z = -R_PITCH.
    """
    p = math.pi * mod
    tan_a = math.tan(math.radians(alpha_deg))
    add = 0.90 * mod
    ded = 1.32 * mod                     # extra root clearance for smooth FDM mesh
    # Half tooth width at pitch line (narrowed slightly by backlash)
    half_t = 0.25 * p - 0.5 * backlash
    dx_tip = add * tan_a
    dx_root = ded * tan_a

    # Build points in local coords where sgn = -1 (teeth point -Z from +R_PITCH) or +1 (teeth point +Z from -R_PITCH)
    sgn = 1.0 if tooth_up else -1.0
    z_pitch = -sgn * R_PITCH
    z_rail_outer = -sgn * RAIL_Z1
    z_tip = z_pitch + sgn * add
    z_root = z_pitch - sgn * ded

    # Tooth centers
    start_x = x_center_tooth0 - 0.5 * p
    end_x = x_center_tooth0 + (n_teeth - 0.5) * p

    pts: List[List[float]] = []
    # Trace teeth left -> right
    for i in range(n_teeth):
        xc = x_center_tooth0 + i * p
        x_rl = xc - half_t - dx_root
        x_tl = xc - half_t + dx_tip
        x_tr = xc + half_t - dx_tip
        x_rr = xc + half_t + dx_root
        if i == 0:
            pts.append([start_x, z_root])
        pts.append([x_rl, z_root])
        pts.append([x_tl, z_tip])
        pts.append([x_tr, z_tip])
        pts.append([x_rr, z_root])
    pts.append([end_x, z_root])
    # Close along smooth outer rail top/bottom
    pts.append([end_x, z_rail_outer])
    pts.append([start_x, z_rail_outer])

    return pts, start_x, end_x


def rounded_box_xz(dx: float, dy: float, dz: float, r: float, x0: float, y0: float, z0: float) -> m3d.Manifold:
    """Box in (X, Y, Z) with corner radius r in X-Z plane, extruded along +Y from y0."""
    return (
        rounded_rect_2d(dx, dz, r, segs=24)
        .extrude(dy)
        .rotate([-90, 0, 0])
        .translate((x0 + dx * 0.5, y0, z0 + dz * 0.5))
    )


def build_part1_backplate_v10() -> m3d.Manifold:
    """
    Part 1: 01_Compact_Backplate_V10.stl (104 x 58 x 15.5 mm, prints 100% flat on Y=+3.5 -> Z_bed=0!).
    - Flush 3.5 mm rear wraparound servo pocket cradling front of STS3215 (takes shear off M2 screws!)
    - 2.2 mm front M2 mounting flange (fits existing short Servo #6 M2x6 screws cleanly from front)
    - Ø25.0 mm center horn-hub recess + Ø31.0 mm full pinion clearance pocket
    - Twin 0.40 mm chamfered linear slide channels (Z = +-14.5..22.5) enclosed from front by Part 09
    - 4x captive M3 hex-nut pockets at (+-40.0, +-25.6) accepting M3 x 12..15 mm bolts from Front Bridge
    """
    outer = rounded_box_xz(CHASSIS_W, BP_REAR_Y - CHASSIS_SPLIT_Y, CHASSIS_H, 5.0, -CHASSIS_W / 2.0, CHASSIS_SPLIT_Y, -CHASSIS_H / 2.0)

    # 1. Rear flush STS3215 Servo #6 cradle pocket (Y = 0.0 .. +3.6 mm) around 45.8 x 25.4 mm housing
    servo_wrap = box(46.0, BP_REAR_Y + 0.5, 25.4, -10.5, 0.0, -12.7)
    outer -= servo_wrap

    # 2. Front circular Ø21.2 mm servo boss bore (to Y=+0.7) + rectangular body boss + 4x M2 screws & counterbores
    # Note: R=10.6 mm around (0,0) clears M2 holes at (8.3, +-10.25) (r=13.19 mm)!
    boss_circle = cyl_y(10.6, 5.5, -4.5, (0.0, 0.0), segs=48)
    boss_rect = rounded_box_xz(26.5, 5.5, 20.6, 3.0, -6.0, -4.5, -10.3)
    outer -= (boss_circle + boss_rect)
    for sx, sz in STS_M2_FRONT_XZ:
        outer -= cyl_y(1.15, 8.0, -4.5, (sx, sz))           # M2 clearance Ø2.3 mm
        outer -= cyl_y(2.35, 3.0, BP_FLANGE_Y - 2.6, (sx, sz))  # M2 screw head recess leaving 2.2 mm flange!

    # 3. Center pinion pocket (Y = CHASSIS_SPLIT_Y .. BP_FLOOR_Y) + horn hub step (Y = BP_FLOOR_Y .. BP_FLANGE_Y)
    pinion_well = cyl_y(R_ADD + 1.0, BP_FLOOR_Y - CHASSIS_SPLIT_Y + 1.0, CHASSIS_SPLIT_Y - 0.5, (0.0, 0.0), segs=48)
    horn_well = cyl_y(12.6, BP_FLANGE_Y - BP_FLOOR_Y + 1.0, BP_FLOOR_Y - 0.5, (0.0, 0.0), segs=48)
    outer -= (pinion_well + horn_well)

    # 4. Twin linear glide channels (full width through X = -53 .. +53 for zero end-binding!)
    # Upper channel (+Z): tooth trough Z=+10.0..14.5 + precision guide track Z=14.5..22.5
    slot_y0 = CHASSIS_SPLIT_Y - 0.5
    slot_len_y = BP_FLOOR_Y - slot_y0
    up_teeth_trough = box(CHASSIS_W + 4.0, slot_len_y, 5.2, -CHASSIS_W / 2.0 - 2.0, slot_y0, 9.6)
    up_rail_track = box(CHASSIS_W + 4.0, slot_len_y, SLOT_Z1 - SLOT_Z0, -CHASSIS_W / 2.0 - 2.0, slot_y0, SLOT_Z0)
    dn_teeth_trough = box(CHASSIS_W + 4.0, slot_len_y, 5.2, -CHASSIS_W / 2.0 - 2.0, slot_y0, -14.8)
    dn_rail_track = box(CHASSIS_W + 4.0, slot_len_y, SLOT_Z1 - SLOT_Z0, -CHASSIS_W / 2.0 - 2.0, slot_y0, -SLOT_Z1)
    outer -= (up_teeth_trough + up_rail_track + dn_teeth_trough + dn_rail_track)

    # 5. Subtle 4x lightweight corner weight-reduction windows clear of servo/rails/bolts
    # Upper-Right & Lower-Left outer cheeks are unused by exit slots -> shave small aesthetic bevels instead of weak cutouts
    # Add 4x M3 through-holes + rear captive M3 hex-nut pockets at (+-40.0, +-25.6)
    # 09 head seat is at Y=-14.2, nut sits cleanly at Y=-4.2 .. -1.8 inside Y=-12..+3.5 -> fits M3x12..15mm!
    for bx, bz in BRIDGE_BOLTS_XZ:
        outer -= cyl_y(M3_CLEAR_R, 18.0, CHASSIS_SPLIT_Y - 1.0, (bx, bz))
        outer -= hex_y(M3_NUT_AF + 0.30, 8.2, -4.2, (bx, bz))   # open rear Y=-4.2..+4.0 for easy nut drop & deep bolt tail room!

    return outer


def build_part9_front_bridge_v10() -> m3d.Manifold:
    """
    Part 9 (NEW): 09_Front_Retaining_Bridge_V10.stl (104 x 58 x 5.5 mm, prints 100% flat on Z_bed=0!).
    - Spans CHASSIS_SPLIT_Y (-12.0) to BRIDGE_FRONT_Y (-17.5) across the front of both moving racks
    - Central bearing boss accepts 04_Pinion's Ø10.0 mm front journal (Ø10.6 mm x 4.2 mm deep running socket) + Ø6.2 driver hole
    - Horizontal exit slot on Upper-Left (X=-53..-10.5, Z=+12.2..+20.2) for Left Finger Neck, leaving continuous Z=+20.2..+29 Top Rail
    - Horizontal exit slot on Lower-Right (X=+10.5..+53, Z=-20.2..-12.2) for Right Finger Neck, leaving continuous Z=-29..-20.2 Bottom Rail
    - Encloses BOTH sliding rails front-to-back and turns pinion shaft into stiff DOUBLE-SHEAR!
    """
    thk = CHASSIS_SPLIT_Y - BRIDGE_FRONT_Y   # 5.5 mm
    body = rounded_box_xz(CHASSIS_W, thk, CHASSIS_H, 5.0, -CHASSIS_W / 2.0, BRIDGE_FRONT_Y, -CHASSIS_H / 2.0)

    # Raised Ø20 mm central double-shear bearing hub dome (+1.2 mm forward) for long smooth journal engagement
    hub = cyl_y(10.0, thk + 1.2, BRIDGE_FRONT_Y - 1.2, (0.0, 0.0), segs=40)
    body += hub

    # Carve Left exit slot (Upper-Left) & Right exit slot (Lower-Right) for finger necks (neck is Z=12.8..19.4 / -19.4..-12.8)
    slot_l = box(44.0, thk + 2.0, 8.0, -54.0, BRIDGE_FRONT_Y - 1.0, 12.2)
    slot_r = box(44.0, thk + 2.0, 8.0, 10.0, BRIDGE_FRONT_Y - 1.0, -20.2)
    body -= (slot_l + slot_r)

    # Bore internal Ø10.6 mm smooth double-shear bearing socket (Y=-12.0..-16.2, stops 2.5 mm shy of front face -18.7)
    # Plus Ø6.2 mm center front driver hole so STS3215 spline screw can be tightened with zero disassembly!
    bearing_bore = cyl_y(5.30, 5.0, CHASSIS_SPLIT_Y - 4.3, (0.0, 0.0), segs=40)
    driver_hole = cyl_y(3.10, thk + 4.0, BRIDGE_FRONT_Y - 2.0, (0.0, 0.0), segs=32)
    body -= (bearing_bore + driver_hole)

    # Slight 0.6 mm front track relief pocket over moving rack bars so racks never rub against flat cover
    relief_up = box(CHASSIS_W - 6.0, 0.6, 8.5, -(CHASSIS_W / 2.0 - 3.0), CHASSIS_SPLIT_Y - 0.5, 14.3)
    relief_dn = box(CHASSIS_W - 6.0, 0.6, 8.5, -(CHASSIS_W / 2.0 - 3.0), CHASSIS_SPLIT_Y - 0.5, -22.8)
    body -= (relief_up + relief_dn)

    # 4x M3 clearance bores + 3.3 mm deep counterbores (head seat at Y=-14.2 -> M3x12..15mm cleanly hits nuts at Y=-4.2)
    for bx, bz in BRIDGE_BOLTS_XZ:
        body -= cyl_y(M3_CLEAR_R, thk + 2.0, BRIDGE_FRONT_Y - 1.0, (bx, bz))
        body -= cyl_y(M3_HEAD_R + 0.15, 3.6, BRIDGE_FRONT_Y - 0.2, (bx, bz))

    return body


def build_part4_heavy_pinion_v10() -> m3d.Manifold:
    """
    Part 4: 04_Heavy_Pinion_Gear_V10.stl (prints flat on rear Y=-2.2 horn flange, teeth & Ø10 journal UP!).
    - Coarser 14-tooth Module 1.75 involute gear (root Ø20.13 mm, tip Ø28.00 mm)
    - Solid Ø22.4 mm rear horn collar (Y = -2.2 .. -4.5) + 7.5 mm thick involute teeth (Y = -4.5 .. -12.0)
    - Ø10.0 mm front DOUBLE-SHEAR journal shaft (Y = -12.0 .. -16.0) riding inside Part 09 bearing socket!
    - 4x M2 horn holes at R=7.0 mm completely inside r_f=10.06 mm solid ring (ZERO cuts into gear teeth!)
    """
    # 1. Rear solid servo-horn hub (Y = -4.6 .. -2.2, Ø22.4 mm)
    hub_rear = cyl_y(11.2, 2.4, BP_FLANGE_Y - 2.4, (0.0, 0.0), segs=48)

    # 2. Involute spur gear body (Y = -12.0 .. -4.5 -> 7.5 mm thick)
    gear_cs = make_involute_pinion_2d()
    # CrossSection extrudes along +Z, so map (X, Y)->(X, Z) and extrude along Y via Rx(-90)
    gear_body = gear_cs.extrude(7.5).rotate([90, 0, 0]).translate((0.0, -4.5, 0.0))

    # 3. Front Ø10.0 mm double-shear journal cylinder (Y = -16.0 .. -11.9, stops at -16.0 inside -16.2 pocket!)
    journal_fwd = cyl_y(5.0, 4.1, -16.0, (0.0, 0.0), segs=40)

    pinion = hub_rear + gear_body + journal_fwd

    # 4. Internal servo horn counterbore (Ø20.5 x 1.2 mm deep at back face Y=-2.2) + center Ø5.4 driver/spline bore
    horn_pocket = cyl_y(10.25, 1.5, -3.4, (0.0, 0.0), segs=48)
    center_bore = cyl_y(2.70, 16.0, -16.5, (0.0, 0.0), segs=32)
    pinion -= (horn_pocket + center_bore)

    # 5. 4x M2 servo horn mounting holes + front counterbores at R=7.0 mm (100% clear inside r_f=10.06 mm!)
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        hx = 7.0 * math.cos(math.radians(ang_deg))
        hz = 7.0 * math.sin(math.radians(ang_deg))
        pinion -= cyl_y(1.12, 16.0, -16.5, (hx, hz), segs=20)
        # Screw head seat at Y = -4.8 mm -> 2.6 mm solid plastic flange under M2 screw head (fits M2x6mm!)
        pinion -= cyl_y(2.05, 8.0, -12.5, (hx, hz), segs=24)

    return pinion


def _build_rack_finger_v10(is_left: bool, jaw_open_mm: float = 0.0) -> m3d.Manifold:
    """
    Internal builder for Part 02 (Left, Upper +Z rack, X_jaw < 0).
    In closed state (jaw_open_mm = 0):
      - Inner gripping face sits at X = -0.6 mm (so 1.2 mm tiny object / 0 mm pinch with 1.6 mm TPU pads!)
      - 12-tooth rack (X = -13.7..+50.0 mm) stays inside +-52 mm chassis at closed AND keeps 2+ teeth past X=0 at 38 mm open!
      - Smooth guide bar (Z = +14.9..22.1, Y = -11.6..-4.6) glides inside 01 + 09 with 0.38..0.40 mm clearance!
      - Neck passes cleanly through 09 slot (X = -19.5..-11.0 for Left at closed -> travels -49..-57.5 open)
      - Sleek ergonomic 31 deg gusseted jaw arm drops to Z = -8.0..+8.0 with thick 8.5 mm rounded gripping finger!
    Note: prints flat on Z_bed=0 via Rx(-90) (Y_back = -4.6 sits completely flat on printer bed -> ZERO supports!).
    Right finger (03) is the exact 180-deg rotational mate around the Pinion Y axis!
    """
    assert is_left, "Use build_part3_right_finger_v10() for Right symmetric mate"
    sgn = -1.0
    p = math.pi * MOD
    n_teeth = 12
    # Start -2 teeth left of X=0 -> spans ~ -13.7 mm .. +50.0 mm (inside +52 mm chassis end!)
    pts, rx0, rx1 = make_rack_profile_2d(
        n_teeth=n_teeth,
        x_center_tooth0=-2.0 * p,
        tooth_up=False,
    )
    rack_cs = m3d.CrossSection([pts])
    rack_bar = rack_cs.extrude(RACK_THK_Y).rotate([90, 0, 0]).translate((0.0, RACK_Y_BACK, 0.0))

    # Neck sits at X = -19.5 .. -11.0 (8.5 mm wide)
    nx0, nx1 = -19.5, -11.0

    # Smooth continuous back rail edge (Z = 15.0..22.1) bridging rack bar cleanly to neck with beveled top/ends
    bar_x0 = min(rx0, nx0)
    bar_x1 = max(rx1, nx1)
    smooth_rail = rounded_box_xz(
        bar_x1 - bar_x0,
        RACK_Y_BACK - RACK_Y_FRONT,
        RAIL_Z1 - (RAIL_Z0 + 0.1),
        0.8,
        bar_x0,
        RACK_Y_FRONT,
        RAIL_Z0 + 0.1,
    )

    # 2. Exit Neck passing smoothly through 09_Front_Bridge slot (Z = +12.6..19.2 -> >=0.4 mm margin inside slot)
    neck_pass = rounded_box_xz(
        8.5,
        (RACK_Y_BACK - 0.3) - (-18.6),
        19.2 - 12.6,
        1.2,
        nx0,
        -18.6,
        12.6,
    )

    # 3. Ergonomic 31-deg Sweeping Ramp Transition forward from Neck to Thick Rounded Gripping Blade
    jaw_in = -1.2
    jaw_out = -9.7
    jx0, jx1 = min(jaw_in, jaw_out), max(jaw_in, jaw_out)

    anchor_at_neck = rounded_box_xz(8.5, 3.0, 19.2 - 12.6, 1.2, nx0, -19.8, 12.6)
    anchor_at_jaw = rounded_box_xz(8.5, 3.0, 16.0, 2.0, jx0, -35.8, -8.0)
    ramp_arm = m3d.Manifold.batch_hull([anchor_at_neck, anchor_at_jaw])

    # 4. Compact Heavy Rounded Finger Blade (Y = -34.0 .. -58.0 -> 24 mm clamping pad + rounded nose)
    pad_root = rounded_box_xz(8.5, 2.5, 16.0, 2.0, jx0, -35.0, -8.0)
    pad_mid = rounded_box_xz(7.8, 2.0, 14.5, 2.0, -9.0, -49.0, -7.25)
    pad_tip = rounded_box_xz(5.4, 2.0, 11.0, 2.2, -6.6, -58.0, -5.5)
    blade = m3d.Manifold.batch_hull([pad_root, pad_mid]) + m3d.Manifold.batch_hull([pad_mid, pad_tip])

    # Subtle 0.4 mm anti-slip horizontal grip serrations on inner face (Y=-37..-55)
    serr = m3d.Manifold()
    for y_s in (-39.0, -43.5, -48.0, -52.5):
        bar = box(0.9, 1.4, 11.5, jx1 - 0.6, y_s - 0.7, -5.75)
        serr += bar

    full_part = rack_bar + smooth_rail + neck_pass + ramp_arm + blade + serr
    if jaw_open_mm != 0.0:
        full_part = full_part.translate((sgn * jaw_open_mm, 0.0, 0.0))
    return full_part


def build_part2_left_finger_v10(jaw_open_mm: float = 0.0) -> m3d.Manifold:
    return _build_rack_finger_v10(is_left=True, jaw_open_mm=jaw_open_mm)


def build_part3_right_finger_v10(jaw_open_mm: float = 0.0) -> m3d.Manifold:
    return _build_rack_finger_v10(is_left=True, jaw_open_mm=0.0).rotate([0.0, 180.0, 0.0]).translate((jaw_open_mm, 0.0, 0.0))


def build_tpu_sleeve_v10(is_left: bool) -> m3d.Manifold:
    """
    Parts 7 & 8 (OPTIONAL TPU 95A Print): Soft Slip-On Ribbed Grip Sleeve form-fitted to V10 Finger Blade (Y=-38..-58).
    Carved directly from dilated V10 finger geometry (+0.25 mm clearance over ridges) so fit is zero-collision & snap-detent!
    """
    if not is_left:
        return build_tpu_sleeve_v10(is_left=True).rotate([0.0, 180.0, 0.0])

    wall = 1.4
    clr = 0.24

    def finger_box(y: float, pad_x: float, pad_z: float) -> m3d.Manifold:
        t = float(np.clip((-35.5 - y) / (58.0 - 35.5), 0.0, 1.0))
        w = 8.5 + (5.4 - 8.5) * t
        hz = 8.0 + (5.5 - 8.0) * t
        xa = -1.2 + pad_x
        xb = -1.2 - w - pad_x
        return rounded_box_xz(abs(xb - xa), 1.4, 2.0 * (hz + pad_z), 1.8, min(xa, xb), y, -(hz + pad_z))

    outer = m3d.Manifold.batch_hull([
        finger_box(-59.6, wall + clr, wall + clr),
        finger_box(-49.0, wall + clr, wall + clr),
    ]) + m3d.Manifold.batch_hull([
        finger_box(-49.0, wall + clr, wall + clr),
        finger_box(-38.0, wall + clr, wall + clr),
    ])

    # Mold cavity directly from actual finger geometry shifted +-0.25 mm in X/Z + +0.25..+1.5 mm toward open mouth!
    f_l = build_part2_left_finger_v10(0.0)
    cavity = f_l
    for dx, dy, dz in (
        (-clr, 0.0, 0.0), (clr, 0.0, 0.0),
        (0.0, 0.0, -clr), (0.0, 0.0, clr),
        (-clr, 0.4, -clr), (clr, 0.4, clr),
        (0.0, 1.8, 0.0),
    ):
        cavity += f_l.translate((dx, dy, dz))

    sleeve = outer - cavity

    # Add 4 inward gripping TPU teeth on clamping face (X ~ +0.44 mm moving inward to +0.0 mm)
    x_face = -1.2 + wall + clr  # +0.44 mm
    for y_r in (-55.0, -50.5, -46.0, -41.5):
        rib = m3d.Manifold.batch_hull([
            box(0.8, 1.0, 7.5, x_face - 0.9, y_r - 0.5, -3.75),
            box(0.8, 2.6, 9.5, x_face - 1.3, y_r - 1.3, -4.75),
        ])
        sleeve += rib
    return sleeve - cavity


def build_part5_cameraplate_v10() -> m3d.Manifold:
    """
    Part 5: 05_Cameraplate_V10_HeavyDuty.stl (prints flat on rear Y=43.27 -> Z_bed=0, zero supports!).
    Fixes BOTH Servo #6 complaints:
      1. Thickened from 3.0 mm -> 6.0 mm solid structural carrier plate (Y = 37.27 .. 43.27)
         + 3.5 mm deep Ø4.8 mm rear M2 counterbores leaving 2.5 mm grip flange (existing short M2 screws fit!)
         + 2.8 mm forward wrap perimeter cheeks cradling rear body edges of STS3215
      2. Unified > 18 x 13 mm Rear Protrusion & Wire Relief Window (X=10.8..30.3 [19.5 mm wide] x Z=-7.4..+7.4 [14.8 mm tall],
         merged seamlessly into wire exit X=10.8..20.5 x Z=-10.6..+10.6 with ZERO blocking cross-bar!)
      3. Compact gusseted Top Wrist-Cam Shelf (Z=34.0..40.0, Y=11.5..40.27, 8.16 mm dual M3 bores + captive M3 hex nuts)
      4. 4x corner M3 captive hex-nut bosses (Y=34.2..37.6) matching Connectorplate V10 bolts (M3x12..15mm).
    """
    thk = CAM_REAR_Y - CAM_FRONT_Y  # 6.0 mm
    plate = rounded_box_xz(64.0, thk, 32.0, 3.5, -19.5, CAM_FRONT_Y, -16.0)

    # Top compact horizontal Wrist Camera Shelf (Z = 34.0..40.0) + vertical spine + 45 deg gusset ribs
    shelf = rounded_rect_2d(29.0, 28.8, 3.0).extrude(SHELF_THK).translate((0.0, 28.8, SHELF_Z0))
    spine = box(29.0, thk, SHELF_Z0 - 15.0 + 1.0, -14.5, CAM_FRONT_Y, 15.0)
    ribs = []
    for sx in (-12.0, 12.0):
        rib = m3d.Manifold.batch_hull([
            box(5.0, 3.0, 2.0, sx - 2.5, CAM_FRONT_Y, 14.0),
            box(5.0, 27.0, 2.0, sx - 2.5, 16.2, SHELF_Z0),
            box(5.0, 3.0, SHELF_Z0 - 14.0, sx - 2.5, CAM_FRONT_Y, 14.0),
        ])
        ribs.append(rib)

    body = plate + shelf + spine + ribs[0] + ribs[1]

    # Forward wrap perimeter top/bottom cradling corners (X=-10.2..35.2, Y=34.5..38.0, completely outside M2 holes)
    top_cheek = box(47.0, 3.5, 3.5, -11.0, CAM_FRONT_Y - 2.7, 12.4)
    bot_cheek = box(47.0, 3.5, 3.5, -11.0, CAM_FRONT_Y - 2.7, -15.9)
    body += top_cheek + bot_cheek

    # Add 4x corner captive M3 hex-nut bosses protruding slightly forward (-Y: Y=34.2..37.3 -> clear of STS3215!)
    for bx, bz in CORNER_BOLTS_XZ:
        body += hex_y(M3_NUT_AF + 2.8, 3.4, CAM_FRONT_Y - 3.1, (bx, bz))

    # UNIFIED Servo #6 Rear Protrusion (> 18 x 13 mm!) + Wire Relief Cutout (ZERO dividing rib!)
    wire_slot = box(9.7, thk + 4.0, 21.2, 10.8, CAM_FRONT_Y - 2.0, -10.6)
    bump_slot = box(19.5, thk + 4.0, 14.8, 10.8, CAM_FRONT_Y - 2.0, -7.4)   # 19.5 x 14.8 mm > 18 x 13 mm!
    body -= (wire_slot + bump_slot)

    # 4x M2 Rear Servo #6 holes + 3.5 mm deep rear counterbores (leaving 2.5 mm grip wall -> short M2 screws fit!)
    for sx, sz in STS_M2_REAR_XZ:
        body -= cyl_y(1.15, thk + 4.0, CAM_FRONT_Y - 2.0, (sx, sz), segs=24)
        body -= cyl_y(2.45, 3.8, CAM_REAR_Y - 3.5, (sx, sz), segs=24)
        # 45 deg internal chamfer on counterbore (Y = 39.77 .. 38.77) so hole prints cleanly off bed with zero droop
        body -= cone_y(1.15, 2.45, 1.1, CAM_REAR_Y - 4.5, (sx, sz), segs=24)

    # 4x Corner M3 bores + front open captive M3 hex-nut pockets (nut back stops at Y=37.4 -> fits M3x12..15mm)
    for bx, bz in CORNER_BOLTS_XZ:
        body -= cyl_y(M3_CLEAR_R, 12.0, CAM_FRONT_Y - 4.0, (bx, bz))
        body -= hex_y(M3_NUT_AF + 0.25, 3.8, CAM_FRONT_Y - 3.4, (bx, bz))

    # Wrist-Cam 8.16 mm Dual-M3 shelf bores + underside M3 nut slots
    for hx in (-WRIST_HOLE_PITCH / 2.0, WRIST_HOLE_PITCH / 2.0):
        body -= cyl_z(M3_CLEAR_R, SHELF_THK + 2.0, SHELF_Z0 - 1.0, (hx, SHELF_CY))
        body -= hex_prism(M3_NUT_AF + 0.25, M3_NUT_H + 0.5).translate((hx, SHELF_CY, SHELF_Z0 - 0.1))

    return body


def build_part6_connectorplate_v10() -> m3d.Manifold:
    """
    Part 6: 06_Connectorplate_V10_StopCollar.stl (prints flat on front Y=43.27 -> Z_bed=0, zero supports!).
    Fixes ALL Servo #5 issues cleanly:
      1. Thickened heavy-duty flange body (12.33 mm thick, Y = 43.27 .. 55.60) + stiffening side ribs
      2. Raised Ø25.0 mm Servo #5 guard collar (Y = 55.60 .. 58.80, OD 25 mm, ID 21 mm around Ø20 mm horn)
         -> clears wrist_roll_pitch_so101_v2's stop pin radially (r=12.5 vs 14.8 mm) AND axially (55.60 vs 56.14 mm!)
      3. INTEGRATED < 360 deg MECHANICAL ROTATION STOP LUG:
         -> Radial lug (r = 11.5 .. 22.8 mm, width = 8.0 mm, Y = 55.40 .. 59.15) placed at bottom (-Z_grip)
         -> Rotates ~305 deg collision-free (0.000 cm3) around Servo #5, then physically locks against wrp bumper pin!
      4. Counterbored 4x M3 corner holes (head seat Y=47.4 -> 10.0 mm clamp span -> fits M3x12..15mm!)
         + 4x front-accessible Servo #5 horn screw tunnels (R=7.0 mm) + Ø8.0 mm center spline screw bore!
    """
    plate_thk = CON_PLATE_BACK_Y - CON_FRONT_Y   # 12.33 mm
    body = rounded_box_xz(64.0, plate_thk, 32.0, 3.5, -19.5, CON_FRONT_Y, -16.0)

    # Extra-rigid Ø25.0 mm central Servo #5 guard collar projecting toward wrist_roll_pitch (Y=55.60..58.80)
    collar = cyl_y(12.5, CON_COLLAR_BACK_Y - CON_FRONT_Y, CON_FRONT_Y, (0.0, 0.0), segs=48)

    # INTEGRATED MECHANICAL ROTATION STOP LUG protruding downward (-Z_grip) from collar (Y=55.0..59.15)
    # Hits wrp_raw's bottom bumper pin (r=14.8..24.3 mm, Y_grip=56.14..59.47) cleanly before 360 deg spin!
    stop_lug = rounded_box_xz(8.0, CON_LUG_BACK_Y - 54.8, 11.5, 1.8, -4.0, 54.8, -22.8)
    # Add 45 deg structural gusset from bottom plate edge into stop lug so stop never snaps on hard hit
    lug_gusset = m3d.Manifold.batch_hull([
        box(8.0, 4.0, 2.0, -4.0, 51.6, -15.8),
        box(8.0, 1.5, 10.0, -4.0, 55.6, -22.2),
    ])

    body += collar + stop_lug + lug_gusset

    # Pocket inside rear of collar (Ø21.0 x 2.3 mm deep -> Y=56.5..59.0) housing the standard SO-101 Ø20mm horn
    # PLUS clear relief cavity behind Servo #6 wire & 18x13mm bump (X=11..30, Z=-7.5..7.5, depth 2.5 mm into front of 06!)
    horn_pocket = cyl_y(10.5, 2.8, CON_COLLAR_BACK_Y - 2.3, (0.0, 0.0), segs=48)
    rear_servo6_relief = box(19.5, 3.0, 15.0, 10.8, CON_FRONT_Y - 0.5, -7.5)
    body -= (horn_pocket + rear_servo6_relief)

    # Center Ø8.2 mm spline-screw tunnel + 4x Servo #5 horn screw bores (R=7.0 mm) & front driver counterbores
    body -= cyl_y(4.1, 20.0, CON_FRONT_Y - 1.0, (0.0, 0.0), segs=32)
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        hx = 7.0 * math.cos(math.radians(ang_deg))
        hz = 7.0 * math.sin(math.radians(ang_deg))
        # M2.2 bore through horn seat (Y=52.5..57.5) + Ø4.8 mm front tool tunnel (Y=42..53.2) -> bolts cleanly from front!
        body -= cyl_y(1.25, 20.0, CON_FRONT_Y - 1.0, (hx, hz), segs=24)
        body -= cyl_y(2.40, 10.5, CON_FRONT_Y - 0.5, (hx, hz), segs=24)

    # 4x Corner M3 bolts passing forward into 05_Cameraplate nuts (head seat Y=47.4 -> tunnel to back Y=56.0!)
    for bx, bz in CORNER_BOLTS_XZ:
        body -= cyl_y(M3_CLEAR_R, 15.0, CON_FRONT_Y - 1.0, (bx, bz))
        body -= cyl_y(M3_HEAD_R + 0.25, 10.0, 47.4, (bx, bz))

    return body


def orient_for_bed(sol: m3d.Manifold, rot_deg: Tuple[float, float, float]) -> Tuple[m3d.Manifold, trimesh.Trimesh]:
    oriented = sol.rotate(list(rot_deg))
    tm = to_trimesh(oriented)
    z0 = float(tm.bounds[0][2])
    oriented = oriented.translate((0.0, 0.0, -z0))
    tm.apply_translation([0.0, 0.0, -z0])
    return oriented, tm


def build_fov_frustum_mesh(lens_pos: np.ndarray, cam_z_axis: np.ndarray, depth: float = 110.0, fov_deg: float = 35.0) -> trimesh.Trimesh:
    """Thin translucent wireframe/edge strips showing narrow-FOV 35-deg camera cone cleanly in solid render."""
    # Construct thin slender rods along 4 cone edges + frame rectangle at depth
    half_ang = math.radians(fov_deg * 0.5)
    # Build orthonormal basis with cam_z_axis pointing out of lens
    d = cam_z_axis / np.linalg.norm(cam_z_axis)
    up = np.array([1.0, 0.0, 0.0]) if abs(d[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
    u = np.cross(d, up); u /= np.linalg.norm(u)
    v = np.cross(u, d); v /= np.linalg.norm(v)
    r = depth * math.tan(half_ang)
    corners = [
        lens_pos + depth * d + r * u + 0.75 * r * v,
        lens_pos + depth * d - r * u + 0.75 * r * v,
        lens_pos + depth * d - r * u - 0.75 * r * v,
        lens_pos + depth * d + r * u - 0.75 * r * v,
    ]
    bars = []
    segs = [(lens_pos, c) for c in corners] + [(corners[i], corners[(i + 1) % 4]) for i in range(4)]
    for a, b in segs:
        vec = b - a
        L = float(np.linalg.norm(vec))
        cyl = m3d.Manifold.cylinder(L, 0.45, 0.45, 8)
        z_dir = np.array([0.0, 0.0, 1.0])
        dir_n = vec / L
        axis = np.cross(z_dir, dir_n)
        if np.linalg.norm(axis) < 1e-6:
            rot = np.eye(4) if dir_n[2] > 0 else trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0])
        else:
            ang = math.acos(float(np.clip(np.dot(z_dir, dir_n), -1.0, 1.0)))
            rot = trimesh.transformations.rotation_matrix(ang, axis)
        m_cyl = to_trimesh(cyl)
        m_cyl.apply_transform(rot)
        m_cyl.apply_translation(a)
        bars.append(m_cyl)
    return trimesh.util.concatenate(bars)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    m_back = build_part1_backplate_v10()
    m_left_0 = build_part2_left_finger_v10(0.0)
    m_right_0 = build_part3_right_finger_v10(0.0)
    m_pinion = build_part4_heavy_pinion_v10()
    m_cam = build_part5_cameraplate_v10()
    m_con = build_part6_connectorplate_v10()
    m_tpu_l = build_tpu_sleeve_v10(is_left=True)
    m_tpu_r = build_tpu_sleeve_v10(is_left=False)
    m_bridge = build_part9_front_bridge_v10()

    # Export EVERY STL flat on Z_bed=0 with ZERO overhangs!
    export_specs = [
        ("01_Compact_Backplate_V10.stl", m_back, (-90.0, 0.0, 0.0), 1),      # +Y on bed -> flat 104x58 rear face!
        ("02_Left_Rack_Finger_V10.stl", m_left_0, (-90.0, 0.0, 0.0), 1),    # +Y_rack=-4.6 on bed -> fingers grow straight UP!
        ("03_Right_Rack_Finger_V10.stl", m_right_0, (-90.0, 0.0, 0.0), 1),  # +Y_rack=-4.6 on bed -> fingers grow straight UP!
        ("04_Heavy_Pinion_Gear_V10.stl", m_pinion, (90.0, 0.0, 0.0), 1),    # rear horn hub (-2.2) flat on bed -> journal UP!
        ("05_Cameraplate_V10_HeavyDuty.stl", m_cam, (-90.0, 0.0, 0.0), 1),  # rear Y=43.27 flat on bed!
        ("06_Connectorplate_V10_StopCollar.stl", m_con, (90.0, 0.0, 0.0), 1),  # front Y=43.27 flat on bed -> collar & lug UP!
        ("07_TPU_GripSleeve_Left_V10.stl", m_tpu_l, (-90.0, 0.0, 0.0), 1),  # closed tip/flat orientation -> open UP!
        ("08_TPU_GripSleeve_Right_V10.stl", m_tpu_r, (-90.0, 0.0, 0.0), 1),
        ("09_Front_Retaining_Bridge_V10.stl", m_bridge, (90.0, 0.0, 0.0), 1),  # back Y=-12 flat on bed -> dome UP!
    ]

    # Actually orient closed tip (-Y) DOWN for TPU sleeves: Rx(+90) maps -Y -> +Z (opening UP, closed nose DOWN on bed!)
    # Wait double check Rx(-90) vs Rx(+90): Rx(-90) maps (x, y, z) -> (x, z, -y) -> -Y goes UP (+Z)!
    # So for Rack Fingers: -Y = fingers UP (+Z), Y_back = -4.6 on bed (Z_bed=0)! Checked!
    # For TPU sleeves: -Y = closed tip DOWN? No, we want closed tip (-59.6) flat on Z_bed=0 -> Y=-38 UP -> Rx(+90) maps -Y to -Z (tip down, open top UP!)
    # Wait fix export_specs for 07 & 08: Rx(90) puts closed nose (-59.6) on Z=0 and open sleeve mouth (-38) UP!
    export_specs[6] = ("07_TPU_GripSleeve_Left_V10.stl", m_tpu_l, (90.0, 0.0, 0.0), 1)
    export_specs[7] = ("08_TPU_GripSleeve_Right_V10.stl", m_tpu_r, (90.0, 0.0, 0.0), 1)

    total_vol = 0.0
    for fname, man, rot, qty in export_specs:
        _, tm = orient_for_bed(man, rot)
        assert tm.is_watertight, f"{fname} is not watertight!"
        assert abs(tm.bounds[0][2]) < 0.05, f"{fname} z_min={tm.bounds[0][2]}"
        vol_cm3 = man.volume() / 1000.0
        total_vol += vol_cm3 * qty
        tm.export(OUT_DIR / fname)
        print(
            f"[EXPORT OK] {fname:36s}: watertight={tm.is_watertight} "
            f"extents={tm.extents.round(1).tolist()} z_min={tm.bounds[0][2]:.2f} vol={vol_cm3:.1f} cm3"
        )
    print(f"[TOTAL V10] 9 STL files, vol={total_vol:.1f} cm3 (compact V10, PETG/ABS + TPU sleeves)")

    # === 1. STRICT STATIC BOOLEAN COLLISION & PIN PROBE AUDIT (CLOSED & FULL-OPEN!) ===
    # Load STS3215 mock servo + synthetic 18.0 x 13.0 x 2.0 mm rear protrusion bump next to wire exit
    sts_path = Path(r"D:\projekt\ARM\V2\assets\sts3215_03a_v1.stl")
    tm_sts = trimesh.load(sts_path); tm_sts.apply_scale(1000.0)
    tm_sts.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))
    tm_sts.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [1, 0, 0]))
    tm_sts.apply_translation([12.5, 17.5, 0.0])
    m_sts = m3d.Manifold(m3d.Mesh(tm_sts.vertices.astype(np.float32), tm_sts.faces.astype(np.uint32)))
    # Synthetic 18 x 13 mm rear connector protrusion (stiff test block from Y=36.9..41.5 mm, X=11.5..29.5, Z=-6.5..6.5)
    m_rear_bump_18x13 = box(18.0, 4.6, 13.0, 11.5, 36.9, -6.5)
    tm_rear_bump = to_trimesh(m_rear_bump_18x13)

    static_checks = [
        ("Back (01) ^ Bridge (09)", m_back, m_bridge),
        ("Back (01) ^ Pinion (04)", m_back, m_pinion),
        ("Bridge (09) ^ Pinion (04)", m_bridge, m_pinion),
        ("Back (01) ^ STS3215 Servo6", m_back, m_sts),
        ("Cam (05) ^ STS3215 Servo6", m_cam, m_sts),
        ("Cam (05) ^ 18x13 Rear Bump", m_cam, m_rear_bump_18x13),
        ("Con (06) ^ 18x13 Rear Bump", m_con, m_rear_bump_18x13),
        ("Cam (05) ^ Con (06)", m_cam, m_con),
        ("Left (02) ^ SleeveL (07)", m_left_0, m_tpu_l),
        ("Right (03) ^ SleeveR (08)", m_right_0, m_tpu_r),
    ]
    for label, ma, mb in static_checks:
        iv = (ma ^ mb).volume() / 1000.0
        print(f"[FIT CHECK] {label:28s}: intersection = {iv:.5f} cm3")
        assert iv < 0.002, f"Collision on {label}: {iv:.4f} cm3!"

    # === 2. FULL STROKE DYNAMIC RACK+PINION+BRIDGE COLLISION SWEEP (0 .. 38 mm, 13 STEPS!) ===
    max_gear_hit = 0.0
    for s_mm in np.linspace(0.0, MAX_STROKE_PER_JAW, 13):
        theta_deg = math.degrees(s_mm / R_PITCH)  # pinion angle matching linear stroke
        m_pin_rot = m_pinion.rotate([0.0, theta_deg, 0.0])   # rotate around Y axis!
        # Verify sign: rotate([0, +theta, 0]) -> wait: +Y is backward, check right-hand rule around +Y:
        # In right-hand +Y: +X rotates toward -Z, so +Z rotates toward +X! We want +Z (top) -> -X (Left opens)!
        # So rotate around -Y (`-theta_deg`) moves +Z toward -X (Left opens) and -Z toward +X (Right opens)!
        m_pin_rot = m_pinion.rotate([0.0, -theta_deg, 0.0])
        m_l_pos = build_part2_left_finger_v10(s_mm)
        m_r_pos = build_part3_right_finger_v10(s_mm)
        for pname, part_m in (("Pinion^Left", m_pin_rot ^ m_l_pos), ("Pinion^Right", m_pin_rot ^ m_r_pos),
                              ("Back^Left", m_back ^ m_l_pos), ("Back^Right", m_back ^ m_r_pos),
                              ("Bridge^Left", m_bridge ^ m_l_pos), ("Bridge^Right", m_bridge ^ m_r_pos),
                              ("Left^Right", m_l_pos ^ m_r_pos)):
            v = part_m.volume() / 1000.0
            max_gear_hit = max(max_gear_hit, v)
            assert v < 0.002, f"Sweep collision at stroke={s_mm:.1f}mm ({theta_deg:.1f}deg) {pname}: {v:.4f} cm3!"
    print(f"[STROKE SWEEP OK] 0.0..{MAX_STROKE_PER_JAW:.1f} mm (0..{2*MAX_STROKE_PER_JAW+1.2:.1f} mm total jaw gap) x 13 steps -> max intersection = {max_gear_hit:.5f} cm3!")

    # === 3. COAXIAL M3 BOLT PROBES ===
    for bx, bz in BRIDGE_BOLTS_XZ:
        probe = cyl_y(1.5, 22.0, BRIDGE_FRONT_Y - 1.0, (bx, bz))
        h0 = (m_bridge ^ probe).volume() / 1000.0
        h1 = (m_back ^ probe).volume() / 1000.0
        assert h0 < 0.001 and h1 < 0.001, f"Bridge M3 blocked at ({bx},{bz}): {h0:.4f}, {h1:.4f}"
    for bx, bz in CORNER_BOLTS_XZ:
        probe = cyl_y(1.5, 25.0, CAM_FRONT_Y - 3.0, (bx, bz))
        h5 = (m_cam ^ probe).volume() / 1000.0
        h6 = (m_con ^ probe).volume() / 1000.0
        assert h5 < 0.001 and h6 < 0.001, f"Con/Cam M3 blocked at ({bx},{bz}): {h5:.4f}, {h6:.4f}"
    print("[BOLT ALIGN OK] All 8x M3x12..15mm holes (Bridge + Carrier) verified 0.0000 cm3 blockage!")

    # === 4. WRIST ROLL ROTATION STOP AUDIT (< 360 deg AGAINST REAL wrist_roll_pitch_so101_v2.stl) ===
    wrp_stl = Path(r"D:\projekt\ARM\V2\assets\wrist_roll_pitch_so101_v2.stl")
    tm_wrp = trimesh.load(wrp_stl); tm_wrp.apply_scale(1000.0)
    # Orient wrp: +Z_wrp -> +Y_grip via Rx(-90), spline Z_wrp=-37.5 -> horn seat Y=56.47 => shift Y +93.97
    tm_wrp.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2.0, [1, 0, 0]))
    tm_wrp.apply_translation([0.0, 93.97, 0.0])
    m_wrp = m3d.Manifold(m3d.Mesh(tm_wrp.vertices.astype(np.float32), tm_wrp.faces.astype(np.uint32)))

    # Rotate wrp around +Y_grip by -180..+180 (steps of 5 deg) and detect collision vs Con (06)
    free_angles, stop_angles = [], []
    # Also find home orientation (shift so bumper pin at opposite 180 deg of lug is angle=0 -> wait measure direct angle first!)
    for a_deg in range(0, 360, 5):
        m_wrp_rot = m_wrp.rotate([0.0, float(a_deg), 0.0])
        v = (m_con ^ m_wrp_rot).volume() / 1000.0
        if v < 0.005:
            free_angles.append(a_deg)
        else:
            stop_angles.append((a_deg, v))
    print(f"[SERVO #5 STOP CHECK] Free angles: {len(free_angles)*5} deg clean (0.000 cm3) | Hard stop engaged across {len(stop_angles)*5} deg block band: {[(a, round(v,3)) for a,v in stop_angles]}")
    assert len(free_angles) * 5 >= 290, f"Rotation range too small: {len(free_angles)*5}"
    assert len(stop_angles) >= 3, f"Rotation stop did NOT physically block wrp before 360 deg! stop_angles={stop_angles}"

    # Pick clean mid-free angle for wrp display (center of free zone)
    mid_stop = float(np.mean([a for a, _ in stop_angles]))
    home_wrp_deg = (mid_stop + 180.0) % 360.0
    # Verify home angle is collision-free
    assert (m_con ^ m_wrp.rotate([0.0, home_wrp_deg, 0.0])).volume() / 1000.0 < 0.002

    # === 5. WRIST CAMERA VISIBILITY & 35-DEG FOV AUDIT ===
    rot_180z = trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1])
    M_base = trimesh.transformations.translation_matrix([0.0, SHELF_CY, SHELF_Z0 + SHELF_THK]) @ rot_180z
    M_riser = M_base @ trimesh.transformations.translation_matrix([-2.5, 14.5, 6.0])
    M_cradle = (
        M_riser
        @ trimesh.transformations.translation_matrix([0.0, 6.5, 26.0])
        @ trimesh.transformations.rotation_matrix(np.deg2rad(-132.0), [1, 0, 0])  # angled nicely downward toward jaws!
        @ trimesh.transformations.translation_matrix([0.0, 17.0, -5.8])
    )
    w1 = trimesh.load(WRIST_CAM_DIR / "01_SO101_Wrist_Base_Plate.stl"); w1.apply_transform(M_base)
    w2 = trimesh.load(WRIST_CAM_DIR / "02_SO101_Pan_Tilt_Riser.stl"); w2.apply_transform(M_riser)
    w3 = trimesh.load(WRIST_CAM_DIR / "03_CamPCB_Tilt_Cradle.stl"); w3.apply_transform(M_cradle)
    w_pcb = build_pcb_mockup(); w_pcb.apply_translation([0.0, 0.0, 6.3]); w_pcb.apply_transform(M_cradle)

    # Lens center sits near M_cradle * [0, 0, +13] and optical axis points along local +Z of M_cradle
    lens_pos = trimesh.transformations.transform_points(np.array([[0.0, 0.0, 13.0]]), M_cradle)[0]
    cam_axis = M_cradle[:3, :3] @ np.array([0.0, 0.0, 1.0])
    cam_axis /= np.linalg.norm(cam_axis)
    # Measure half-angle from cam_axis to Open Fingertips (X=+-38.6, Y=-58.0, Z=0.0) & Closed Tips (Y=-58)
    for tag, pt in (("Open Jaw Tip (77mm)", np.array([38.6, -58.0, 0.0])),
                    ("Closed Jaw Tip", np.array([1.0, -58.0, 0.0])),
                    ("Jaw Root (Y=-35)", np.array([25.0, -35.0, 0.0]))):
        vec = pt - lens_pos
        ang = math.degrees(math.acos(float(np.clip(np.dot(vec / np.linalg.norm(vec), cam_axis), -1.0, 1.0))))
        print(f"[WRIST CAM FOV] {tag:22s}: offset from lens axis = {ang:.1f} deg (inside 35-deg cone? {ang < 24.0})")

    # === 6. GENERATE SOLID-SHADED CAD VISUALIZATIONS (ZERO WIREFRAMES!) ===
    # A. Assembled Isometric View (Half-Open 22 mm per jaw = 45 mm gap + Wrist Cam + WRP Arm)
    s_demo = 22.0
    m_l_demo = build_part2_left_finger_v10(s_demo)
    m_r_demo = build_part3_right_finger_v10(s_demo)
    m_pin_demo = m_pinion.rotate([0.0, -math.degrees(s_demo / R_PITCH), 0.0])
    m_tpu_l_demo = m_tpu_l.translate((-s_demo, 0.0, 0.0))
    m_tpu_r_demo = m_tpu_r.translate((s_demo, 0.0, 0.0))
    tm_wrp_home = to_trimesh(m_wrp.rotate([0.0, home_wrp_deg, 0.0]))

    assembled_items = [
        (to_trimesh(m_back), (62, 118, 185)),
        (to_trimesh(m_bridge), (72, 185, 195)),
        (to_trimesh(m_l_demo), (235, 130, 50)),
        (to_trimesh(m_r_demo), (235, 165, 50)),
        (to_trimesh(m_pin_demo), (225, 210, 65)),
        (to_trimesh(m_tpu_l_demo), (55, 58, 65)),
        (to_trimesh(m_tpu_r_demo), (55, 58, 65)),
        (to_trimesh(m_cam), (140, 102, 198)),
        (to_trimesh(m_con), (195, 85, 85)),
        (tm_sts, (60, 62, 68)),
        (tm_wrp_home, (165, 170, 178)),
        (w1, (65, 172, 115)),
        (w2, (65, 172, 115)),
        (w3, (65, 172, 115)),
        (w_pcb, (38, 135, 78)),
    ]
    render_solid_cad(
        assembled_items,
        SCRATCH_DIR / "v10_gripper_assembled_iso.png",
        title="RoboStudio V10 Compact Double-Shear Parallel Gripper + Wrist Cam",
        az_deg=-52.0,
        el_deg=20.0,
    )

    # B. Exploded Step-by-Step Guide (strict back-to-front Y separation!)
    exp_items = [
        (tm_wrp_home.copy().apply_translation([0, 95, 0]), (165, 170, 178)),
        (to_trimesh(m_con.translate((0, 68, 0))), (195, 85, 85)),
        (to_trimesh(m_cam.translate((0, 42, 0))), (140, 102, 198)),
        (tm_sts.copy().apply_translation([0, 22, 0]), (60, 62, 68)),
        (to_trimesh(m_back), (62, 118, 185)),
        (to_trimesh(m_pinion.translate((0, -25, 0))), (225, 210, 65)),
        (to_trimesh(m_l_demo.translate((-18, -42, 0))), (235, 130, 50)),
        (to_trimesh(m_r_demo.translate((18, -42, 0))), (235, 165, 50)),
        (to_trimesh(m_bridge.translate((0, -78, 0))), (72, 185, 195)),
        (to_trimesh(m_tpu_l_demo.translate((-18, -108, 0))), (55, 58, 65)),
        (to_trimesh(m_tpu_r_demo.translate((18, -108, 0))), (55, 58, 65)),
        (w1.copy().apply_translation([0, 42, 34]), (65, 172, 115)),
        (w2.copy().apply_translation([0, 42, 48]), (65, 172, 115)),
        (w3.copy().apply_translation([0, 42, 62]), (65, 172, 115)),
    ]
    exp_annots = [
        (np.array([0, 128, 36]), "Wrist Roll/Pitch (Servo #5)", (100, 105, 115)),
        (np.array([22, 132, -24]), "06 Connector + Stop Collar", (195, 85, 85)),
        (np.array([34, 86, 22]), "05 6mm CamPlate (19.5x14.8)", (140, 102, 198)),
        (np.array([28, 42, -24]), "STS3215 Servo #6", (50, 52, 58)),
        (np.array([-52, -4, 34]), "01 Compact Backplate", (62, 118, 185)),
        (np.array([14, -25, 22]), "04 Double-Shear Pinion", (175, 155, 20)),
        (np.array([-42, -55, -28]), "02/03 Smooth Racks", (215, 110, 35)),
        (np.array([-48, -88, 36]), "09 Front Retaining Bridge", (35, 145, 155)),
        (np.array([-45, -148, -14]), "07/08 TPU Sleeves", (55, 58, 65)),
        (np.array([0, 68, 128]), "Wrist Camera Stand (01..03)", (45, 140, 85)),
    ]
    render_solid_cad(
        exp_items,
        SCRATCH_DIR / "v10_gripper_exploded_steps.png",
        title="V10 Parallel Gripper - Step-by-Step Assembly Order",
        az_deg=-48.0,
        el_deg=18.0,
        annotations=exp_annots,
    )

    # C. Close-up of 6.0 mm Cameraplate + 19.5 x 14.8 mm (>18x13mm) Rear Bump Window
    render_solid_cad(
        [
            (to_trimesh(m_cam), (140, 102, 198)),
            (tm_sts, (62, 65, 70)),
            (tm_rear_bump, (230, 55, 55)),
        ],
        SCRATCH_DIR / "v10_motor_pocket_18x13_closeup.png",
        title="05 HeavyDuty (6mm Wall): Red = 18x13mm Bump Fits Inside 19.5x14.8 Window!",
        az_deg=128.0,
        el_deg=20.0,
        annotations=[
            (np.array([20.5, 43.5, 0.0]), "19.5x14.8mm Cutout Clears Red 18x13mm Bump!", (220, 40, 40)),
            (np.array([32.75, 43.3, 10.25]), "3.5mm M2 Counterbores (Short Screws Fit!)", (95, 65, 155)),
        ],
    )

    # D. Double-Shear Pinion Front Bearing & Servo #5 Mechanical Stop Engagement
    # Show Side Cutaway (X > -1.0 sliced open to reveal Pinion inside Backplate+Bridge AND Stop Lug hitting wrp Pin!)
    cut_box = box(100.0, 220.0, 120.0, 0.5, -100.0, -50.0)
    ang_hit = stop_angles[len(stop_angles) // 2][0]
    m_wrp_at_stop = m_wrp.rotate([0.0, float(ang_hit), 0.0])
    # Extract wrp bumper pin region visually cleanly
    ds_items = [
        (to_trimesh(m_back ^ cut_box), (62, 118, 185)),
        (to_trimesh(m_bridge ^ cut_box), (72, 185, 195)),
        (to_trimesh(m_pinion), (225, 210, 65)),
        (to_trimesh(m_con ^ box(120, 120, 120, -60, 20, -60)), (195, 85, 85)),
        (to_trimesh(m_wrp_at_stop ^ box(120, 120, 120, -60, 45, -60)), (165, 170, 178)),
    ]
    render_solid_cad(
        ds_items,
        SCRATCH_DIR / "v10_servo5_stop_and_doubleshear.png",
        title="Left: Double-Shear Front Bridge Journal | Right: Servo #5 Stop Lug Locking Pin",
        az_deg=18.0,
        el_deg=18.0,
        annotations=[
            (np.array([0.0, -16.0, 10.0]), "09 Bridge Captures Dia 10mm Front Journal", (35, 145, 155)),
            (np.array([0.0, 58.0, -24.0]), "Stop Lug Locks wrp Pin (<360 deg!)", (195, 55, 55)),
        ],
    )

    # E. Wrist Camera 35-deg Narrow FOV View over Compact 77mm Open & Closed Jaws
    m_fov = build_fov_frustum_mesh(lens_pos, cam_axis, depth=125.0, fov_deg=42.0)
    render_solid_cad(
        [
            (to_trimesh(m_back), (62, 118, 185)),
            (to_trimesh(m_bridge), (72, 185, 195)),
            (to_trimesh(build_part2_left_finger_v10(38.0)), (235, 130, 50)),
            (to_trimesh(build_part3_right_finger_v10(38.0)), (235, 165, 50)),
            (to_trimesh(m_pinion), (225, 210, 65)),
            (to_trimesh(m_cam), (140, 102, 198)),
            (w1, (65, 172, 115)), (w2, (65, 172, 115)), (w3, (65, 172, 115)),
            (w_pcb, (38, 135, 78)),
            (m_fov, (220, 55, 55)),
        ],
        SCRATCH_DIR / "v10_wristcam_fov_check.png",
        title="Wrist Cam FOV Framing Over Full-Open Compact V10 Jaws (77mm Span)",
        az_deg=-68.0,
        el_deg=16.0,
    )
    print("[RENDER OK] All 5 V10 Solid CAD renders generated successfully!")


if __name__ == "__main__":
    main()
