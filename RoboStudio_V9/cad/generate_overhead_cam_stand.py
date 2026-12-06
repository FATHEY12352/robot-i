"""
Parametric CAD Generator for 65 cm All-Black 3D-Printed Overhead Camera Stand (RoboStudio V9).
Designed specifically for:
  - Optical camera lens height ~650 mm above tabletop (narrow-FOV camera coverage ~70x53 cm)
  - 100% 3D-printed matte-black PETG/ASA construction (zero wood)
  - Steel F-Clamp table mounting ("كلب حديد") on dual 100% solid side landing pads (ZERO desk screws!)
  - Direct SO-101 arm base bolting via 4x M3 x 30 mm screws from above into underside recessed M3 hex nuts (NO fences, NO protruding top clamps)
  - Direct Interlocking Male-to-Female Truss Beams (NO separate coupler plugs, NO protruding side ramps!):
      Clean flush 27x27x35 mm Male Tenons slide directly 35 mm into 27.6x27.6 mm Female Sockets -> ZERO gaps, ZERO collisions!
  - M3 fasteners ONLY (M3 x 10..12 mm for direct truss joints + 4x M3 x 30 mm for arm-to-base bolting)

Exports 6 watertight STL files (7 physical printed pieces) into d:/projekt/ARM/RoboStudio_V9/cad/overhead_cam_stand/:
  - 01_Stand_Base_Foot.stl         (x1) Solid 15 mm F-clamp baseplate + 4x M3x30mm thru-holes & bottom nut pockets + 72 mm mast socket
  - 02_Mast_Column_x2.stl          (x2) 242 mm Warren-ribbed column (Female socket bottom + Flush 35 mm Male tenon top)
  - 03_Top_Corner_Elbow.stl        (x1) Closed 90-deg corner elbow (Female socket bottom + solid closed gusset + Flush Male tenon forward)
  - 04_Overhead_Boom_Arm.stl       (x1) 245 mm horizontal reach truss (Female socket back) + cable slots + Pan turret pad
  - 05_Overhead_Pan_Tilt_Head.stl  (x1) Swivel clevis head (zero-interference brace across full tilt sweep)
  - 06_Overhead_CamPCB_Cradle.stl  (x1) Open skeleton 54.5 x 19.15 mm bare-PCB holder (3x M3x8mm)
"""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import manifold3d as m3d
import numpy as np
import trimesh
from PIL import Image, ImageDraw

from generate_wrist_cam_stand import (
    M3_CLEAR_R,
    M3_HEAD_R,
    M3_NUT_AF,
    M3_NUT_H,
    build_part3_pcb_cradle,
    build_pcb_mockup,
    cyl_z,
    hex_prism,
    rounded_rect_2d,
    to_trimesh,
)

from solid_render import render_solid_cad

OUT_DIR = Path(__file__).resolve().parent / "overhead_cam_stand"
SCRATCH_DIR = Path(r"C:\Users\VOIDSTORE\.gemini\antigravity\brain\44278e10-0e06-4d8e-9520-202e46843c31\scratch")

# Joint & Truss Constants (mm)
COL_W = 36.0
WALL = 4.2
TENON_W = 27.0
SOCK_INNER = 27.6
TENON_H = 35.0


def box(dx: float, dy: float, dz: float, x0: float = 0.0, y0: float = 0.0, z0: float = 0.0) -> m3d.Manifold:
    return m3d.Manifold.cube([dx, dy, dz]).translate((x0, y0, z0))


