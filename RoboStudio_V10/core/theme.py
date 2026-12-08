"""
RoboStudio V10 — Cohesive 2-3 Color Industrial Theme Palette (Dark & Light Mode).
Uses CustomTkinter (light_color, dark_color) tuples so live Dark/Light switching
updates every widget seamlessly without visual clutter.

Core Palette:
  1. Neutral Deep Slate / Clean Light Slate surfaces
  2. Primary Accent: Electric Cyan / Sky Blue (#0284C7 / #0EA5E9)
  3. Secondary Accent: Industrial Emerald (#059669 / #10B981)
  + Restrained semantic Amber (warning/calib) and Crimson (E-STOP / REC only)
"""

from __future__ import annotations

import customtkinter as ctk

# Surface hierarchy (Light, Dark)
BG_MAIN = ("#F1F5F9", "#0B1120")
CARD_BG = ("#FFFFFF", "#111A2E")
CARD_HEADER = ("#E8EEF6", "#16223A")
INPUT_BG = ("#F8FAFC", "#0D1526")
BORDER_COLOR = ("#CBD5E1", "#243451")

# Raw hex strings for PIL / tk.Canvas
BG_MAIN_LIGHT = "#F1F5F9"
BG_MAIN_DARK = "#0B1120"
CARD_BG_LIGHT = "#FFFFFF"
CARD_BG_DARK = "#111A2E"
INPUT_BG_LIGHT = "#F8FAFC"
INPUT_BG_DARK = "#0D1526"
BORDER_LIGHT = "#CBD5E1"
BORDER_DARK = "#243451"

# Typography
TEXT_PRIMARY = ("#0F172A", "#F1F5F9")
TEXT_MUTED = ("#475569", "#94A3B8")
TEXT_ON_ACCENT = ("#FFFFFF", "#FFFFFF")

# Neutral / Secondary Action Buttons
BTN_NEUTRAL = ("#E2E8F0", "#1E2C45")
HOVER_NEUTRAL = ("#CBD5E1", "#2A3D5E")
BTN_NEUTRAL_TEXT = ("#0F172A", "#F1F5F9")

# Primary Accent (Cyan / Sky Blue)
ACCENT_BLUE = ("#0284C7", "#0EA5E9")
HOVER_BLUE = ("#0369A1", "#0284C7")
BTN_INFO = ("#0369A1", "#0284C7")
HOVER_INFO = ("#075985", "#0369A1")

# Secondary Accent (Emerald — Run / Connected / Ready)
ACCENT_GREEN = ("#059669", "#10B981")
HOVER_GREEN = ("#047857", "#059669")

# Harmonized Teal & Indigo (mapped tightly onto Primary Cyan/Slate family)
ACCENT_TEAL = ("#0891B2", "#06B6D4")
HOVER_TEAL = ("#0E7490", "#0891B2")
ACCENT_PURPLE = ("#0284C7", "#38BDF8")
HOVER_PURPLE = ("#0369A1", "#0EA5E9")

# Safety / Semantic Accents (restrained usage: Calibrate, E-STOP, REC)
ACCENT_AMBER = ("#D97706", "#D97706")
HOVER_AMBER = ("#B45309", "#B45309")
ACCENT_RED = ("#DC2626", "#E11D48")
HOVER_RED = ("#B91C1C", "#BE123C")

# Tabview Navigation
TAB_SEG_BG = ("#E2E8F0", "#0F172A")
TAB_SEL_BG = ("#0284C7", "#0EA5E9")
TAB_SEL_HOVER = ("#0369A1", "#0284C7")
TAB_UNSEL_BG = ("#E2E8F0", "#16223A")
TAB_UNSEL_HOVER = ("#CBD5E1", "#1E2D4A")

# Status Indicator Text
STATUS_OK = ("#059669", "#34D399")
STATUS_WARN = ("#B45309", "#FBBF24")
STATUS_ERR = ("#DC2626", "#FB7185")
STATUS_INFO = ("#0284C7", "#38BDF8")
STATUS_PURPLE = ("#0369A1", "#7DD3FC")

# Dual-Pi Node Accents (aligned to Primary Cyan + Secondary Emerald)
NODE_A_BORDER = ("#0284C7", "#0EA5E9")
NODE_B_BORDER = ("#059669", "#10B981")
P1_TAG_COLOR = ("#0284C7", "#0EA5E9")
P2_TAG_COLOR = ("#059669", "#10B981")

# Oscilloscope / Live Telemetry Graph Colors
PLOT_PALETTE = {
    "Dark": {
        "bg": "#0A101E",
        "grid": "#1B2942",
        "axis": "#334155",
        "text": "#94A3B8",
        "title": "#F1F5F9",
        "badge_bg": "#16223A",
    },
    "Light": {
        "bg": "#F8FAFC",
        "grid": "#E2E8F0",
        "axis": "#94A3B8",
        "text": "#475569",
        "title": "#0F172A",
        "badge_bg": "#E2E8F0",
    },
}

# 6 crisp readable servo trace colors (J1..J6)
SERVO_COLORS = {
    1: "#0EA5E9",  # Sky Cyan (Base)
    2: "#10B981",  # Emerald (Shoulder)
    3: "#F59E0B",  # Amber (Elbow)
    4: "#38BDF8",  # Light Cyan (Wrist Pitch)
    5: "#A855F7",  # Violet (Wrist Roll)
    6: "#F43F5E",  # Rose (Gripper)
}


def resolve_hex(color: str | tuple[str, str], mode: str | None = None) -> str:
    """Resolve a CTk (light, dark) tuple into a concrete hex color string."""
    if isinstance(color, tuple) and len(color) == 2:
        cur = mode or ctk.get_appearance_mode()
        return color[0] if str(cur).lower() == "light" else color[1]
    return str(color)
