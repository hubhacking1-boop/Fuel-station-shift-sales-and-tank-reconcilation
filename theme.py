"""Design tokens for the Fuel Station UI (clean white system).

Centralised colour palette, typography and spacing so every module shares
a cohesive visual language. Pure Python - no external dependencies.
"""

# ------------------------------------------------------------------ #
# Colour palette (clean white system)
# ------------------------------------------------------------------ #
BG_MAIN = "#FFFFFF"        # white - main window background
BG_PANEL = "#F1F5F9"       # light panel / card surface
BG_PANEL_LIGHT = "#FFFFFF" # white card surface
BORDER = "#E2E8F0"         # subtle border
BORDER_FOCUS = "#CBD5E1"   # focus / hover border

ACCENT_BLUE = "#2563EB"    # electric blue - active nav / actions
ACCENT_BLUE_HOVER = "#3B82F6"
ACCENT_GREEN = "#10B981"   # emerald green - healthy / positive / live
ACCENT_GREEN_HOVER = "#22C55E"
ACCENT_AMBER = "#F59E0B"   # amber - pending / warning
ACCENT_RED = "#EF4444"     # red - alert / critical / shortage

TEXT_MAIN = "#0F172A"      # near-black primary text
TEXT_MUTED = "#475569"     # muted secondary text
TEXT_DIM = "#64748B"       # dim tertiary text

SUCCESS_BG = "#064E3B"
WARNING_BG = "#78350F"
ERROR_BG = "#7F1D1D"

INK_ON_BLUE = "#FFFFFF"
INK_ON_GREEN = "#FFFFFF"
INK_ON_AMBER = "#FFFFFF"
INK_ON_RED = "#FFFFFF"

# ------------------------------------------------------------------ #
# Typography
# ------------------------------------------------------------------ #
FONT_BRAND = ("Segoe UI", 15, "bold")
FONT_TITLE = ("Segoe UI", 17, "bold")
FONT_SUBTITLE = ("Segoe UI", 11)
FONT_LABEL = ("Segoe UI", 9)
FONT_LABEL_BOLD = ("Segoe UI", 9, "bold")
FONT_BODY = ("Segoe UI", 9)
FONT_BODY_BOLD = ("Segoe UI", 9, "bold")
FONT_KPI_VALUE = ("Segoe UI", 17, "bold")
FONT_KPI_LABEL = ("Segoe UI", 9)
FONT_KPI_TREND = ("Segoe UI", 8, "bold")
FONT_NAV = ("Segoe UI", 10)
FONT_NAV_BRAND = ("Segoe UI", 15, "bold")
FONT_TABLE_HEADER = ("Segoe UI", 9, "bold")
FONT_TABLE_ROW = ("Segoe UI", 9)
FONT_GAUGE = ("Segoe UI", 11, "bold")
FONT_STATUS = ("Segoe UI", 8, "bold")

# ------------------------------------------------------------------ #
# Spacing
# ------------------------------------------------------------------ #
PAD_XS = 3
PAD_S = 6
PAD_M = 12
PAD_L = 18
PAD_XL = 24

CARD_RADIUS = 12
BUTTON_H = 40
INPUT_H = 36

# ------------------------------------------------------------------ #
# Nav icons (unicode, no image assets required)
# ------------------------------------------------------------------ #
ICON_DASHBOARD = "\U0001F4CA"   # 📊
ICON_SHIFT = "\u26A1"           # ⚡
ICON_SALES = "\u26FD"           # ⛽
ICON_TANK = "\U0001F6B2"        # 🛲 (tank-ish)
ICON_RECONCILE = "\u2696"       # ⚖️
ICON_REPORTS = "\u25AC"         # ⬜
ICON_SETTINGS = "\u2699"        # ⚙️
ICON_EXIT = "\u23FB"            # ⏻
ICON_USER = "\U0001F464"        # 👤
ICON_LOGOUT = "\u25B6"          # ▶ (door/logout-ish)

ICON_MAP = {
    "Dashboard": ICON_DASHBOARD,
    "Shift Management": ICON_SHIFT,
    "Fuel Sales": ICON_SALES,
    "Tank Management": ICON_TANK,
    "Reconciliation": ICON_RECONCILE,
    "Reports": ICON_REPORTS,
    "Settings": ICON_SETTINGS,
    "User Management": ICON_USER,
    "Logout": ICON_LOGOUT,
    "Exit System": ICON_EXIT,
}