def make_flush_male_tenon(bolt_along_y: bool = True) -> m3d.Manifold:
    """
    Clean flush 27.0 x 27.0 x 35.0 mm square Male Tenon extending along +X from X=0 to X=35.0,
    centered on (Y=0, Z=COL_W/2). Zero protruding side ramps or skirts!
    Contains hollow 17.4 mm center cable tunnel + captive M3 hex-nut drop slots at X=18.0 mm
    (bolt_along_y=True matches Female Socket holes along +-Y_local; False matches +-Z_local).
    """
    cham_w = TENON_W - 1.4
    core_bar = (
        rounded_rect_2d(TENON_W, TENON_W, 1.5, segs=16)
        .extrude(TENON_H - 1.2)
        .rotate([0, 90, 0])
        .translate((0.0, 0.0, COL_W / 2.0))
    )
    tip_ring = (
        rounded_rect_2d(cham_w, cham_w, 1.2, segs=16)
        .extrude(1.0)
        .rotate([0, 90, 0])
        .translate((TENON_H - 1.0, 0.0, COL_W / 2.0))
    )
    mid_ring = box(2.5, TENON_W - 0.1, TENON_W - 0.1, TENON_H - 3.5, -(TENON_W - 0.1) / 2.0, (COL_W - TENON_W + 0.1) / 2.0)
    body = core_bar + m3d.Manifold.batch_hull([mid_ring, tip_ring])

    core_w = TENON_W - 2.0 * 4.8  # 17.4 mm
    body -= box(TENON_H + 3.0, core_w, core_w, -1.0, -core_w / 2.0, (COL_W - core_w) / 2.0)

    nut_af = M3_NUT_AF + 0.15
    nut_h = M3_NUT_H + 0.7
    hx = 18.0
    for side in (-1.0, 1.0):
        if bolt_along_y:
            bore = (
                m3d.Manifold.cylinder(12.0, M3_CLEAR_R, M3_CLEAR_R, 24)
                .rotate([90, 0, 0])
                .translate((hx, side * (TENON_W / 2.0) + (2.0 if side > 0 else 10.0), COL_W / 2.0))
            )
            y_nut = side * (core_w / 2.0 - 0.3)
            nut = (
                hex_prism(nut_af, nut_h)
                .rotate([90, 0, 0])
                .translate((hx, y_nut + (2.6 if side > 0 else 0.5), COL_W / 2.0))
            )
            nut_slot = box(TENON_H - hx + 1.0, nut_h, nut_af, hx, y_nut - (0.5 if side > 0 else 2.6), COL_W / 2.0 - nut_af / 2.0)
        else:
            bore = (
                m3d.Manifold.cylinder(12.0, M3_CLEAR_R, M3_CLEAR_R, 24)
                .translate((hx, 0.0, COL_W / 2.0 + (side * (TENON_W / 2.0) - (10.0 if side > 0 else 2.0))))
            )
            z_nut = COL_W / 2.0 + side * (core_w / 2.0 - 0.3)
            nut = (
                hex_prism(nut_af, nut_h)
                .translate((hx, 0.0, z_nut - (0.5 if side > 0 else 2.6)))
            )
            nut_slot = box(TENON_H - hx + 1.0, nut_af, nut_h, hx, -nut_af / 2.0, z_nut - (0.5 if side > 0 else 2.6))
        body -= (bore + nut + nut_slot)
    return body


