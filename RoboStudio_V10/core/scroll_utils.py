"""
RoboStudio V10 — Universal Smooth Scroll & Multi-Monitor Reflow Guard.

Fixes two classic CustomTkinter/Windows issues reported in V9:
1. Mouse-wheel scrolling fails when hovering over child labels/frames/buttons inside a
   CTkScrollableFrame. We install a single root-level wheel router that walks up from
   the hovered widget to the nearest CTkScrollableFrame (preserving native scrolling for
   Text/CTkTextbox widgets).
2. Dragging the window between monitors of different resolutions/DPI or resizing causes
   clipped/missing widgets inside scrollable canvases. A debounced <Configure> guard
   recalculates canvas scrollregions and child frame widths cleanly.
"""

from __future__ import annotations

import platform
import tkinter as tk
from typing import List, Optional
import weakref

import customtkinter as ctk


class ScrollAndLayoutGuard:
    """Manages smooth mouse-wheel scrolling and multi-monitor layout reflow for a CTk root."""

    def __init__(self, root: ctk.CTk):
        self.root = root
        self._scroll_frames: List[weakref.ref] = []
        self._reflow_job: Optional[str] = None
        self._last_geom: tuple[int, int, int, int] = (0, 0, 0, 0)
        self._install_bindings()

    def register(self, scrollable: ctk.CTkScrollableFrame) -> ctk.CTkScrollableFrame:
        self._scroll_frames.append(weakref.ref(scrollable))
        return scrollable

    def _install_bindings(self) -> None:
        if platform.system() in ("Windows", "Darwin"):
            self.root.bind_all("<MouseWheel>", self._on_mousewheel, add="+")
        else:
            self.root.bind_all("<Button-4>", self._on_linux_scroll_up, add="+")
            self.root.bind_all("<Button-5>", self._on_linux_scroll_down, add="+")
        self.root.bind("<Configure>", self._on_root_configure, add="+")

    @staticmethod
    def _find_scroll_canvas(widget: Optional[tk.Misc]) -> Optional[tk.Canvas]:
        """Walk up widget ancestry to find the nearest CTkScrollableFrame canvas."""
        cur = widget
        while cur is not None:
            # Let textboxes / combobox popups handle their own wheel events
            if isinstance(cur, (tk.Text, tk.Listbox)):
                return None
            if isinstance(cur, ctk.CTkScrollableFrame):
                canvas = getattr(cur, "_parent_canvas", None)
                if canvas is not None:
                    return canvas
            cur = getattr(cur, "master", None)
        return None

    def _scroll_canvas(self, event: tk.Event, units: int) -> None:
        try:
            widget = event.widget
            if isinstance(widget, str):
                widget = self.root.nametowidget(widget)
        except Exception:
            widget = None
        canvas = self._find_scroll_canvas(widget)
        if canvas is None:
            return
        try:
            # Only scroll if content actually overflows viewport
            bbox = canvas.bbox("all")
            if bbox is None:
                return
            content_h = bbox[3] - bbox[1]
            view_h = canvas.winfo_height()
            if content_h <= view_h + 2:
                return
            canvas.yview_scroll(units, "units")
        except Exception:
            pass

    def _on_mousewheel(self, event: tk.Event) -> None:
        delta = getattr(event, "delta", 0)
        if delta == 0:
            return
        if platform.system() == "Darwin":
            units = -1 if delta > 0 else 1
        else:
            units = int(-1 * (delta / 120)) * 3
            if units == 0:
                units = -3 if delta > 0 else 3
        self._scroll_canvas(event, units)

    def _on_linux_scroll_up(self, event: tk.Event) -> None:
        self._scroll_canvas(event, -3)

    def _on_linux_scroll_down(self, event: tk.Event) -> None:
        self._scroll_canvas(event, 3)

    def _on_root_configure(self, event: tk.Event) -> None:
        if event.widget is not self.root:
            return
        geom = (
            self.root.winfo_x(),
            self.root.winfo_y(),
            self.root.winfo_width(),
            self.root.winfo_height(),
        )
        if geom == self._last_geom:
            return
        self._last_geom = geom
        if self._reflow_job is not None:
            try:
                self.root.after_cancel(self._reflow_job)
            except Exception:
                pass
        self._reflow_job = self.root.after(140, self.reflow_all)

    def reflow_all(self) -> None:
        """Refresh scrollregions and canvas widths so moving between monitors never hides controls."""
        self._reflow_job = None
        alive = []
        for ref in self._scroll_frames:
            sf = ref()
            if sf is None:
                continue
            try:
                if not sf.winfo_exists():
                    continue
                alive.append(ref)
                canvas = getattr(sf, "_parent_canvas", None)
                if canvas is not None and canvas.winfo_ismapped():
                    bbox = canvas.bbox("all")
                    if bbox is not None:
                        canvas.configure(scrollregion=bbox)
                    # Keep inner window width synced to canvas width
                    cw = canvas.winfo_width()
                    if cw > 40:
                        for item in canvas.find_all():
                            if canvas.type(item) == "window":
                                canvas.itemconfigure(item, width=cw)
            except Exception:
                pass
        self._scroll_frames = alive
