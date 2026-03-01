"""
Design tokens — dark theme colour palette, typography, and layout constants.

All visual properties are centralised here so the entire application
appearance can be tuned from a single file.
"""

from __future__ import annotations


# ═══════════════════════════════════════════════════════════════════════════
# COLOUR PALETTE
# ═══════════════════════════════════════════════════════════════════════════

class Colors:
    """Dark theme color palette."""

    BACKGROUND      = "#0D0D0F"
    SURFACE         = "#18181C"
    SURFACE_ELEVATED = "#1E1E24"
    BORDER          = "#2A2A35"

    TEXT_PRIMARY    = "#F0F0F5"
    TEXT_SECONDARY  = "#8A8A99"

    ACCENT_BLUE     = "#3B7BF5"
    ACCENT_RED      = "#E5334A"
    ACCENT_GREEN    = "#27C77A"
    ACCENT_YELLOW   = "#F5A623"

    # Gradients (start, end)
    BACKUP_GRADIENT = ("#2D5BE3", "#3B7BF5")
    WIPE_GRADIENT   = ("#C0243A", "#E5334A")

    # Sidebar
    SIDEBAR_BG      = "#111114"
    SIDEBAR_HOVER   = "#1C1C22"
    SIDEBAR_ACTIVE  = "#22222A"

    # Input
    INPUT_BG        = "#14141A"
    INPUT_BORDER    = "#2A2A35"
    INPUT_FOCUS     = "#3B7BF5"


# ═══════════════════════════════════════════════════════════════════════════
# STATUS BADGE COLOURS
# ═══════════════════════════════════════════════════════════════════════════

class BadgeColors:
    """Background colours for each device status badge."""

    IDLE            = "#3A3A45"
    BACKED_UP       = "#1A3A6B"
    IN_PROGRESS     = "#5A3E00"
    WIPED           = "#0F3D28"
    LOCKED          = "#4A0D17"
    SYSTEM_DISK     = "#2A2A2A"


# ═══════════════════════════════════════════════════════════════════════════
# TYPOGRAPHY
# ═══════════════════════════════════════════════════════════════════════════

class Typography:
    """Font families and sizes."""

    FONT_FAMILY     = "Inter, Segoe UI, system-ui, sans-serif"
    MONO_FAMILY     = "JetBrains Mono, Consolas, monospace"

    HEADING_LARGE   = 22   # px, weight 700
    HEADING_MEDIUM  = 17   # px, weight 600
    BODY            = 14   # px, weight 400
    CAPTION         = 12   # px, weight 400
    MONO_SIZE       = 13   # px


# ═══════════════════════════════════════════════════════════════════════════
# LAYOUT
# ═══════════════════════════════════════════════════════════════════════════

class Layout:
    """Spacing and sizing constants (pixels)."""

    SIDEBAR_WIDTH       = 220
    CONTENT_PADDING     = 28
    DEVICE_CARD_WIDTH   = 300
    DEVICE_CARD_HEIGHT  = 180
    DEVICE_CARD_GAP     = 16
    ACTION_PANEL_WIDTH  = 560
    BORDER_RADIUS       = 10
    BORDER_RADIUS_SM    = 6
    BUTTON_HEIGHT       = 42
    INPUT_HEIGHT        = 40