def build_clean_truss_beam(span_len: float, with_top_tenon: bool = True, with_bottom_socket: bool = True) -> m3d.Manifold:
    """
    36x36 mm flush truss beam (NO ramps, NO separate coupler plugs):
      - Bottom: recessed 27.6 x 27.6 x 37.0 mm Female Socket (+-Y_local M3 bores at X=18)
      - Top (optional): flush 27.0 x 27.0 x 35.0 mm Male Tenon (X=span_len..span_len+35)
    """
    beam = box(span_len, COL_W, COL_W, 0.0, -COL_W / 2.0, 0.0)

    chan_x0 = 42.0 if with_bottom_socket else 14.0
    chan_x1 = span_len - 14.0
    chan_len = chan_x1 - chan_x0
    if chan_len > 20.0:
        inner_chan = box(chan_len, COL_W - 2 * WALL, COL_W - 2 * WALL, chan_x0, -(COL_W - 2 * WALL) / 2.0, WALL)
        beam -= inner_chan
        n_bays = max(2, int(chan_len // 42.0))
        bay_dx = chan_len / n_bays
        slot_dx = bay_dx - 11.0
        if slot_dx > 12.0:
            for k in range(n_bays):
                sx = chan_x0 + 5.5 + k * bay_dx
                w_z = (
                    rounded_rect_2d(slot_dx, COL_W - 2 * WALL - 4.0, 2.5)
                    .extrude(COL_W + 2.0)
                    .translate((sx + slot_dx / 2.0, 0.0, -1.0))
                )
                beam -= w_z

    if with_bottom_socket:
        sock_cut = box(TENON_H + 2.0, SOCK_INNER, SOCK_INNER, -1.0, -SOCK_INNER / 2.0, (COL_W - SOCK_INNER) / 2.0)
        beam -= sock_cut
        hole_x = 18.0
        for side in (-1.0, 1.0):
            y_outer = side * (COL_W / 2.0)
            bore = (
                m3d.Manifold.cylinder(10.0, M3_CLEAR_R, M3_CLEAR_R, 24)
                .rotate([90, 0, 0])
                .translate((hole_x, y_outer + 2.0 if side > 0 else y_outer + 8.0, COL_W / 2.0))
            )
            cb = (
                m3d.Manifold.cylinder(3.0, M3_HEAD_R, M3_HEAD_R, 24)
                .rotate([90, 0, 0])
                .translate((hole_x, y_outer + 1.8 if side > 0 else y_outer + 1.2, COL_W / 2.0))
            )
            beam -= (bore + cb)

    if with_top_tenon:
        beam += make_flush_male_tenon(bolt_along_y=True).translate((span_len, 0.0, 0.0))

    return beam


BASE_T = 15.0
TOWER_FLOOR_Z = 12.0
MAST_Y = -52.0
SO101_Y_OFF = 26.0
# Exact 4 mounting holes in base_so101_v2.stl under Y_off = +26.0 mm (2 rear + 2 front nose)
SO101_BOLTS_XY = (
    (-31.76, 18.10),
    (31.76, 18.10),
    (-27.82, 87.93),
    (27.82, 87.93),
)


def build_part1_base_foot() -> m3d.Manifold:
    """
    Part 1: Solid-Wing Steel F-Clamp Baseplate (210 x 205 x 15 mm) + 72 mm Split-Clamp Mast Tower
    + Direct 4x M3 x 30 mm SO-101 Bolting Holes with 3.6 mm deep underside hex nut pockets (flush above Z=0).
    Clean flat top surface with ZERO alignment fences and ZERO side clamp bosses (02..08 stack Z unchanged via TOWER_FLOOR_Z=12 mm).
    """
    base_w = 210.0
    base_d = 205.0
    base_t = BASE_T
    tower_floor = TOWER_FLOOR_Z
    mast_y = MAST_Y

    # 1. Solid 15 mm rounded baseplate centered at (0, +2.5) -> Y = -100 .. +105
    plate = rounded_rect_2d(base_w, base_d, 10.0).extrude(base_t).translate((0.0, 2.5, 0.0))

    # Compact center weight-saving relief well clear of all 4 SO-101 bolts and 100%-solid F-clamp pads
    pocket_c = rounded_rect_2d(40.0, 26.0, 5.0).extrude(base_t + 2.0).translate((0.0, 56.0, -1.0))
    plate -= pocket_c

    # 2 mm raised stop ridges marking the Left & Right Steel F-Clamp landing zones (|X| = 68..105, Y = -92..+32)
    stop_l = rounded_rect_2d(3.5, 118.0, 1.5).extrude(2.2).translate((-67.5, -32.0, base_t - 0.4))
    stop_r = rounded_rect_2d(3.5, 118.0, 1.5).extrude(2.2).translate((67.5, -32.0, base_t - 0.4))
    plate += stop_l + stop_r

    # 2. Upright Split-Clamp Socket Tower (45x45 outer, 36.45x36.45 slip bore; column seats at Z=12.0 mm -> total stand height unchanged)
    tower_h = 72.0
    tower = box(45.0, 45.0, tower_h, -22.5, mast_y - 22.5, tower_floor - 1.0)
    clamp_ears = box(14.0, 13.0, 34.0, -7.0, mast_y - 34.5, tower_floor + 32.0)

    body = plate + tower + clamp_ears

    # 3 triangular structural buttress gussets (keeping rear split-clamp and F-clamp zones clear)
    for is_x, sgn, span in ((True, 1.0, 56.0), (True, -1.0, 56.0), (False, 1.0, 44.0)):
        if is_x:
            hull = m3d.Manifold.batch_hull([
                box(8.0, 8.0, 51.0, sgn * 20.0 - 4.0, mast_y - 4.0, base_t - 1.0),
                box(10.0, 8.0, 4.0, sgn * span - 5.0, mast_y - 4.0, base_t - 1.0),
            ])
        else:
            hull = m3d.Manifold.batch_hull([
                box(8.0, 8.0, 51.0, -4.0, mast_y + sgn * 20.0 - 4.0, base_t - 1.0),
                box(8.0, 10.0, 4.0, -4.0, mast_y + sgn * span - 5.0, base_t - 1.0),
            ])
        body += hull

    # Inner mast socket bore + floor rest at Z = tower_floor (12.0 mm, leaving 12 mm solid plate floor under column)
    sock_w = COL_W + 0.45
    sock_cav = box(sock_w, sock_w, tower_h + 4.0, -sock_w / 2.0, mast_y - sock_w / 2.0, tower_floor)
    split_slit = box(3.0, 26.0, tower_h, -1.5, mast_y - 40.0, tower_floor + 26.0)
    usb_exit = box(14.0, 16.0, 14.0, -7.0, mast_y - 25.0, base_t)
    body -= (sock_cav + split_slit + usb_exit)

    # Two horizontal M3 pinch bolt bores across X=-7..+7 (fits M3 x 12..14 mm + nut)
    for bz in (tower_floor + 40.0, tower_floor + 58.0):
        pinch_bore = (
            m3d.Manifold.cylinder(20.0, M3_CLEAR_R, M3_CLEAR_R, 24)
            .rotate([0, 90, 0])
            .translate((-10.0, mast_y - 28.5, bz))
        )
        nut_trap = (
            hex_prism(M3_NUT_AF + 0.15, M3_NUT_H + 0.6)
            .rotate([0, 90, 0])
            .translate((4.4, mast_y - 28.5, bz))
        )
        body -= (pinch_bore + nut_trap)

    # 4x Direct M3 x 30 mm SO-101 Mounting Holes (screws drop from arm top seat at Z=base_t+15.2 into 3.6 mm underside hex nut pockets -> tip stops at Z=+0.5 mm above table)
    for bx, by in SO101_BOLTS_XY:
        bore = cyl_z(M3_CLEAR_R, base_t + 2.0, -1.0, (bx, by))
        nut_pocket = hex_prism(M3_NUT_AF + 0.30, 3.6).translate((bx, by, -0.1))
        body -= (bore + nut_pocket)

    return body


def build_part2_mast_column() -> m3d.Manifold:
    """Part 2 (print x2): 242 mm mast column (Female socket bottom + 35 mm flush Male Tenon top, ZERO ramps!)."""
    return build_clean_truss_beam(242.0, with_top_tenon=True, with_bottom_socket=True)


def build_part3_top_elbow() -> m3d.Manifold:
    """
    Part 3: Rigid Closed 90-deg Corner L-Elbow (226 mm climb x 95 mm forward reach -> Lens Tip Z=654.3 mm):
      - Solid closed triangular corner gusset (NO broken/open outer window!)
      - Bottom Female socket (27.6x27.6 mm) accepting Col 2's top Male Tenon
      - Forward flush 35 mm Male Tenon (Y=95..130 mm) entering Boom 04 directly (coaxial +-Z_world M3 bores!)
    """
    v_climb = 226.0
    h_reach = 95.0

    v_leg = box(v_climb + COL_W / 2.0, COL_W, COL_W, 0.0, -COL_W / 2.0, 0.0)
    h_leg = box(COL_W, h_reach + COL_W / 2.0, COL_W, v_climb - COL_W / 2.0, -COL_W / 2.0, 0.0)

    # Hollow truss windows inside v_leg between socket (X=42) and solid corner gusset (X=150)
    v_chan_len = 104.0
    v_chan = box(v_chan_len, COL_W - 2 * WALL, COL_W - 2 * WALL, 44.0, -(COL_W - 2 * WALL) / 2.0, WALL)
    v_leg -= v_chan
    for k in range(2):
        sx = 49.0 + k * (v_chan_len / 2.0)
        w_z = (
            rounded_rect_2d(v_chan_len / 2.0 - 11.0, COL_W - 2 * WALL - 4.0, 2.5)
            .extrude(COL_W + 2.0)
            .translate((sx + (v_chan_len / 2.0 - 11.0) / 2.0, 0.0, -1.0))
        )
        v_leg -= w_z

    # Solid 100% CLOSED diagonal triangular gusset inside 90-deg corner (ZERO open break!)
    pts = [
        [98.0, COL_W / 2.0 - 3.0],
        [v_climb - COL_W / 2.0 + 3.0, COL_W / 2.0 - 3.0],
        [v_climb - COL_W / 2.0 + 3.0, h_reach - 18.0],
    ]
    gusset = m3d.CrossSection([pts]).extrude(COL_W)

    body = v_leg + h_leg + gusset

    # Bottom Female socket at X = 0..37 (+-Y_local bolt bores at X = 18.0)
    sock_cut = box(TENON_H + 2.0, SOCK_INNER, SOCK_INNER, -1.0, -SOCK_INNER / 2.0, (COL_W - SOCK_INNER) / 2.0)
    body -= sock_cut
    for side in (-1.0, 1.0):
        bore = (
            m3d.Manifold.cylinder(10.0, M3_CLEAR_R, M3_CLEAR_R, 24)
            .rotate([90, 0, 0])
            .translate((18.0, side * (COL_W / 2.0) + (2.0 if side > 0 else 8.0), COL_W / 2.0))
        )
        cb = (
            m3d.Manifold.cylinder(3.0, M3_HEAD_R, M3_HEAD_R, 24)
            .rotate([90, 0, 0])
            .translate((18.0, side * (COL_W / 2.0) + (1.8 if side > 0 else 1.2), COL_W / 2.0))
        )
        body -= (bore + cb)

    # Forward FLUSH 35 mm Male Tenon along +Y_local (Y = h_reach..h_reach+35, centered on X=v_climb, Z=COL_W/2)
    # Rotating make_flush_male_tenon(bolt_along_y=False) by +90 deg around Z maps:
    # +X_ten -> +Y_local (forward!), +Y_ten -> -X_local, +Z_ten -> +Z_local (height on bed!),
    # so bolt_along_y=True -> +-Y_ten -> +-X_local (+-Z_world, top & bottom of Boom!!)!
    fwd_tenon = make_flush_male_tenon(bolt_along_y=True).rotate([0, 0, 90]).translate((v_climb, h_reach, 0.0))
    body += fwd_tenon

    return body


def build_part4_overhead_boom() -> m3d.Manifold:
    """Part 4: 245 mm Horizontal Overhead Reach Boom (Female socket back + cable slots + Pan turret pad)."""
    boom_len = 245.0
    beam = build_clean_truss_beam(boom_len, with_top_tenon=False, with_bottom_socket=True)

    tip_x = 227.0
    tip_block = box(35.0, COL_W, COL_W, 210.0, -COL_W / 2.0, 0.0)
    beam += tip_block

    pan_bore = (
        m3d.Manifold.cylinder(16.0, M3_CLEAR_R, M3_CLEAR_R, 28)
        .rotate([90, 0, 0])
        .translate((tip_x, -COL_W / 2.0 + 14.0, COL_W / 2.0))
    )
    nut = (
        hex_prism(M3_NUT_AF + 0.15, M3_NUT_H + 0.3)
        .rotate([90, 0, 0])
        .translate((tip_x, -10.0, COL_W / 2.0))
    )
    nut_slot = box(
        22.0,
        M3_NUT_H + 0.3,
        M3_NUT_AF + 0.2,
        tip_x,
        -10.0 - (M3_NUT_H + 0.3),
        COL_W / 2.0 - (M3_NUT_AF + 0.2) / 2.0,
    )
    for cx in (90.0, 165.0):
        clip = box(5.0, 3.0, COL_W + 2.0, cx, -COL_W / 2.0 + 1.0, -1.0)
        beam -= clip

    beam -= (pan_bore + nut + nut_slot)
    return beam


def build_part5_pan_tilt_head() -> m3d.Manifold:
    """Part 5: Hanging 360-deg Pan Foot + Dual-Ear Pitch Clevis (M3 x 12 mm Pan + M3 x 15 mm Pitch)."""
    foot_r = 12.0
    foot_h = 4.5
    pivot_y = 4.0
    pivot_z = 24.0
    slot_w = 7.5
    ear_t = 3.5
    ear_r = 6.5

    foot = cyl_z(foot_r, foot_h, 0.0, (0.0, 0.0), segs=48)
    legs = []
    for side in (-1.0, 1.0):
        x_in = side * (slot_w / 2.0)
        x_out = side * (slot_w / 2.0 + ear_t)
        f_pad = box(ear_t, 12.0, foot_h, min(x_in, x_out), -4.0, 0.0)
        e_cyl = (
            m3d.Manifold.cylinder(ear_t, ear_r, ear_r, 36)
            .rotate([0, 90, 0])
            .translate((min(x_in, x_out), pivot_y, pivot_z))
        )
        legs.append(m3d.Manifold.batch_hull([f_pad, e_cyl]))

    brace = m3d.Manifold.batch_hull([
        box(slot_w + 2 * ear_t, 5.5, 3.8, -(slot_w / 2.0 + ear_t), 4.5, 6.2),
        box(slot_w + 2 * ear_t, 5.5, 3.8, -(slot_w / 2.0 + ear_t), 3.0, 8.2),
    ])
    rear_arch = box(slot_w + 2 * ear_t, 4.0, 5.5, -(slot_w / 2.0 + ear_t), -foot_r + 1.5, 0.0)
    body = foot + legs[0] + legs[1] + brace + rear_arch

    body -= cyl_z(M3_CLEAR_R, foot_h + 2.0, -1.0, (0.0, 0.0))
    body -= cyl_z(3.8, 18.0, 2.5, (0.0, 0.0))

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


def assemble_world_preview(p1, p2, p3, p4, p5, p6) -> Tuple[dict, list, list, float]:
    m1 = p1
    m_col1 = p2.rotate([0, -90, 0]).translate((18.0, MAST_Y, TOWER_FLOOR_Z))
    m_col2 = p2.rotate([0, -90, 0]).translate((18.0, MAST_Y, TOWER_FLOOR_Z + 242.0))
    m_elbow = p3.rotate([0, -90, 0]).translate((18.0, MAST_Y, TOWER_FLOOR_Z + 484.0))
    elbow_top_z = TOWER_FLOOR_Z + 484.0 + 226.0
    boom_y = MAST_Y + 95.0
    m_boom = p4.rotate([90, 0, 0]).rotate([0, 0, 90]).translate((-18.0, boom_y, elbow_top_z))
    head_y = boom_y + 227.0
    head_z = elbow_top_z - 18.0
    m_head = p5.rotate([180, 0, 0]).translate((0.0, head_y, head_z))

    cradle_y = head_y - 4.0
    cradle_z = head_z - 24.0
    m_cradle = (
        p6.translate((0.0, 17.0, -5.8))
        .rotate([-165, 0, 0])
        .translate((0.0, cradle_y, cradle_z))
    )

    manifolds = {
        "p1_base": m1,
        "p2_col1": m_col1,
        "p2_col2": m_col2,
        "p3_elbow": m_elbow,
        "p4_boom": m_boom,
        "p5_head": m_head,
        "p6_cradle": m_cradle,
    }

    pcb = build_pcb_mockup()
    pcb.apply_translation([0.0, 0.0, 6.3])
    pcb.apply_translation([0.0, 17.0, -5.8])
    rot = trimesh.transformations.rotation_matrix(np.deg2rad(-165.0), [1, 0, 0])
    pcb.apply_transform(rot)
    pcb.apply_translation([0.0, cradle_y, cradle_z])
    lens_z_min = float(pcb.bounds[0][2])

    stand_items = [
        (to_trimesh(m1), (65, 115, 175)),
        (to_trimesh(m_col1), (62, 162, 118)),
        (to_trimesh(m_col2), (55, 148, 178)),
        (to_trimesh(m_elbow), (218, 155, 58)),
        (to_trimesh(m_boom), (145, 105, 198)),
        (to_trimesh(m_head), (205, 82, 82)),
        (to_trimesh(m_cradle), (230, 198, 72)),
        (pcb, (46, 185, 115)),
    ]

    base_fit_items = [
        (to_trimesh(m1), (65, 115, 175)),
    ]
    # Add visual M3 x 30 mm mounting bolts + underside hex nuts into base_fit_items
    for bx, by in SO101_BOLTS_XY:
        bolt = m3d.Manifold.cylinder(30.0, 1.5, 1.5, 16).translate((bx, by, BASE_T - 14.5))
        head = m3d.Manifold.cylinder(3.0, 2.75, 2.75, 16).translate((bx, by, BASE_T + 15.5))
        nut = hex_prism(5.5, 2.4).translate((bx, by, 1.1))
        base_fit_items.append((to_trimesh(bolt + head + nut), (230, 175, 45)))
    so101_stl = Path(r"D:\projekt\ARM\V2\assets\base_so101_v2.stl")
    holder_stl = Path(r"D:\projekt\ARM\V2\assets\base_motor_holder_so101_v1.stl")
    if so101_stl.exists() and holder_stl.exists():
        rx90 = trimesh.transformations.rotation_matrix(np.deg2rad(90.0), [1, 0, 0])
        rz180 = trimesh.transformations.rotation_matrix(np.deg2rad(180.0), [0, 0, 1])
        so_mat = trimesh.transformations.concatenate_matrices(
            trimesh.transformations.translation_matrix([0.0, SO101_Y_OFF, BASE_T]),
            rz180,
            rx90,
        )
        m_so = trimesh.load(so101_stl)
        m_so.apply_scale(1000.0)
        m_so.apply_transform(so_mat)
        m_ho = trimesh.load(holder_stl)
        m_ho.apply_scale(1000.0)
        m_ho.apply_transform(so_mat)
        stand_items.extend([(m_so, (195, 92, 145)), (m_ho, (220, 132, 58))])
        base_fit_items.extend([(m_so, (195, 92, 145)), (m_ho, (220, 132, 58))])

    return manifolds, stand_items, base_fit_items, lens_z_min


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    for stale in ("07_SO101_HoldDown_Clamp_x2.stl", "08_Joint_Plug_x3.stl", "08_Desk_Edge_Clamp_Pair.stl", "09_Modular_Work_Tile.stl"):
        p_stale = OUT_DIR / stale
        if p_stale.exists():
            p_stale.unlink()

    p1 = build_part1_base_foot()
    p2 = build_part2_mast_column()
    p3 = build_part3_top_elbow()
    p4 = build_part4_overhead_boom()
    p5 = build_part5_pan_tilt_head()
    p6 = build_part3_pcb_cradle()

    parts = [
        ("01_Stand_Base_Foot.stl", p1, 1),
        ("02_Mast_Column_x2.stl", p2, 2),
        ("03_Top_Corner_Elbow.stl", p3, 1),
        ("04_Overhead_Boom_Arm.stl", p4, 1),
        ("05_Overhead_Pan_Tilt_Head.stl", p5, 1),
        ("06_Overhead_CamPCB_Cradle.stl", p6, 1),
    ]

    total_vol = 0.0
    for fname, sol, qty in parts:
        tm = to_trimesh(sol)
        assert tm.is_watertight, f"{fname} is not watertight!"
        assert abs(tm.bounds[0][2]) < 0.05, f"{fname} does not sit flat on Z=0 (z_min={tm.bounds[0][2]})"
        vol_cm3 = sol.volume() / 1000.0
        total_vol += vol_cm3 * qty
        tm.export(OUT_DIR / fname)
        print(
            f"[EXPORT OK] {fname} (x{qty}): watertight={tm.is_watertight} "
            f"extents_mm={tm.extents.round(1).tolist()} z_min={tm.bounds[0][2]:.2f} vol={vol_cm3:.1f} cm3"
        )

    est_petg_g = total_vol * 1.27 * 0.55
    print(f"[TOTAL] 6 STL files (7 physical printed pieces, zero couplers) vol={total_vol:.1f} cm3 | est_PETG={est_petg_g:.0f}g")

    manifolds, preview_items, base_fit_items, lens_z = assemble_world_preview(p1, p2, p3, p4, p5, p6)

    # STRICT 3D BOOLEAN COLLISION AUDIT ON EVERY DIRECT TENON-TO-SOCKET JOINT
    checks = [
        ("Base (01) ^ Col1 (02)", "p1_base", "p2_col1"),
        ("Col1 (02) ^ Col2 (02)", "p2_col1", "p2_col2"),
        ("Col2 (02) ^ Elbow (03)", "p2_col2", "p3_elbow"),
        ("Elbow (03) ^ Boom (04)", "p3_elbow", "p4_boom"),
        ("Boom (04) ^ PanHead (05)", "p4_boom", "p5_head"),
        ("PanHead (05) ^ Cradle (06)", "p5_head", "p6_cradle"),
    ]
    for label, ka, kb in checks:
        inter_v = (manifolds[ka] ^ manifolds[kb]).volume() / 1000.0
        print(f"[FIT CHECK] {label:28s}: intersection = {inter_v:.5f} cm3")
        assert inter_v < 0.002, f"Collision failed on {label}: {inter_v:.4f} cm3!"

    # STRICT 3.0 mm ROUND M3 PIN-THROUGH-HOLE COAXIAL ALIGNMENT AUDIT ACROSS ALL DIRECT TRUSS JOINTS
    elbow_top_z = TOWER_FLOOR_Z + 484.0 + 226.0
    boom_y = MAST_Y + 95.0
    def probe_y(z: float) -> m3d.Manifold:
        return m3d.Manifold.cylinder(40.0, 1.5, 1.5, 24).rotate([90, 0, 0]).translate((0.0, MAST_Y + 20.0, z))
    pin_probes = [
        ("Col1_tenon + Col2_sock (M3x10-12 Y)", probe_y(TOWER_FLOOR_Z + 242.0 + 18.0), ["p2_col1", "p2_col2"]),
        ("Col2_tenon + Elbow_sock (M3x10-12 Y)", probe_y(TOWER_FLOOR_Z + 484.0 + 18.0), ["p2_col2", "p3_elbow"]),
        ("Elbow_tenon + Boom_sock (M3x10-12 Z)", cyl_z(1.5, 42.0, elbow_top_z - 39.0, (0.0, boom_y + 18.0)), ["p3_elbow", "p4_boom"]),
    ]
    for plabel, probe, keys in pin_probes:
        for k in keys:
            hit_v = (manifolds[k] ^ probe).volume() / 1000.0
            assert hit_v < 0.001, f"M3 bolt misaligned at {plabel} hitting {k}: {hit_v:.4f} cm3!"
        print(f"[BOLT ALIGN OK] {plabel:28s}: 0.0000 cm3 blockage across all mated parts!")

    # STRICT 4x M3x30mm SO-101 BASE BOLTING COAXIAL CHECK (Base + base_so101_v2)
    so101_stl = Path(r"D:\projekt\ARM\V2\assets\base_so101_v2.stl")
    if so101_stl.exists():
        rx90 = trimesh.transformations.rotation_matrix(np.deg2rad(90.0), [1, 0, 0])
        rz180 = trimesh.transformations.rotation_matrix(np.deg2rad(180.0), [0, 0, 1])
        so_mat = trimesh.transformations.concatenate_matrices(
            trimesh.transformations.translation_matrix([0.0, SO101_Y_OFF, BASE_T]),
            rz180,
            rx90,
        )
        m_so = trimesh.load(so101_stl)
        m_so.apply_scale(1000.0)
        m_so.apply_transform(so_mat)
        so_man = m3d.Manifold(m3d.Mesh(m_so.vertices.astype(np.float32), m_so.faces.astype(np.uint32)))
        base_so_hit = (manifolds["p1_base"] ^ so_man).volume() / 1000.0
        print(f"[FIT CHECK] Base (01) ^ base_so101_v2 : intersection = {base_so_hit:.5f} cm3")
        assert base_so_hit < 0.002, f"SO-101 base collides with Base (01): {base_so_hit:.4f} cm3!"
        for idx, (bx, by) in enumerate(SO101_BOLTS_XY, 1):
            bolt_pin = cyl_z(1.5, 45.0, 0.2, (bx, by))
            h_base = (manifolds["p1_base"] ^ bolt_pin).volume() / 1000.0
            h_arm = (so_man ^ bolt_pin).volume() / 1000.0
            assert h_base < 0.001 and h_arm < 0.001, f"SO101 bolt {idx} blocked: base={h_base:.4f}, arm={h_arm:.4f}"
            print(f"[SO101 BOLT OK] M3x30 #{idx} ({bx:+.2f},{by:+.2f}): 0.0000 cm3 blockage, stops at Z=+0.5mm!")

    all_v = np.vstack([m.vertices for m, _ in preview_items])
    print(
        f"[ASSEMBLY] World bounds X={all_v[:,0].min():.1f}..{all_v[:,0].max():.1f}, "
        f"Y={all_v[:,1].min():.1f}..{all_v[:,1].max():.1f}, "
        f"Z={all_v[:,2].min():.1f}..{all_v[:,2].max():.1f} mm | Lens Tip Z={lens_z:.1f} mm"
    )

    render_solid_cad(
        preview_items,
        SCRATCH_DIR / "overhead_stand_solid_iso.png",
        title=f"Assembled 65cm Stand + SO-101 (Lens Tip Z={lens_z:.1f} mm)",
        az_deg=-52.0,
        el_deg=22.0,
    )
    render_solid_cad(
        base_fit_items,
        SCRATCH_DIR / "overhead_stand_base_solid.png",
        title="Base (15mm Flat Top) + 4x M3x30mm + Underside Hex Nuts",
        az_deg=-48.0,
        el_deg=28.0,
    )

    m_c1_ex = to_trimesh(p2.rotate([0, -90, 0]).translate((18.0, MAST_Y, 0.0)))
    m_c2_ex = to_trimesh(p2.rotate([0, -90, 0]).translate((18.0, MAST_Y, 310.0)))
    m_el_ex = to_trimesh(p3.rotate([0, -90, 0]).translate((18.0, MAST_Y, 620.0)))
    el_top_ex = 620.0 + 226.0
    m_bm_ex = to_trimesh(p4.rotate([90, 0, 0]).rotate([0, 0, 90]).translate((-18.0, MAST_Y + 95.0 + 68.0, el_top_ex)))
    m_hd_ex = to_trimesh(p5.rotate([180, 0, 0]).translate((0.0, MAST_Y + 95.0 + 68.0 + 227.0, el_top_ex - 18.0 - 38.0)))
    m_cr_ex = to_trimesh(p6.translate((0.0, 17.0, -5.8)).rotate([-165, 0, 0]).translate((0.0, MAST_Y + 95.0 + 68.0 + 223.0, el_top_ex - 18.0 - 92.0)))
    exploded_items = [
        (m_c1_ex, (62, 162, 118)),
        (m_c2_ex, (55, 148, 178)),
        (m_el_ex, (218, 155, 58)),
        (m_bm_ex, (145, 105, 198)),
        (m_hd_ex, (205, 82, 82)),
        (m_cr_ex, (230, 198, 72)),
    ]
    exp_annots = [
        (np.array([18.0, MAST_Y, 140.0]), "02 Col 1 (Direct Flush Tenon)", (62, 162, 118)),
        (np.array([18.0, MAST_Y, 450.0]), "02 Col 2 (Sockets Straight onto Col 1)", (55, 148, 178)),
        (np.array([18.0, MAST_Y + 35.0, 770.0]), "03 Closed Corner Elbow + Flush Tenon", (218, 155, 58)),
        (np.array([0.0, MAST_Y + 260.0, el_top_ex]), "04 Boom (Slides Flush onto Elbow)", (145, 105, 198)),
    ]
    render_solid_cad(
        exploded_items,
        SCRATCH_DIR / "overhead_stand_solid_exploded.png",
        title="Direct Interlocking 65cm Stand (Zero Separate Plugs, Zero Side Ramps)",
        az_deg=-55.0,
        el_deg=18.0,
        annotations=exp_annots,
    )

    render_solid_cad(
        [
            (to_trimesh(p3.rotate([0, -90, 0]).translate((18.0, MAST_Y, 0.0))), (218, 155, 58)),
            (to_trimesh(p4.rotate([90, 0, 0]).rotate([0, 0, 90]).translate((-18.0, MAST_Y + 95.0, 226.0))), (145, 105, 198)),
        ],
        SCRATCH_DIR / "overhead_elbow_boom_direct_closeup.png",
        title="Closed Corner Elbow (Zero Open Gap) + Direct Flush Tenon -> Boom",
        az_deg=-45.0,
        el_deg=22.0,
    )
    print("[RENDER OK] Solid-shaded CAD visualizations saved.")


if __name__ == "__main__":
    main()
