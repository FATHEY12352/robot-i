"""
Dataset Quality Verifier for Robo_I Studio V7.2
Checks episode counts, duration, start dead-time, gripper range, action smoothness,
and exports quick visual verification frames (top & wrist) to catch swapped cameras.
"""

from __future__ import annotations

import glob
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def verify_dataset(dataset_dir: Path | str, preview_out_dir: Optional[Path | str] = None) -> Tuple[bool, str, Dict[str, Any]]:
    ds_path = Path(dataset_dir)
    if not ds_path.exists() or not ds_path.is_dir():
        return False, f"مجلد الداتاسيت غير موجود: {ds_path}", {}

    parquet_files = sorted(glob.glob(str(ds_path / "data" / "**" / "*.parquet"), recursive=True))
    if not parquet_files:
        return False, f"لم يتم العثور على ملفات Parquet داخل: {ds_path}", {}

    try:
        import numpy as np
        import pandas as pd
    except ImportError as e:
        return False, f"مكتبة التحليل غير مثبتة (pandas/numpy): {e}", {}

    fps = 30.0
    info_path = ds_path / "meta" / "info.json"
    if info_path.exists():
        try:
            info = json.loads(info_path.read_text(encoding="utf-8"))
            fps = float(info.get("fps", 30.0))
        except Exception:
            pass

    dfs = [pd.read_parquet(f) for f in parquet_files]
    df = pd.concat(dfs, ignore_index=True)

    if "episode_index" not in df.columns or "action" not in df.columns:
        return False, "هيكل ملفات الداتاسيت غير مكتمل (ينقصه episode_index أو action).", {}

    ep_ids = sorted(df["episode_index"].unique().tolist())
    n_eps = len(ep_ids)
    total_frames = len(df)

    durations: List[float] = []
    dead_times_s: List[float] = []
    start_grippers: List[float] = []
    all_step_means: List[np.ndarray] = []
    all_step_maxs: List[np.ndarray] = []

    all_actions = np.stack(df["action"].values).astype(np.float32)
    grip_min = float(all_actions[:, 5].min()) if all_actions.shape[1] >= 6 else 0.0
    grip_max = float(all_actions[:, 5].max()) if all_actions.shape[1] >= 6 else 0.0

    for eid in ep_ids:
        ep = df[df["episode_index"] == eid]
        act = np.stack(ep["action"].values).astype(np.float32)
        durations.append(len(ep) / max(1.0, fps))
        if act.shape[1] >= 6:
            start_grippers.append(float(act[0, 5]))

        # Dead-time detection: how many frames from frame 0 stay within 2.5 deg of start pose
        deltas_from_start = np.max(np.abs(act - act[0]), axis=1)
        moved_idx = np.where(deltas_from_start > 2.5)[0]
        if len(moved_idx) > 0:
            dead_times_s.append(float(moved_idx[0]) / max(1.0, fps))
        else:
            dead_times_s.append(len(ep) / max(1.0, fps))

        if len(act) > 1:
            step_diff = np.abs(np.diff(act, axis=0))
            all_step_means.append(step_diff.mean(axis=0))
            all_step_maxs.append(step_diff.max(axis=0))

    mean_dur = float(np.mean(durations)) if durations else 0.0
    min_dur = float(np.min(durations)) if durations else 0.0
    max_dur = float(np.max(durations)) if durations else 0.0
    mean_dead = float(np.mean(dead_times_s)) if dead_times_s else 0.0
    max_dead = float(np.max(dead_times_s)) if dead_times_s else 0.0
    mean_start_grip = float(np.mean(start_grippers)) if start_grippers else 0.0
    mean_step_delta = np.mean(all_step_means, axis=0).round(2).tolist() if all_step_means else []
    max_step_delta = np.max(all_step_maxs, axis=0).round(2).tolist() if all_step_maxs else []

    # Export quick visual preview frames (top & wrist)
    saved_previews: Dict[str, str] = {}
    out_dir = Path(preview_out_dir) if preview_out_dir else (ds_path.parent.parent / "exports" / "dataset_preview")
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        import av
        from PIL import Image

        for cam_key in ("top", "wrist", "front"):
            vids = sorted(
                glob.glob(str(ds_path / "videos" / f"observation.images.{cam_key}" / "**" / "*.mp4"), recursive=True)
            )
            if vids:
                c = av.open(vids[0])
                target_frame = min(45, max(0, int(durations[0] * fps // 3))) if durations else 0
                frame_img = None
                for i, f in enumerate(c.decode(video=0)):
                    frame_img = f.to_ndarray(format="rgb24")
                    if i >= target_frame:
                        break
                c.close()
                if frame_img is not None:
                    out_file = out_dir / f"{ds_path.name}_{cam_key}_preview.png"
                    Image.fromarray(frame_img).save(out_file)
                    saved_previews[cam_key] = str(out_file)
    except Exception:
        pass

    warnings: List[str] = []
    if n_eps < 20:
        warnings.append(f"⚠️ عدد الحلقات قليل ({n_eps}) — يفضل 30 إلى 50 حلقة على الأقل.")
    if mean_dead > 1.0:
        warnings.append(
            f"⚠️ يوجد سكون/تأخير في بداية الحلقات بمعدل {mean_dead:.2f} ثانية (أقصى: {max_dead:.2f}s)! "
            "ابدأ الحركة فوراً عند Frame 0 في التسجيل القادم."
        )
    if (grip_max - grip_min) < 15.0:
        warnings.append(f"⚠️ نطاق حركة الجريبر ضيق جداً ({grip_min:.1f} .. {grip_max:.1f}).")
    if max_step_delta and max(max_step_delta) > 25.0:
        warnings.append(f"⚠️ يوجد قفزة مفاجئة في أوامر الليدر (Max Delta = {max(max_step_delta):.1f}°).")

    lines = [
        f"========== تقرير فحص جودة الداتاسيت: {ds_path.name} ==========",
        f"• عدد الحلقات: {n_eps} حلقة | إجمالي الإطارات: {total_frames} إطار ({fps:.0f} FPS)",
        f"• مدة الحلقة: المتوسط {mean_dur:.1f}s (الأقصر {min_dur:.1f}s | الأطول {max_dur:.1f}s)",
        f"• زمن السكون في البداية (Dead-time عند Frame 0): المتوسط {mean_dead:.2f}s | الأقصى {max_dead:.2f}s",
        f"• الجريبر: القيمة عند البداية {mean_start_grip:.1f}% | النطاق الكامل [{grip_min:.1f}% .. {grip_max:.1f}%]",
        f"• سلاسة الليدر (Mean Step Delta): {mean_step_delta}",
        f"• أقصى قفزة (Max Step Delta): {max_step_delta}",
    ]
    if saved_previews:
        for k, p in saved_previews.items():
            lines.append(f"• صورة معاينة ({k}): {p}")
    if warnings:
        lines.append("--- ملاحظات وتحذيرات ---")
        lines.extend(warnings)
    else:
        lines.append("✅ الداتاسيت ممتازة ومتوازنة وجاهزة للتدريب السحابي!")

    meta = {
        "dataset_name": ds_path.name,
        "episodes": n_eps,
        "frames": total_frames,
        "mean_duration_s": mean_dur,
        "mean_dead_time_s": mean_dead,
        "max_dead_time_s": max_dead,
        "gripper_start": mean_start_grip,
        "gripper_range": (grip_min, grip_max),
        "mean_step_delta": mean_step_delta,
        "max_step_delta": max_step_delta,
        "previews": saved_previews,
        "warnings": warnings,
    }
    return True, "\n".join(lines), meta
