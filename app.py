"""Frontend: modern dark Tkinter desktop application for the fuel station.

Dark slate/navy theme with elevated cards, electric-blue accents,
KPI cards, tank gauges, searchable tables and toast notifications.
All business logic lives in the backend (FuelManager); this layer only
calls backend methods and refreshes the view reactively.
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.dirname(os.path.abspath(__file__))
for _d in (ROOT_DIR, FRONTEND_DIR):
    if _d not in sys.path:
        sys.path.insert(0, _d)

from backend.fuel_manager import FuelManager, FuelManagerError  # noqa: E402
from theme import (  # noqa: E402
    BG_MAIN, BG_PANEL, BG_PANEL_LIGHT, BORDER, BORDER_FOCUS,
    ACCENT_BLUE, ACCENT_BLUE_HOVER, ACCENT_GREEN, ACCENT_GREEN_HOVER,
    ACCENT_AMBER, ACCENT_RED, TEXT_MAIN, TEXT_MUTED, TEXT_DIM,
    FONT_BRAND, FONT_TITLE, FONT_SUBTITLE, FONT_LABEL, FONT_LABEL_BOLD,
    FONT_BODY, FONT_BODY_BOLD,     FONT_KPI_VALUE, FONT_KPI_LABEL,
    FONT_NAV, PAD_XS, PAD_S, PAD_M, PAD_L, PAD_XL, ICON_MAP, FONT_STATUS,
)
from widgets import (  # noqa: E402
    KpiCard, TankGauge, Toast, ModernTreeview, PrimaryButton,
    GhostButton, DangerButton, InputRow, Section,
)

FUEL_TYPES = ("Petrol", "Diesel")
SHIFT_TYPES = ("Morning", "Evening", "Night")


class App(tk.Toplevel):
    def __init__(self, parent, manager=None, current_user=None, on_logout=None):
        super().__init__(parent)
        self.parent = parent
        self.manager = manager if manager is not None else FuelManager()
        self.current_user = current_user
        self.on_logout = on_logout
        self.current_view = None
        self.nav_buttons = {}
        self.toast = None

        self.title("Fuel Station - Shift Sales & Tank Reconciliation")
        self.geometry("1300x800")
        self.minsize(1100, 700)
        self.configure(bg=BG_MAIN)

        self._build_layout()
        self._tick_clock()
        self.show_dashboard()

    # ------------------------------------------------------------------ #
    # Layout shell
    # ------------------------------------------------------------------ #
    def _build_layout(self):
        # Sidebar
        self.sidebar = tk.Frame(self, bg=BG_PANEL, width=250)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        # Brand header
        brand = tk.Frame(self.sidebar, bg=BG_PANEL)
        brand.pack(fill=tk.X, padx=PAD_M, pady=(PAD_M, PAD_S))
        tk.Label(brand, text="FUEL STATION", bg=BG_PANEL, fg=TEXT_MAIN,
                 font=FONT_BRAND).pack(anchor="w")
        tk.Label(brand, text="v5.2  \u2022  ONLINE", bg=BG_PANEL, fg=ACCENT_GREEN,
                 font=FONT_STATUS).pack(anchor="w", pady=(2, 0))

        # Navigation
        nav_frame = tk.Frame(self.sidebar, bg=BG_PANEL)
        nav_frame.pack(fill=tk.X, padx=PAD_S, pady=(0, PAD_M))

        nav_items = [
            ("Dashboard", self.show_dashboard),
            ("Shift Management", self.show_shift_management),
            ("Fuel Sales", self.show_fuel_sales),
            ("Tank Management", self.show_tank_management),
            ("Reconciliation", self.show_reconciliation),
            ("Reports", self.show_reports),
            ("Settings", self.show_settings),
            ("User Management", self.show_user_management),
        ]
        for text, cmd in nav_items:
            btn = self._nav_button(nav_frame, text, cmd, ICON_MAP.get(text, ""))
            btn.pack(fill=tk.X, pady=PAD_XS)
            self.nav_buttons[text] = btn

        # Bottom utility
        util = tk.Frame(self.sidebar, bg=BG_PANEL)
        util.pack(side=tk.BOTTOM, fill=tk.X, padx=PAD_M, pady=PAD_M)

        # Logged-in user info
        if self.current_user:
            user_lbl = tk.Label(util, text="User: %s" % self.current_user.get("role", "Operator"),
                                bg=BG_PANEL, fg=TEXT_MAIN, font=FONT_STATUS)
            user_lbl.pack(anchor="w", pady=(0, PAD_XS))
            tk.Label(util, text="[%s]" % self.current_user.get("username", "admin"),
                     bg=BG_PANEL, fg=TEXT_DIM, font=("Segoe UI", 8)).pack(anchor="w", pady=(0, PAD_XS))

        # System live status
        tk.Label(util, text="\u25CF System live", bg=BG_PANEL,
                 fg=ACCENT_GREEN, font=FONT_STATUS).pack(anchor="w", pady=(0, PAD_XS))
        # Sync Live button
        GhostButton(util, "Sync Live", command=self._refresh_current,
                    icon="\u21BB").pack(fill=tk.X, pady=(0, PAD_XS))
        # Settings
        GhostButton(util, "Settings", command=self.show_settings,
                    icon=ICON_MAP["Settings"]).pack(fill=tk.X, pady=(0, PAD_XS))
        # Logout
        GhostButton(util, "Logout", command=self._logout,
                    icon=ICON_MAP["Logout"]).pack(fill=tk.X, pady=(0, PAD_XS))
        # Exit
        DangerButton(util, "Exit System", command=self._exit_confirm,
                     icon=ICON_MAP["Exit System"]).pack(fill=tk.X)

        # Content area
        self.content = tk.Frame(self, bg=BG_MAIN)
        self.content.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.container = tk.Frame(self.content, bg=BG_MAIN)
        self.container.pack(fill=tk.BOTH, expand=True, padx=PAD_L, pady=PAD_L)

        # Status bar
        self.status = tk.Label(self.content, text="Ready", bg=BG_PANEL,
                               fg=TEXT_MUTED, font=FONT_STATUS, anchor="w",
                               padx=PAD_M, pady=PAD_XS)
        self.status.pack(side=tk.BOTTOM, fill=tk.X)

    def _nav_button(self, parent, text, command, icon=""):
        btn = tk.Button(parent, text=("%s  %s" % (icon, text)).strip(),
                        command=command, bg=BG_PANEL, fg=TEXT_MUTED,
                        activebackground=BORDER_FOCUS,
                        activeforeground=TEXT_MAIN, font=FONT_NAV,
                        bd=0, padx=PAD_M, pady=PAD_S, cursor="hand2",
                        relief=tk.FLAT, anchor="w")
        btn.bind("<Enter>", lambda e: self._nav_hover(btn, True))
        btn.bind("<Leave>", lambda e: self._nav_hover(btn, False))
        return btn

    def _nav_hover(self, btn, entering):
        active = self.current_view
        txt = btn.cget("text").split("  ", 1)[-1] if "  " in btn.cget("text") \
            else btn.cget("text")
        is_active = txt == active
        if entering and not is_active:
            btn.config(bg=BORDER_FOCUS, fg=TEXT_MAIN)
        elif not entering and not is_active:
            btn.config(bg=BG_PANEL, fg=TEXT_MUTED)
        elif is_active:
            btn.config(bg=ACCENT_BLUE, fg="#FFFFFF")

    def _highlight_nav(self, active):
        self.current_view = active
        for text, btn in self.nav_buttons.items():
            txt = text
            if txt == active:
                btn.config(bg=ACCENT_BLUE, fg="#FFFFFF")
            else:
                btn.config(bg=BG_PANEL, fg=TEXT_MUTED)

    # ------------------------------------------------------------------ #
    # Clock / header
    # ------------------------------------------------------------------ #
    def _tick_clock(self):
        now = datetime.now()
        self._clock_text = now.strftime("%A, %b %d, %Y  \u2022  %H:%M:%S")
        if hasattr(self, "_clock_lbl"):
            self._clock_lbl.config(text=self._clock_text)
        self.after(1000, self._tick_clock)

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _clear_container(self):
        for w in self.container.winfo_children():
            w.destroy()

    def _set_status(self, msg, color=TEXT_MUTED):
        self.status.config(text=msg, fg=color)

    def _notify(self, msg, kind="success"):
        self._set_status(msg, {
            "success": ACCENT_GREEN,
            "warning": ACCENT_AMBER,
            "error": ACCENT_RED,
            "info": ACCENT_BLUE,
        }.get(kind, TEXT_MUTED))
        if self.toast:
            self.toast.destroy()
        self.toast = Toast(self, msg, kind=kind)

    def _error(self, msg):
        messagebox.showerror("Error", msg, parent=self)
        self._set_status(msg, ACCENT_RED)

    def _refresh_current(self):
        """Re-render the currently active view so data stays reactive."""
        view = self.current_view
        if view == "Dashboard":
            self.show_dashboard()
        elif view == "Shift Management":
            self.show_shift_management()
        elif view == "Fuel Sales":
            self.show_fuel_sales()
        elif view == "Tank Management":
            self.show_tank_management()
        elif view == "Reconciliation":
            self.show_reconciliation()
        elif view == "Reports":
            self.show_reports()
        elif view == "Settings":
            self.show_settings()
        elif view == "User Management":
            self.show_user_management()

    def _money(self, val):
        settings = self.manager.get_settings()
        cur = settings.get("currency", "PKR")
        return "%s %.2f" % (cur, float(val or 0))

    # ------------------------------------------------------------------ #
    # Header block (page title + utility bar)
    # ------------------------------------------------------------------ #
    def _build_page_header(self, title, subtitle=None, actions=None):
        hdr = tk.Frame(self.container, bg=BG_MAIN)
        hdr.pack(fill=tk.X, pady=(0, PAD_M))

        left = tk.Frame(hdr, bg=BG_MAIN)
        left.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Label(left, text=title, bg=BG_MAIN, fg=TEXT_MAIN,
                 font=FONT_TITLE).pack(anchor="w")
        if subtitle:
            tk.Label(left, text=subtitle, bg=BG_MAIN, fg=TEXT_MUTED,
                     font=FONT_SUBTITLE).pack(anchor="w", pady=(2, 0))

        right = tk.Frame(hdr, bg=BG_MAIN)
        right.pack(side=tk.RIGHT)
        # Clock on top row
        self._clock_lbl = tk.Label(right, text=self._clock_text, bg=BG_MAIN,
                                   fg=TEXT_DIM, font=FONT_LABEL)
        self._clock_lbl.pack(anchor="e", pady=(0, PAD_XS))
        # Actions stacked below the clock
        if actions:
            act_col = tk.Frame(right, bg=BG_MAIN)
            act_col.pack(anchor="e")
            for act in actions:
                act.pack(anchor="e", pady=(0, PAD_XS))
        return hdr

    # ------------------------------------------------------------------ #
    # Dashboard
    # ------------------------------------------------------------------ #
    def show_dashboard(self):
        self._clear_container()
        self._highlight_nav("Dashboard")
        data = self.manager.dashboard()
        settings = data["settings"]

        # ------------------------------------------------------------------ #
        # Page header bar
        # ------------------------------------------------------------------ #
        header = tk.Frame(self.container, bg=BG_MAIN)
        header.pack(fill=tk.X, pady=(0, PAD_L))

        left = tk.Frame(header, bg=BG_MAIN)
        left.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Label(left, text="Dashboard Summary", bg=BG_MAIN, fg=TEXT_MAIN,
                 font=FONT_TITLE).pack(anchor="w")
        tk.Label(left, text="Welcome back, %s \u2022 Station #%s \u2022 %s" % (
            self.current_user.get("role", "Operator") if self.current_user else settings.get("manager_name", "Manager"),
            settings.get("station_id", "04"),
            self._clock_text), bg=BG_MAIN, fg=TEXT_MUTED,
                 font=FONT_SUBTITLE).pack(anchor="w", pady=(2, 0))

        right = tk.Frame(header, bg=BG_MAIN)
        right.pack(side=tk.RIGHT)
        self._clock_lbl = tk.Label(right, text=self._clock_text, bg=BG_MAIN,
                                   fg=TEXT_DIM, font=FONT_LABEL)
        self._clock_lbl.pack(anchor="e", pady=(0, PAD_XS))

        alert_pill = tk.Label(right,
                              text="Alerts (%d)" % data["alert_count"],
                              bg=ACCENT_RED if data["alert_count"]
                              else BG_PANEL_LIGHT,
                              fg="#FFFFFF", font=FONT_LABEL_BOLD,
                              padx=PAD_M, pady=PAD_S)
        alert_pill.pack(anchor="e", pady=(0, PAD_XS))

        # ------------------------------------------------------------------ #
        # KPI cards row
        # ------------------------------------------------------------------ #
        kpi_row = tk.Frame(self.container, bg=BG_MAIN)
        kpi_row.pack(fill=tk.X, pady=(0, PAD_M))

        trend = data["sales_trend"]
        up = trend["change"] >= 0
        trend_color = ACCENT_GREEN if up else ACCENT_RED
        trend_icon = "\u2191" if up else "\u2193"
        trend_text = "%s %s%% vs prev. day" % (
            trend_icon, abs(trend["change_pct"]))

        cards = [
            ("Total Revenue", self._money(data["total_sales"]),
             trend_text, trend_color, ACCENT_BLUE),
            ("Fuel Sold", "%.2f Liters" % data["total_fuel_sold"],
             "across all shifts", ACCENT_GREEN, ACCENT_BLUE),
            ("Total Shifts", "%d total" % data["total_shifts"],
             "%d open \u2022 %d closed" % (
                 data["open_shifts"], data["closed_shifts"]),
             ACCENT_GREEN, ACCENT_BLUE),
            ("Open Shifts", "%d pending" % data["open_shifts"],
             "Requires review" if data["open_shifts"] else "All closed",
             ACCENT_AMBER if data["open_shifts"] else ACCENT_GREEN,
             ACCENT_BLUE),
        ]
        for i, (title, value, sub, tcolor, accent) in enumerate(cards):
            card = KpiCard(kpi_row, title, value, sub,
                           trend=None, trend_color=tcolor, accent=accent)
            card.grid(row=0, column=i, padx=PAD_S, sticky="nsew")
            kpi_row.grid_columnconfigure(i, weight=1)

        # ------------------------------------------------------------------ #
        # Row: Tank Stock (gauges) | Reconciliation summary
        # ------------------------------------------------------------------ #
        mid_row = tk.Frame(self.container, bg=BG_MAIN)
        mid_row.pack(fill=tk.X, pady=(0, PAD_M))
        mid_row.grid_columnconfigure(0, weight=2)
        mid_row.grid_columnconfigure(1, weight=1)

        # Left: Tank gauges + diagnostics
        tank_sec = Section(mid_row, "Current Tank Stock",
                           "Live levels vs capacity")
        tank_sec.grid(row=0, column=0, sticky="nsew", padx=(0, PAD_S))

        gauge_row = tk.Frame(tank_sec.body, bg=BG_PANEL)
        gauge_row.pack(fill=tk.X, padx=PAD_M, pady=(0, PAD_M))

        for fuel in FUEL_TYPES:
            det = data["tank_details"][fuel]
            status = "Safe Level"
            if det["percent"] < 20:
                status = "Critical Low"
            elif det["percent"] < 50:
                status = "Low Warning"
            gauge = TankGauge(gauge_row, fuel.upper(), det["current"],
                              det["capacity"], status=status)
            gauge.pack(side=tk.LEFT, padx=PAD_S, fill=tk.BOTH, expand=True)

        diag = tk.Frame(tank_sec.body, bg=BG_PANEL_LIGHT,
                        highlightbackground=BORDER, highlightthickness=1)
        diag.pack(fill=tk.X, padx=PAD_M, pady=(0, PAD_M))
        tk.Label(diag, text="Tank Diagnostics", bg=BG_PANEL_LIGHT,
                 fg=TEXT_MAIN, font=FONT_LABEL_BOLD).pack(
                     anchor="w", padx=PAD_M, pady=(PAD_M, PAD_S))
        for fuel in FUEL_TYPES:
            det = data["tank_details"][fuel]
            row = tk.Frame(diag, bg=BG_PANEL_LIGHT)
            row.pack(fill=tk.X, padx=PAD_M, pady=PAD_S)
            tk.Label(row, text=fuel.upper(), bg=BG_PANEL_LIGHT,
                     fg=TEXT_MUTED, font=FONT_LABEL).pack(side=tk.LEFT)
            tk.Label(row, text="%.1f%%" % det["percent"],
                     bg=BG_PANEL_LIGHT, fg=TEXT_MAIN,
                     font=FONT_LABEL_BOLD).pack(side=tk.RIGHT)
            sub = tk.Frame(diag, bg=BG_PANEL_LIGHT)
            sub.pack(fill=tk.X, padx=PAD_M, pady=(0, PAD_S))
            tk.Label(sub, text="Exp: %.2f L \u2022 Act: %s" % (
                det["expected"],
                "%.2f L" % det["actual"] if det["actual"] is not None
                else "\u2014"), bg=BG_PANEL_LIGHT, fg=TEXT_DIM,
                     font=FONT_STATUS).pack(anchor="w")

        # Right: Reconciliation summary
        rec_sec = Section(mid_row, "Latest Reconciliation",
                          "Expected vs actual closing stock variance")
        rec_sec.grid(row=0, column=1, sticky="nsew", padx=(PAD_S, 0))

        rec = data["reconciliation"]
        has_rec = any(v is not None for v in rec.values())
        if has_rec:
            rec_body = tk.Frame(rec_sec.body, bg=BG_PANEL)
            rec_body.pack(fill=tk.BOTH, expand=True, padx=PAD_M, pady=(0, PAD_M))
            for fuel in FUEL_TYPES:
                r = rec[fuel]
                if r is None:
                    continue
                diff_color = ACCENT_GREEN if r["status"] == "Balanced" else (
                    ACCENT_AMBER if r["status"] == "Excess" else ACCENT_RED)
                card = tk.Frame(rec_body, bg=BG_PANEL_LIGHT,
                                highlightbackground=BORDER,
                                highlightthickness=1)
                card.pack(fill=tk.X, pady=PAD_S)
                top = tk.Frame(card, bg=BG_PANEL_LIGHT)
                top.pack(fill=tk.X, padx=PAD_M, pady=(PAD_M, 2))
                tk.Label(top, text=fuel.upper(), bg=BG_PANEL_LIGHT,
                         fg=TEXT_MUTED, font=FONT_LABEL).pack(side=tk.LEFT)
                tk.Label(top, text=r["status"], bg=BG_PANEL_LIGHT,
                         fg=diff_color, font=FONT_LABEL_BOLD).pack(side=tk.RIGHT)
                mid = tk.Frame(card, bg=BG_PANEL_LIGHT)
                mid.pack(fill=tk.X, padx=PAD_M, pady=2)
                tk.Label(mid, text="Exp: %.2f L" % r["expected"],
                         bg=BG_PANEL_LIGHT, fg=TEXT_MAIN,
                         font=FONT_LABEL).pack(side=tk.LEFT)
                tk.Label(mid, text="Act: %.2f L" % r["actual"],
                         bg=BG_PANEL_LIGHT, fg=TEXT_MAIN,
                         font=FONT_LABEL).pack(side=tk.LEFT, padx=(PAD_M, 0))
                bot = tk.Frame(card, bg=BG_PANEL_LIGHT)
                bot.pack(fill=tk.X, padx=PAD_M, pady=(2, PAD_M))
                tk.Label(bot, text="Diff: %.2f L" % r["difference"],
                         bg=BG_PANEL_LIGHT, fg=diff_color,
                         font=FONT_LABEL_BOLD).pack(side=tk.LEFT)
        else:
            empty = tk.Frame(rec_sec.body, bg=BG_PANEL)
            empty.pack(fill=tk.BOTH, expand=True, padx=PAD_M, pady=(0, PAD_M))
            tk.Label(empty, text="No reconciliation data",
                     bg=BG_PANEL, fg=TEXT_DIM,
                     font=FONT_LABEL).pack(expand=True)

        # ------------------------------------------------------------------ #
        # Alerts summary
        # ------------------------------------------------------------------ #
        if data["alerts"]:
            alert_sec = Section(self.container, "Active Alerts",
                                "Attention required")
            alert_sec.pack(fill=tk.X, pady=(0, PAD_M))
            for al in data["alerts"]:
                arow = tk.Frame(alert_sec.body, bg=BG_PANEL_LIGHT,
                                highlightbackground=BORDER,
                                highlightthickness=1)
                arow.pack(fill=tk.X, padx=PAD_M, pady=PAD_XS)
                tk.Label(arow, text=al["fuel_type"].upper(),
                         bg=BG_PANEL_LIGHT, fg=TEXT_MAIN,
                         font=FONT_LABEL_BOLD).pack(
                             side=tk.LEFT, padx=PAD_M, pady=PAD_S)
                tk.Label(arow, text="%s level" % al["level"].upper(),
                         bg=BG_PANEL_LIGHT, fg=ACCENT_RED,
                         font=FONT_STATUS).pack(side=tk.LEFT, padx=PAD_M)
                tk.Label(arow,
                         text="%.2f L / thr. %.2f L" % (
                             al["current"], al["threshold"]),
                         bg=BG_PANEL_LIGHT, fg=TEXT_DIM,
                         font=FONT_LABEL).pack(
                             side=tk.RIGHT, padx=PAD_M, pady=PAD_S)

        # ------------------------------------------------------------------ #
        # Recent sales & activities
        # ------------------------------------------------------------------ #
        act_sec = Section(self.container, "Recent Sales & Activities",
                          "Latest transactions across all shifts")
        act_sec.pack(fill=tk.BOTH, expand=True)

        toolbar = tk.Frame(act_sec.body, bg=BG_PANEL)
        toolbar.pack(fill=tk.X, pady=(0, PAD_S), padx=PAD_M)
        search_var = tk.StringVar()

        def make_search():
            ent = tk.Entry(toolbar, textvariable=search_var, bg=BG_MAIN,
                           fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                           highlightbackground=BORDER,
                           highlightcolor=ACCENT_BLUE,
                           highlightthickness=1, bd=0, font=FONT_BODY,
                           relief=tk.FLAT)
            ent.insert(0, "Search transactions\u2026")
            ent.config(fg=TEXT_DIM)
            ent.pack(side=tk.LEFT, padx=(0, PAD_S))
            return ent

        search_ent = make_search()
        filter_var = tk.StringVar(value="All")
        filter_menu = ttk.Combobox(toolbar, textvariable=filter_var,
                                   values=["All", "Petrol", "Diesel"],
                                   state="readonly", width=12)
        filter_menu.pack(side=tk.LEFT, padx=(0, PAD_S))
        GhostButton(toolbar, "Refresh", command=self._refresh_current,
                    icon="\u21BB").pack(side=tk.RIGHT)

        cols = ("Type", "Fuel", "Liters", "Total", "Date", "Time", "Status")
        tree = ModernTreeview(act_sec.body, columns=cols, show="headings",
                              height=8)
        widths = [70, 90, 90, 110, 120, 90, 100]
        for c, w in zip(cols, widths):
            tree.heading(c, text=c)
            tree.column(c, width=w, anchor=tk.W)
        tree.pack(fill=tk.BOTH, expand=True, padx=PAD_M, pady=(0, PAD_M))

        def populate_acts(*_):
            for i in tree.get_children():
                tree.delete(i)
            q = search_ent.get().lower()
            if q == "search transactions\u2026":
                q = ""
            f = filter_var.get()
            for act in data["recent_activities"]:
                if q and q not in (act["fuel_type"] + act["shift_id"] +
                                   act["date"]).lower():
                    continue
                if f != "All" and act["fuel_type"] != f:
                    continue
                time = act["timestamp"][11:19] if act["timestamp"] else ""
                tree.insert("", tk.END, values=(
                    act["type"], act["fuel_type"],
                    "%.2f L" % act["liters"],
                    self._money(act["total_sales"]), act["date"], time,
                    act["status"]))

        search_ent.bind("<KeyRelease>", populate_acts)
        filter_menu.bind("<<ComboboxSelected>>", populate_acts)
        populate_acts()

    # ------------------------------------------------------------------ #
    # Shift Management
    # ------------------------------------------------------------------ #
    def show_shift_management(self):
        self._clear_container()
        self._highlight_nav("Shift Management")
        settings = self.manager.get_settings()

        self._build_page_header("Shift Management",
                                "Create, view and close station shifts")

        # Create shift form
        form = Section(self.container, "Create New Shift",
                       "Assign an attendant and select shift type")
        form.pack(fill=tk.X, pady=(0, PAD_M))

        row = tk.Frame(form.body, bg=BG_PANEL)
        row.pack(fill=tk.X, pady=PAD_S)

        self.shift_type_var = tk.StringVar(value=SHIFT_TYPES[0])
        self.emp_var = tk.StringVar()
        self.shift_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))

        tk.Label(row, text="Shift Type", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=0, sticky="w", padx=PAD_S, pady=PAD_S)
        type_menu = ttk.Combobox(row, textvariable=self.shift_type_var,
                                 values=SHIFT_TYPES, state="readonly", width=14)
        type_menu.grid(row=0, column=1, padx=PAD_S, pady=PAD_S)

        tk.Label(row, text="Attendant", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=2, sticky="w", padx=PAD_S, pady=PAD_S)
        emp_ent = tk.Entry(row, textvariable=self.emp_var, bg=BG_MAIN, fg=TEXT_MAIN,
                           insertbackground=TEXT_MAIN, highlightbackground=BORDER,
                           highlightcolor=ACCENT_BLUE, highlightthickness=1, bd=0,
                           font=FONT_BODY, relief=tk.FLAT, width=20)
        emp_ent.grid(row=0, column=3, padx=PAD_S, pady=PAD_S)

        tk.Label(row, text="Date", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=4, sticky="w", padx=PAD_S, pady=PAD_S)
        date_ent = tk.Entry(row, textvariable=self.shift_date_var, bg=BG_MAIN,
                            fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                            highlightbackground=BORDER, highlightcolor=ACCENT_BLUE,
                            highlightthickness=1, bd=0, font=FONT_BODY, relief=tk.FLAT,
                            width=14)
        date_ent.grid(row=0, column=5, padx=PAD_S, pady=PAD_S)

        btn_row = tk.Frame(form.body, bg=BG_PANEL)
        btn_row.pack(fill=tk.X, pady=(PAD_S, 0))
        PrimaryButton(btn_row, "Create Shift", command=self._do_create_shift,
                      icon="\u2795").pack(side=tk.LEFT)

        # Shift records list
        list_sec = Section(self.container, "Shift Records",
                           "Open vs closed shifts with status indicators")
        list_sec.pack(fill=tk.BOTH, expand=True)

        cols = ("Shift ID", "Type", "Attendant", "Date", "Status", "Created")
        self.shift_tree = ModernTreeview(list_sec.body, columns=cols,
                                         show="headings", height=10)
        for c in cols:
            self.shift_tree.heading(c, text=c)
            self.shift_tree.column(c, width=150, anchor=tk.W)
        self.shift_tree.pack(fill=tk.BOTH, expand=True, pady=(0, PAD_S))

        btn_row2 = tk.Frame(list_sec.body, bg=BG_PANEL)
        btn_row2.pack(fill=tk.X)
        GhostButton(btn_row2, "Refresh", command=self._load_shifts_tree,
                    icon="\u21BB").pack(side=tk.LEFT, padx=(0, PAD_S))
        DangerButton(btn_row2, "Close Selected Shift",
                     command=self._close_selected_shift,
                     icon="\u274C").pack(side=tk.LEFT)

        self._load_shifts_tree()

    def _do_create_shift(self):
        try:
            self.manager.create_shift(
                self.shift_type_var.get(),
                self.emp_var.get(),
                self.shift_date_var.get(),
            )
            self._notify("Shift created successfully.")
            self.emp_var.set("")
            self._load_shifts_tree()
            self._refresh_current()
        except FuelManagerError as e:
            self._error(str(e))

    def _load_shifts_tree(self):
        for i in self.shift_tree.get_children():
            self.shift_tree.delete(i)
        for s in self.manager.get_shifts():
            status = s["status"]
            tag = "open" if status == "Open" else "closed"
            self.shift_tree.insert("", tk.END, values=(
                s["shift_id"], s["shift_type"], s["employee_name"],
                s["date"], status, s["created_at"][11:19]), tags=(tag,))
        self.shift_tree.tag_configure("open", foreground=ACCENT_GREEN)
        self.shift_tree.tag_configure("closed", foreground=TEXT_DIM)

    def _close_selected_shift(self):
        sel = self.shift_tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select a shift.", parent=self)
            return
        item = self.shift_tree.item(sel[0])
        shift_id = item["values"][0]
        status = item["values"][4]
        if status == "Closed":
            messagebox.showinfo("Info", "Shift %s is already closed." % shift_id,
                                parent=self)
            return
        if messagebox.askyesno("Confirm", "Close shift %s?" % shift_id,
                               parent=self):
            try:
                self.manager.close_shift(shift_id)
                self._notify("Shift closed.")
                self._load_shifts_tree()
                self._refresh_current()
            except FuelManagerError as e:
                self._error(str(e))

    # ------------------------------------------------------------------ #
    # Fuel Sales
    # ------------------------------------------------------------------ #
    def show_fuel_sales(self):
        self._clear_container()
        self._highlight_nav("Fuel Sales")
        settings = self.manager.get_settings()

        self._build_page_header("Fuel Sales",
                                "Record dispensed fuel against an open shift")

        form = Section(self.container, "Record New Sale",
                       "Select fuel, enter liters and price \u2022 total calculates live")
        form.pack(fill=tk.X, pady=(0, PAD_M))

        row = tk.Frame(form.body, bg=BG_PANEL)
        row.pack(fill=tk.X, pady=PAD_S)

        self.sale_shift_var = tk.StringVar()
        self.sale_fuel_var = tk.StringVar(value=FUEL_TYPES[0])
        self.sale_liters_var = tk.StringVar()
        self.sale_price_var = tk.StringVar()
        self.sale_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.sale_total_var = tk.StringVar(value="Total: %s 0.00" %
                                           settings.get("currency", "PKR"))

        # Build open-shift dropdown values
        open_shifts = [s for s in self.manager.get_shifts()
                       if s["status"] == "Open"]
        shift_options = ["%s \u2022 %s \u2022 %s" % (
            s["shift_id"], s["shift_type"], s["employee_name"])
            for s in open_shifts]
        self._open_shifts_map = {
            "%s \u2022 %s \u2022 %s" % (
                s["shift_id"], s["shift_type"], s["employee_name"]): s["shift_id"]
            for s in open_shifts}

        fields = [
            ("Open Shift", self.sale_shift_var, 26),
            ("Fuel", self.sale_fuel_var, 14),
            ("Liters", self.sale_liters_var, 14),
            ("Price / L", self.sale_price_var, 14),
            ("Date", self.sale_date_var, 14),
        ]
        for i, (label, var, width) in enumerate(fields):
            tk.Label(row, text=label, bg=BG_PANEL, fg=TEXT_MUTED,
                     font=FONT_LABEL).grid(row=0, column=i * 2, sticky="w",
                                           padx=PAD_S, pady=PAD_S)
            if label == "Fuel":
                fuel_menu = ttk.Combobox(row, textvariable=var, values=FUEL_TYPES,
                                         state="readonly", width=width)
                fuel_menu.grid(row=0, column=i * 2 + 1, padx=PAD_S, pady=PAD_S)
                fuel_menu.bind("<<ComboboxSelected>>",
                               self._on_fuel_selected)
                ent = fuel_menu
            elif label == "Open Shift":
                shift_menu = ttk.Combobox(row, textvariable=var,
                                          values=shift_options,
                                          state="readonly", width=width)
                shift_menu.grid(row=0, column=i * 2 + 1, padx=PAD_S, pady=PAD_S)
                if shift_options:
                    shift_menu.current(0)
                ent = shift_menu
            else:
                ent = tk.Entry(row, textvariable=var, bg=BG_MAIN, fg=TEXT_MAIN,
                               insertbackground=TEXT_MAIN,
                               highlightbackground=BORDER,
                               highlightcolor=ACCENT_BLUE, highlightthickness=1,
                               bd=0, font=FONT_BODY, relief=tk.FLAT, width=width)
                ent.grid(row=0, column=i * 2 + 1, padx=PAD_S, pady=PAD_S)
            if label in ("Liters", "Price / L"):
                ent.bind("<KeyRelease>", self._calc_sale_total)

        # Total row (below the input fields, right-aligned)
        total_row = tk.Frame(form.body, bg=BG_PANEL)
        total_row.pack(fill=tk.X, pady=(PAD_S, 0))
        tk.Label(total_row, text="Total Sales:", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL_BOLD).pack(side=tk.LEFT)
        tk.Label(total_row, textvariable=self.sale_total_var, bg=BG_PANEL,
                 fg=ACCENT_BLUE, font=FONT_KPI_VALUE).pack(side=tk.LEFT,
                                                           padx=(PAD_S, 0))

        btn_row = tk.Frame(form.body, bg=BG_PANEL)
        btn_row.pack(fill=tk.X, pady=(PAD_S, 0))
        PrimaryButton(btn_row, "Record Sale", command=self._do_record_sale,
                      icon="\u2705").pack(side=tk.LEFT)

        # Sales history
        list_sec = Section(self.container, "Sales History",
                           "All recorded transactions")
        list_sec.pack(fill=tk.BOTH, expand=True)

        toolbar = tk.Frame(list_sec.body, bg=BG_PANEL)
        toolbar.pack(fill=tk.X, pady=(0, PAD_S))
        GhostButton(toolbar, "Refresh", command=self._load_sales_tree,
                    icon="\u21BB").pack(side=tk.LEFT)

        cols = ("Sale ID", "Shift ID", "Fuel Type", "Liters", "Price / L",
                "Total Sales", "Date", "Time")
        self.sale_tree = ModernTreeview(list_sec.body, columns=cols,
                                        show="headings", height=10)
        widths = [100, 90, 90, 80, 90, 110, 110, 90]
        for c, w in zip(cols, widths):
            self.sale_tree.heading(c, text=c)
            self.sale_tree.column(c, width=w, anchor=tk.W)
        self.sale_tree.pack(fill=tk.BOTH, expand=True)

        self._load_sales_tree()

    def _on_fuel_selected(self, event=None):
        """Auto-populate price from settings when fuel type changes."""
        fuel = self.sale_fuel_var.get()
        prices = self.manager.get_settings().get("fuel_prices", {})
        price = prices.get(fuel)
        if price is not None:
            self.sale_price_var.set("%.2f" % price)
        self._calc_sale_total()

    def _calc_sale_total(self, event=None):
        settings = self.manager.get_settings()
        cur = settings.get("currency", "PKR")
        try:
            liters = float(self.sale_liters_var.get() or 0)
            price = float(self.sale_price_var.get() or 0)
            self.sale_total_var.set("Total: %s %.2f" % (cur, round(liters * price, 2)))
        except ValueError:
            self.sale_total_var.set("Total: %s 0.00" % cur)

    def _do_record_sale(self):
        try:
            shift_id = self._open_shifts_map.get(
                self.sale_shift_var.get(), self.sale_shift_var.get())
            self.manager.record_sale(
                shift_id,
                self.sale_fuel_var.get(),
                float(self.sale_liters_var.get() or 0),
                float(self.sale_price_var.get() or 0),
                self.sale_date_var.get(),
            )
            self._notify("Sale recorded \u2022 tank stock updated.")
            self.sale_liters_var.set("")
            self.sale_price_var.set("")
            self.sale_total_var.set("Total: %s 0.00" %
                                    self.manager.get_settings().get("currency", "PKR"))
            self._load_sales_tree()
            self._refresh_current()
        except (FuelManagerError, ValueError) as e:
            self._error(str(e))

    def _load_sales_tree(self):
        for i in self.sale_tree.get_children():
            self.sale_tree.delete(i)
        for s in self.manager.get_sales():
            self.sale_tree.insert("", tk.END, values=(
                s["sale_id"], s["shift_id"], s["fuel_type"],
                "%.2f" % s["liters"], "%.2f" % s["price_per_liter"],
                self._money(s["total_sales"]), s["date"],
                s["timestamp"][11:19]))

    # ------------------------------------------------------------------ #
    # Tank Management
    # ------------------------------------------------------------------ #
    def show_tank_management(self):
        self._clear_container()
        self._highlight_nav("Tank Management")
        settings = self.manager.get_settings()

        self._build_page_header("Tank Management",
                                "Monitor volumes, deliveries and stock levels")

        form = Section(self.container, "Tank Stock Actions",
                       "Set opening stock or record a fuel delivery")
        form.pack(fill=tk.X, pady=(0, PAD_M))

        row = tk.Frame(form.body, bg=BG_PANEL)
        row.pack(fill=tk.X, pady=PAD_S)

        self.tank_fuel_var = tk.StringVar(value=FUEL_TYPES[0])
        self.tank_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.tank_opening_var = tk.StringVar()
        self.tank_received_var = tk.StringVar()

        tk.Label(row, text="Fuel", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=0, sticky="w", padx=PAD_S, pady=PAD_S)
        ttk.Combobox(row, textvariable=self.tank_fuel_var, values=FUEL_TYPES,
                     state="readonly", width=14).grid(row=0, column=1, padx=PAD_S, pady=PAD_S)

        tk.Label(row, text="Date", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=2, sticky="w", padx=PAD_S, pady=PAD_S)
        tk.Entry(row, textvariable=self.tank_date_var, bg=BG_MAIN, fg=TEXT_MAIN,
                 insertbackground=TEXT_MAIN, highlightbackground=BORDER,
                 highlightcolor=ACCENT_BLUE, highlightthickness=1, bd=0,
                 font=FONT_BODY, relief=tk.FLAT, width=14).grid(
                     row=0, column=3, padx=PAD_S, pady=PAD_S)

        tk.Label(row, text="Opening (L)", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=4, sticky="w", padx=PAD_S, pady=PAD_S)
        tk.Entry(row, textvariable=self.tank_opening_var, bg=BG_MAIN, fg=TEXT_MAIN,
                 insertbackground=TEXT_MAIN, highlightbackground=BORDER,
                 highlightcolor=ACCENT_BLUE, highlightthickness=1, bd=0,
                 font=FONT_BODY, relief=tk.FLAT, width=14).grid(
                     row=0, column=5, padx=PAD_S, pady=PAD_S)

        tk.Label(row, text="Received (L)", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=6, sticky="w", padx=PAD_S, pady=PAD_S)
        tk.Entry(row, textvariable=self.tank_received_var, bg=BG_MAIN, fg=TEXT_MAIN,
                 insertbackground=TEXT_MAIN, highlightbackground=BORDER,
                 highlightcolor=ACCENT_BLUE, highlightthickness=1, bd=0,
                 font=FONT_BODY, relief=tk.FLAT, width=14).grid(
                     row=0, column=7, padx=PAD_S, pady=PAD_S)

        btn_row = tk.Frame(form.body, bg=BG_PANEL)
        btn_row.pack(fill=tk.X, pady=(PAD_S, 0))
        PrimaryButton(btn_row, "Set Opening Stock", command=self._do_set_opening,
                      icon="\u270D").pack(side=tk.LEFT, padx=(0, PAD_S))
        PrimaryButton(btn_row, "Add Fuel Received", command=self._do_receive_fuel,
                      icon="\u2705").pack(side=tk.LEFT)

        # Tank list with gauges
        list_sec = Section(self.container, "Tank Records",
                           "Current levels per fuel type and date")
        list_sec.pack(fill=tk.BOTH, expand=True)

        gauge_row = tk.Frame(list_sec.body, bg=BG_PANEL)
        gauge_row.pack(fill=tk.X, pady=(0, PAD_M))
        for fuel in FUEL_TYPES:
            dated = [t for t in self.manager.get_all_tanks() if t["fuel_type"] == fuel]
            det = None
            if dated:
                det = max(dated, key=lambda t: t["date"])
            cur = det["available_stock"] if det else 0.0
            cap = float(settings.get("tank_capacities", {}).get(fuel, 8000.0))
            status = "Safe Level"
            if det and det["actual_closing_stock"] is not None:
                pct = (cur / cap) * 100 if cap else 0
                status = "Critical Low" if pct < 20 else ("Low Warning" if pct < 50 else "Safe Level")
            gauge = TankGauge(gauge_row, fuel, cur, cap, status=status)
            gauge.pack(side=tk.LEFT, padx=PAD_S, fill=tk.BOTH, expand=True)

        cols = ("Tank ID", "Fuel Type", "Date", "Opening Stock",
                "Fuel Received", "Fuel Sold", "Expected Closing",
                "Actual Closing", "Updated")
        self.tank_tree = ModernTreeview(list_sec.body, columns=cols,
                                        show="headings", height=8)
        widths = [90, 90, 110, 100, 100, 90, 110, 110, 130]
        for c, w in zip(cols, widths):
            self.tank_tree.heading(c, text=c)
            self.tank_tree.column(c, width=w, anchor=tk.W)
        self.tank_tree.pack(fill=tk.BOTH, expand=True, pady=(0, PAD_S))

        btn_row2 = tk.Frame(list_sec.body, bg=BG_PANEL)
        btn_row2.pack(fill=tk.X)
        GhostButton(btn_row2, "Refresh", command=self._load_tank_tree,
                    icon="\u21BB").pack(side=tk.LEFT)

        self._load_tank_tree()

    def _do_set_opening(self):
        try:
            self.manager.set_opening_stock(
                self.tank_fuel_var.get(),
                self.tank_date_var.get(),
                float(self.tank_opening_var.get() or 0),
            )
            self._notify("Opening stock set.")
            self.tank_opening_var.set("")
            self._load_tank_tree()
            self._refresh_current()
        except (FuelManagerError, ValueError) as e:
            self._error(str(e))

    def _do_receive_fuel(self):
        try:
            self.manager.receive_fuel(
                self.tank_fuel_var.get(),
                self.tank_date_var.get(),
                float(self.tank_received_var.get() or 0),
            )
            self._notify("Fuel delivery recorded.")
            self.tank_received_var.set("")
            self._load_tank_tree()
            self._refresh_current()
        except (FuelManagerError, ValueError) as e:
            self._error(str(e))

    def _load_tank_tree(self):
        for i in self.tank_tree.get_children():
            self.tank_tree.delete(i)
        for t in self.manager.get_all_tanks():
            actual = t["actual_closing_stock"]
            actual_str = "%.2f" % actual if actual is not None else "\u2014"
            self.tank_tree.insert("", tk.END, values=(
                t["tank_id"], t["fuel_type"], t["date"],
                "%.2f" % t["opening_stock"], "%.2f" % t["fuel_received"],
                "%.2f" % t["fuel_sold"], "%.2f" % t["expected_closing_stock"],
                actual_str, t["updated_at"][11:19]))

    # ------------------------------------------------------------------ #
    # Reconciliation
    # ------------------------------------------------------------------ #
    def show_reconciliation(self):
        self._clear_container()
        self._highlight_nav("Reconciliation")

        self._build_page_header("Tank Reconciliation",
                                "Compare expected vs physical closing stock")

        form = Section(self.container, "Reconcile Tank",
                       "Enter the physical dip reading to calculate variance")
        form.pack(fill=tk.X, pady=(0, PAD_M))

        row = tk.Frame(form.body, bg=BG_PANEL)
        row.pack(fill=tk.X, pady=PAD_S)

        self.rec_fuel_var = tk.StringVar(value=FUEL_TYPES[0])
        self.rec_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.rec_actual_var = tk.StringVar()

        tk.Label(row, text="Fuel", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=0, sticky="w", padx=PAD_S, pady=PAD_S)
        ttk.Combobox(row, textvariable=self.rec_fuel_var, values=FUEL_TYPES,
                     state="readonly", width=14).grid(row=0, column=1, padx=PAD_S, pady=PAD_S)

        tk.Label(row, text="Date", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=2, sticky="w", padx=PAD_S, pady=PAD_S)
        tk.Entry(row, textvariable=self.rec_date_var, bg=BG_MAIN, fg=TEXT_MAIN,
                 insertbackground=TEXT_MAIN, highlightbackground=BORDER,
                 highlightcolor=ACCENT_BLUE, highlightthickness=1, bd=0,
                 font=FONT_BODY, relief=tk.FLAT, width=14).grid(
                     row=0, column=3, padx=PAD_S, pady=PAD_S)

        tk.Label(row, text="Actual Closing (L)", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=4, sticky="w", padx=PAD_S, pady=PAD_S)
        tk.Entry(row, textvariable=self.rec_actual_var, bg=BG_MAIN, fg=TEXT_MAIN,
                 insertbackground=TEXT_MAIN, highlightbackground=BORDER,
                 highlightcolor=ACCENT_BLUE, highlightthickness=1, bd=0,
                 font=FONT_BODY, relief=tk.FLAT, width=16).grid(
                     row=0, column=5, padx=PAD_S, pady=PAD_S)

        btn_row = tk.Frame(form.body, bg=BG_PANEL)
        btn_row.pack(fill=tk.X, pady=(PAD_S, 0))
        PrimaryButton(btn_row, "Reconcile", command=self._do_reconcile,
                      icon="\u2705").pack(side=tk.LEFT)
        self.rec_result_var = tk.StringVar(value="")
        self.rec_result_lbl = tk.Label(btn_row, textvariable=self.rec_result_var,
                                       bg=BG_PANEL, fg=TEXT_MAIN,
                                       font=FONT_LABEL_BOLD)
        self.rec_result_lbl.pack(side=tk.LEFT, padx=(PAD_M, 0))

        # Reconciliation records
        list_sec = Section(self.container, "Reconciliation Records",
                           "Variance history per fuel and date")
        list_sec.pack(fill=tk.BOTH, expand=True)

        toolbar = tk.Frame(list_sec.body, bg=BG_PANEL)
        toolbar.pack(fill=tk.X, pady=(0, PAD_S))
        GhostButton(toolbar, "Refresh", command=self._load_rec_tree,
                    icon="\u21BB").pack(side=tk.LEFT)

        cols = ("Fuel Type", "Date", "Opening", "Received", "Sold",
                "Expected", "Actual", "Difference", "Status")
        self.rec_tree = ModernTreeview(list_sec.body, columns=cols,
                                       show="headings", height=8)
        for c in cols:
            self.rec_tree.heading(c, text=c)
            self.rec_tree.column(c, width=100, anchor=tk.W)
        self.rec_tree.pack(fill=tk.BOTH, expand=True)

        self._load_rec_tree()

    def _do_reconcile(self):
        try:
            result = self.manager.reconcile(
                self.rec_fuel_var.get(),
                self.rec_date_var.get(),
                float(self.rec_actual_var.get() or 0),
            )
            diff = result["difference"]
            status = result["status"]
            color = ACCENT_GREEN if status == "Balanced" else (
                ACCENT_AMBER if status == "Excess" else ACCENT_RED)
            self.rec_result_var.set(
                "Expected: %.2f L \u2022 Actual: %.2f L \u2022 Diff: %.2f L \u2022 %s" % (
                    result["expected_closing_stock"],
                    result["actual_closing_stock"], diff, status))
            self.rec_result_lbl.config(fg=color)
            self._notify("Reconciliation: %s." % status,
                         kind="success" if status == "Balanced" else "warning")
            self.rec_actual_var.set("")
            self._load_tank_tree()
            self._load_rec_tree()
            self._refresh_current()
        except (FuelManagerError, ValueError) as e:
            self._error(str(e))

    def _load_rec_tree(self):
        for i in self.rec_tree.get_children():
            self.rec_tree.delete(i)
        for t in self.manager.get_all_tanks():
            actual = t["actual_closing_stock"]
            if actual is None:
                continue
            diff = round(actual - t["expected_closing_stock"], 2)
            if diff == 0:
                status = "Balanced"
            elif diff > 0:
                status = "Excess"
            else:
                status = "Shortage"
            tag = status.lower()
            self.rec_tree.insert("", tk.END, values=(
                t["fuel_type"], t["date"],
                "%.2f" % t["opening_stock"], "%.2f" % t["fuel_received"],
                "%.2f" % t["fuel_sold"], "%.2f" % t["expected_closing_stock"],
                "%.2f" % actual, "%.2f" % diff, status), tags=(tag,))
        self.rec_tree.tag_configure("balanced", foreground=ACCENT_GREEN)
        self.rec_tree.tag_configure("excess", foreground=ACCENT_AMBER)
        self.rec_tree.tag_configure("shortage", foreground=ACCENT_RED)

    # ------------------------------------------------------------------ #
    # Reports
    # ------------------------------------------------------------------ #
    def show_reports(self):
        self._clear_container()
        self._highlight_nav("Reports")

        self._build_page_header("Reports",
                                "Export shift, sales and tank summaries")

        btn_row = tk.Frame(self.container, bg=BG_MAIN)
        btn_row.pack(fill=tk.X, pady=(0, PAD_M))
        PrimaryButton(btn_row, "Export Sales CSV", command=self._export_sales_csv,
                      icon="\u2197").pack(side=tk.LEFT, padx=(0, PAD_S))
        PrimaryButton(btn_row, "Export Tanks CSV", command=self._export_tanks_csv,
                      icon="\u2197").pack(side=tk.LEFT, padx=(0, PAD_S))
        PrimaryButton(btn_row, "Export Shift Summary CSV",
                      command=self._export_shift_csv, icon="\u2197").pack(side=tk.LEFT)

        list_sec = Section(self.container, "Daily Summaries",
                           "Sales aggregated per day")
        list_sec.pack(fill=tk.BOTH, expand=True)

        toolbar = tk.Frame(list_sec.body, bg=BG_PANEL)
        toolbar.pack(fill=tk.X, pady=(0, PAD_S))
        GhostButton(toolbar, "Refresh", command=self._load_report_tree,
                    icon="\u21BB").pack(side=tk.LEFT)

        cols = ("Date", "Total Sales", "Total Liters", "Petrol L",
                "Diesel L", "Petrol Sales", "Diesel Sales", "Transactions")
        self.report_tree = ModernTreeview(list_sec.body, columns=cols,
                                          show="headings", height=12)
        for c in cols:
            self.report_tree.heading(c, text=c)
            self.report_tree.column(c, width=130, anchor=tk.W)
        self.report_tree.pack(fill=tk.BOTH, expand=True)

        self._load_report_tree()

    def _export_sales_csv(self):
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="sales_report.csv")
        if path:
            try:
                self.manager.export_sales_csv(path)
                self._notify("Sales report exported.")
            except Exception as e:
                self._error(str(e))

    def _export_tanks_csv(self):
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="tanks_report.csv")
        if path:
            try:
                self.manager.export_tanks_csv(path)
                self._notify("Tank report exported.")
            except Exception as e:
                self._error(str(e))

    def _export_shift_csv(self):
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="shift_summary.csv")
        if path:
            try:
                self.manager.export_shift_summary_csv(path)
                self._notify("Shift summary exported.")
            except Exception as e:
                self._error(str(e))

    def _load_report_tree(self):
        for i in self.report_tree.get_children():
            self.report_tree.delete(i)
        for d in self.manager.all_daily_summaries():
            self.report_tree.insert("", tk.END, values=(
                d["date"], self._money(d["total_sales"]),
                "%.2f" % d["total_liters"], "%.2f" % d["petrol_liters"],
                "%.2f" % d["diesel_liters"], self._money(d["petrol_sales"]),
                self._money(d["diesel_sales"]), d["transaction_count"]))

    # ------------------------------------------------------------------ #
    # Settings
    # ------------------------------------------------------------------ #
    def show_settings(self):
        self._clear_container()
        self._highlight_nav("Settings")

        self._build_page_header("Settings",
                                "Configure station, prices and alert thresholds")

        settings = self.manager.get_settings()

        form = Section(self.container, "Station & Display",
                       "Station identity, currency and manager name")
        form.pack(fill=tk.X, pady=(0, PAD_M))

        row = tk.Frame(form.body, bg=BG_PANEL)
        row.pack(fill=tk.X, pady=PAD_S)

        self.set_station_name = tk.StringVar(value=settings.get("station_name", ""))
        self.set_station_id = tk.StringVar(value=settings.get("station_id", ""))
        self.set_currency = tk.StringVar(value=settings.get("currency", "PKR"))
        self.set_manager = tk.StringVar(value=settings.get("manager_name", ""))

        for label, var, width in [
            ("Station Name", self.set_station_name, 26),
            ("Station ID", self.set_station_id, 16),
            ("Currency", self.set_currency, 10),
            ("Manager", self.set_manager, 20),
        ]:
            tk.Label(row, text=label, bg=BG_PANEL, fg=TEXT_MUTED,
                     font=FONT_LABEL).pack(anchor="w", pady=(0, PAD_XS))
            tk.Entry(row, textvariable=var, bg=BG_MAIN, fg=TEXT_MAIN,
                     insertbackground=TEXT_MAIN, highlightbackground=BORDER,
                     highlightcolor=ACCENT_BLUE, highlightthickness=1, bd=0,
                     font=FONT_BODY, relief=tk.FLAT, width=width).pack(
                         anchor="w", pady=(0, PAD_M), fill=tk.X)

        # Fuel prices
        price_sec = Section(self.container, "Fuel Prices (per Liter)",
                            "Default prices used as sale references")
        price_sec.pack(fill=tk.X, pady=(0, PAD_M))
        price_row = tk.Frame(price_sec.body, bg=BG_PANEL)
        price_row.pack(fill=tk.X, pady=PAD_S)
        self.set_price_petrol = tk.StringVar(
            value=str(settings.get("fuel_prices", {}).get("Petrol", 265.0)))
        self.set_price_diesel = tk.StringVar(
            value=str(settings.get("fuel_prices", {}).get("Diesel", 220.0)))
        tk.Label(price_row, text="Petrol", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).pack(side=tk.LEFT, padx=PAD_S)
        tk.Entry(price_row, textvariable=self.set_price_petrol, bg=BG_MAIN,
                 fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                 highlightbackground=BORDER, highlightcolor=ACCENT_BLUE,
                 highlightthickness=1, bd=0, font=FONT_BODY, relief=tk.FLAT,
                 width=12).pack(side=tk.LEFT, padx=PAD_S)
        tk.Label(price_row, text="Diesel", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).pack(side=tk.LEFT, padx=(PAD_M, PAD_S))
        tk.Entry(price_row, textvariable=self.set_price_diesel, bg=BG_MAIN,
                 fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                 highlightbackground=BORDER, highlightcolor=ACCENT_BLUE,
                 highlightthickness=1, bd=0, font=FONT_BODY, relief=tk.FLAT,
                 width=12).pack(side=tk.LEFT, padx=PAD_S)

        # Tank capacities & threshold
        cap_sec = Section(self.container, "Tank Capacities & Alerts",
                          "Maximum tank volume and low-stock warning threshold")
        cap_sec.pack(fill=tk.X, pady=(0, PAD_M))
        cap_row = tk.Frame(cap_sec.body, bg=BG_PANEL)
        cap_row.pack(fill=tk.X, pady=PAD_S)
        self.set_cap_petrol = tk.StringVar(
            value=str(settings.get("tank_capacities", {}).get("Petrol", 8000.0)))
        self.set_cap_diesel = tk.StringVar(
            value=str(settings.get("tank_capacities", {}).get("Diesel", 8000.0)))
        self.set_threshold = tk.StringVar(
            value=str(settings.get("low_stock_threshold", 1000.0)))
        tk.Label(cap_row, text="Petrol Cap (L)", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).pack(side=tk.LEFT, padx=PAD_S)
        tk.Entry(cap_row, textvariable=self.set_cap_petrol, bg=BG_MAIN,
                 fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                 highlightbackground=BORDER, highlightcolor=ACCENT_BLUE,
                 highlightthickness=1, bd=0, font=FONT_BODY, relief=tk.FLAT,
                 width=12).pack(side=tk.LEFT, padx=PAD_S)
        tk.Label(cap_row, text="Diesel Cap (L)", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).pack(side=tk.LEFT, padx=(PAD_M, PAD_S))
        tk.Entry(cap_row, textvariable=self.set_cap_diesel, bg=BG_MAIN,
                 fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                 highlightbackground=BORDER, highlightcolor=ACCENT_BLUE,
                 highlightthickness=1, bd=0, font=FONT_BODY, relief=tk.FLAT,
                 width=12).pack(side=tk.LEFT, padx=PAD_S)
        tk.Label(cap_row, text="Low Stock (L)", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).pack(side=tk.LEFT, padx=(PAD_M, PAD_S))
        tk.Entry(cap_row, textvariable=self.set_threshold, bg=BG_MAIN,
                 fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                 highlightbackground=BORDER, highlightcolor=ACCENT_BLUE,
                 highlightthickness=1, bd=0, font=FONT_BODY, relief=tk.FLAT,
                 width=12).pack(side=tk.LEFT, padx=PAD_S)

        btn_row = tk.Frame(self.container, bg=BG_MAIN)
        btn_row.pack(fill=tk.X, pady=(PAD_M, 0))
        PrimaryButton(btn_row, "Save Settings", command=self._do_save_settings,
                      icon="\u2705").pack(side=tk.LEFT)

    def _do_save_settings(self):
        try:
            prices = {
                "Petrol": float(self.set_price_petrol.get() or 0),
                "Diesel": float(self.set_price_diesel.get() or 0),
            }
            caps = {
                "Petrol": float(self.set_cap_petrol.get() or 0),
                "Diesel": float(self.set_cap_diesel.get() or 0),
            }
            self.manager.update_settings(
                station_name=self.set_station_name.get(),
                station_id=self.set_station_id.get(),
                currency=self.set_currency.get(),
                manager_name=self.set_manager.get(),
                fuel_prices=prices,
                tank_capacities=caps,
                low_stock_threshold=float(self.set_threshold.get() or 0),
            )
            self._notify("Settings saved.")
        except ValueError as e:
            self._error("Invalid number in settings: %s" % e)
        except FuelManagerError as e:
            self._error(str(e))

    # ------------------------------------------------------------------ #
    # User Management
    # ------------------------------------------------------------------ #
    def show_user_management(self):
        """User management page: add, edit, delete users."""
        self._clear_container()
        self._highlight_nav("User Management")

        self._build_page_header("User Management",
                                "Manage station operators and their roles")

        settings = self.manager.get_settings()
        users = settings.get("users", {})

        # Add user form
        form = Section(self.container, "Add New User",
                       "Create a new operator account")
        form.pack(fill=tk.X, pady=(0, PAD_M))

        row = tk.Frame(form.body, bg=BG_PANEL)
        row.pack(fill=tk.X, pady=PAD_S)

        self.new_user_var = tk.StringVar()
        self.new_pass_var = tk.StringVar()
        self.new_role_var = tk.StringVar(value="operator")

        tk.Label(row, text="Username", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=0, sticky="w", padx=PAD_S, pady=PAD_S)
        tk.Entry(row, textvariable=self.new_user_var, bg=BG_MAIN, fg=TEXT_MAIN,
                 insertbackground=TEXT_MAIN, highlightbackground=BORDER,
                 highlightcolor=ACCENT_BLUE, highlightthickness=1, bd=0,
                 font=FONT_BODY, relief=tk.FLAT, width=16).grid(
                     row=0, column=1, padx=PAD_S, pady=PAD_S)

        tk.Label(row, text="Password", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=2, sticky="w", padx=PAD_S, pady=PAD_S)
        tk.Entry(row, textvariable=self.new_pass_var, bg=BG_MAIN, fg=TEXT_MAIN,
                 insertbackground=TEXT_MAIN, highlightbackground=BORDER,
                 highlightcolor=ACCENT_BLUE, highlightthickness=1, bd=0,
                 font=FONT_BODY, relief=tk.FLAT, width=16, show="\u2022").grid(
                     row=0, column=3, padx=PAD_S, pady=PAD_S)

        tk.Label(row, text="Role", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).grid(row=0, column=4, sticky="w", padx=PAD_S, pady=PAD_S)
        role_menu = ttk.Combobox(row, textvariable=self.new_role_var,
                                 values=["admin", "operator"], state="readonly", width=14)
        role_menu.grid(row=0, column=5, padx=PAD_S, pady=PAD_S)

        btn_row = tk.Frame(form.body, bg=BG_PANEL)
        btn_row.pack(fill=tk.X, pady=(PAD_S, 0))
        PrimaryButton(btn_row, "Add User", command=self._do_add_user,
                      icon="\u2795").pack(side=tk.LEFT)

        # User list
        list_sec = Section(self.container, "Existing Users",
                           "Current operator accounts")
        list_sec.pack(fill=tk.BOTH, expand=True)

        cols = ("Username", "Role", "Password Set")
        self.user_tree = ModernTreeview(list_sec.body, columns=cols,
                                        show="headings", height=10)
        for c in cols:
            self.user_tree.heading(c, text=c)
            self.user_tree.column(c, width=200, anchor=tk.W)
        self.user_tree.pack(fill=tk.BOTH, expand=True, pady=(0, PAD_S))

        btn_row2 = tk.Frame(list_sec.body, bg=BG_PANEL)
        btn_row2.pack(fill=tk.X)
        GhostButton(btn_row2, "Refresh", command=self._load_user_tree,
                    icon="\u21BB").pack(side=tk.LEFT, padx=(0, PAD_S))
        DangerButton(btn_row2, "Delete Selected User",
                     command=self._do_delete_user,
                     icon="\u274C").pack(side=tk.LEFT)

        self._load_user_tree()

    def _load_user_tree(self):
        for i in self.user_tree.get_children():
            self.user_tree.delete(i)
        users = self.manager.get_users()
        for username, info in users.items():
            pw_set = "Yes" if info.get("password") else "No"
            self.user_tree.insert("", tk.END, values=(
                username, info.get("role", "operator"), pw_set))

    def _do_add_user(self):
        try:
            self.manager.add_user(
                self.new_user_var.get(),
                self.new_pass_var.get(),
                self.new_role_var.get(),
            )
            self._notify("User %s added." % self.new_user_var.get())
            self.new_user_var.set("")
            self.new_pass_var.set("")
            self._load_user_tree()
            self._refresh_current()
        except FuelManagerError as e:
            self._error(str(e))

    def _do_delete_user(self):
        sel = self.user_tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select a user.", parent=self)
            return
        item = self.user_tree.item(sel[0])
        username = item["values"][0]
        if username == self.current_user.get("username"):
            messagebox.showwarning("Cannot Delete", "You cannot delete your own account.",
                                   parent=self)
            return
        if messagebox.askyesno("Confirm", "Delete user %s?" % username,
                               parent=self):
            try:
                self.manager.delete_user(username)
                self._notify("User %s deleted." % username)
                self._load_user_tree()
            except FuelManagerError as e:
                self._error(str(e))

    # ------------------------------------------------------------------ #
    # Logout / Exit
    # ------------------------------------------------------------------ #
    def _logout(self):
        """Log out: close dashboard and return to login screen."""
        if messagebox.askyesno("Logout", "Log out and return to the login screen?",
                               parent=self):
            self.destroy()
            if self.on_logout:
                self.on_logout()

    def _exit_confirm(self):
        if messagebox.askyesno("Exit System", "Shut down the application?",
                               parent=self):
            self.parent.destroy()
