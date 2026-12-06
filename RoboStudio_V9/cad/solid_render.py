"""
Fast Vectorized Solid-Shaded 3D CAD Renderer (NumPy Z-Buffer + Crease & Silhouette Outlines).
Produces SolidWorks-style shaded technical renders (no messy wireframes!) for STL assemblies.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import trimesh
from PIL import Image, ImageDraw


def _camera_basis(az_deg: float, el_deg: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    az, el = np.deg2rad(az_deg), np.deg2rad(el_deg)
    # Camera looks from direction `fwd` toward origin
    fwd = np.array([
        np.cos(el) * np.cos(az),
        np.cos(el) * np.sin(az),
        np.sin(el),
    ])
    right = np.array([-np.sin(az), np.cos(az), 0.0])
    up = np.cross(fwd, right)
    up /= np.linalg.norm(up)
    return right, up, fwd  # (u, v, depth_toward_cam)


def render_solid_cad(
    items: List[Tuple[trimesh.Trimesh, Tuple[int, int, int]]],
    out_path: Path,
    title: str = "",
    az_deg: float = 128.0,
    el_deg: float = 24.0,
    size: int = 1100,
    bg_color: Tuple[int, int, int] = (242, 245, 249),
    annotations: Optional[List[Tuple[np.ndarray, str, Tuple[int, int, int]]]] = None,
) -> None:
    right, up, fwd = _camera_basis(az_deg, el_deg)

    all_u, all_v = [], []
    prepared = []
    for mesh, base_rgb in items:
        verts = np.asarray(mesh.vertices, dtype=np.float64)
        faces = np.asarray(mesh.faces, dtype=np.int32)
        u = verts @ right
        v = verts @ up
        d = verts @ fwd  # larger = closer to camera
        all_u.append(u)
        all_v.append(v)

        # Triangle normals & backface cull
        v0 = verts[faces[:, 0]]
        v1 = verts[faces[:, 1]]
        v2 = verts[faces[:, 2]]
        fn = np.cross(v1 - v0, v2 - v0)
        lens = np.linalg.norm(fn, axis=1, keepdims=True)
        valid = (lens[:, 0] > 1e-9)
        fn = fn[valid] / lens[valid]
        faces_v = faces[valid]

        ndotcam = fn @ fwd
        front = ndotcam > -0.05  # mild margin avoids grazing gaps
        fn = fn[front]
        faces_v = faces_v[front]
        if len(faces_v) == 0:
            continue

        # Two-light CAD studio illumination
        L1 = np.array([-0.45, -0.55, 0.70]); L1 /= np.linalg.norm(L1)
        L2 = np.array([0.65, 0.35, 0.67]); L2 /= np.linalg.norm(L2)
        diff1 = np.clip(fn @ L1, 0.0, 1.0)
        diff2 = np.clip(fn @ L2, 0.0, 1.0)
        cam_shade = np.clip(fn @ fwd, 0.0, 1.0)
        intensity = np.clip(0.30 + 0.44 * diff1 + 0.16 * diff2 + 0.18 * cam_shade, 0.22, 1.05)

        tri_rgb = np.clip(np.asarray(base_rgb, dtype=np.float64)[None, :] * intensity[:, None], 0, 255).astype(np.uint8)
        prepared.append((u, v, d, faces_v, tri_rgb))

    ua = np.concatenate(all_u)
    va = np.concatenate(all_v)
    span = max(float(np.ptp(ua)), float(np.ptp(va)), 1.0) * 1.18
    uc = float((ua.min() + ua.max()) / 2.0)
    vc = float((va.min() + va.max()) / 2.0)

    scale = size / span
    zbuf = np.full((size, size), -1e12, dtype=np.float32)
    idbuf = np.full((size, size), -1, dtype=np.int32)
    rgb = np.empty((size, size, 3), dtype=np.uint8)
    rgb[:, :] = np.asarray(bg_color, dtype=np.uint8)

    for obj_id, (u, v, d, faces_v, tri_rgb) in enumerate(prepared):
        px = (u - uc) * scale + size * 0.5
        py = size * 0.5 - (v - vc) * scale

        x0, x1, x2 = px[faces_v[:, 0]], px[faces_v[:, 1]], px[faces_v[:, 2]]
        y0, y1, y2 = py[faces_v[:, 0]], py[faces_v[:, 1]], py[faces_v[:, 2]]
        z0, z1, z2 = d[faces_v[:, 0]], d[faces_v[:, 1]], d[faces_v[:, 2]]

        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        keep = np.abs(area) > 0.05
        x0, x1, x2 = x0[keep], x1[keep], x2[keep]
        y0, y1, y2 = y0[keep], y1[keep], y2[keep]
        z0, z1, z2 = z0[keep], z1[keep], z2[keep]
        area = area[keep]
        cols = tri_rgb[keep]

        xmin = np.maximum(0, np.floor(np.minimum(x0, np.minimum(x1, x2))).astype(np.int32))
        xmax = np.minimum(size - 1, np.ceil(np.maximum(x0, np.maximum(x1, x2))).astype(np.int32))
        ymin = np.maximum(0, np.floor(np.minimum(y0, np.minimum(y1, y2))).astype(np.int32))
        ymax = np.minimum(size - 1, np.ceil(np.maximum(y0, np.maximum(y1, y2))).astype(np.int32))

        for k in range(len(x0)):
            ix0, ix1, iy0, iy1 = int(xmin[k]), int(xmax[k]), int(ymin[k]), int(ymax[k])
            if ix1 < ix0 or iy1 < iy0:
                continue
            xs = np.arange(ix0, ix1 + 1, dtype=np.float64)[None, :] + 0.5
            ys = np.arange(iy0, iy1 + 1, dtype=np.float64)[:, None] + 0.5
            inv_a = 1.0 / area[k]
            w0 = ((x1[k] - xs) * (y2[k] - ys) - (x2[k] - xs) * (y1[k] - ys)) * inv_a
            w1 = ((x2[k] - xs) * (y0[k] - ys) - (x0[k] - xs) * (y2[k] - ys)) * inv_a
            w2 = 1.0 - w0 - w1
            mask = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not np.any(mask):
                continue
            z_vals = (w0 * z0[k] + w1 * z1[k] + w2 * z2[k]).astype(np.float32)
            sub_z = zbuf[iy0 : iy1 + 1, ix0 : ix1 + 1]
            hit = mask & (z_vals > sub_z)
            if np.any(hit):
                sub_z[hit] = z_vals[hit]
                rgb[iy0 : iy1 + 1, ix0 : ix1 + 1][hit] = cols[k]
                idbuf[iy0 : iy1 + 1, ix0 : ix1 + 1][hit] = obj_id

    # Crisp depth-discontinuity & part-boundary outlines (no cluttered internal diagonal lines!)
    valid_px = zbuf > -1e11
    dz_x = np.abs(np.diff(zbuf, axis=1, prepend=zbuf[:, :1]))
    dz_y = np.abs(np.diff(zbuf, axis=0, prepend=zbuf[:1, :]))
    did_x = np.diff(idbuf, axis=1, prepend=idbuf[:, :1]) != 0
    did_y = np.diff(idbuf, axis=0, prepend=idbuf[:1, :]) != 0
    depth_thresh = max(1.8, span * 0.008)
    edges = valid_px & ((dz_x > depth_thresh) | (dz_y > depth_thresh) | did_x | did_y)
    rgb[edges] = np.array([28, 34, 42], dtype=np.uint8)

    img = Image.fromarray(rgb, mode="RGB")
    draw = ImageDraw.Draw(img)

    # Clean header title + scale bar
    if title:
        draw.rectangle([16, 14, min(size - 16, 18 + len(title) * 8 + 20), 42], fill=(28, 35, 45))
        draw.text((26, 22), title, fill=(245, 248, 252))

    # Optional crisp callout badges
    if annotations:
        for pos3, label, col in annotations:
            p = np.asarray(pos3, dtype=np.float64)
            pu = float(p @ right)
            pv = float(p @ up)
            px_i = int((pu - uc) * scale + size * 0.5)
            py_i = int(size * 0.5 - (pv - vc) * scale)
            px_i = max(10, min(size - 180, px_i))
            py_i = max(50, min(size - 32, py_i))
            draw.ellipse([px_i - 5, py_i - 5, px_i + 5, py_i + 5], fill=col, outline=(25, 30, 38), width=2)
            bx = px_i + 10
            by = py_i - 10
            bw = len(label) * 6 + 14
            draw.rectangle([bx, by, bx + bw, by + 20], fill=(24, 30, 40), outline=col, width=1)
            draw.text((bx + 6, by + 4), label, fill=(248, 250, 252))

    img.save(out_path)
