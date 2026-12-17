"""Reusable dark-themed UI widgets for the Fuel Station desktop app.

Components:
- KpiCard        : metric card with value, subtitle and trend chip
- TankGauge      : canvas-based circular fill gauge with status tag
- Toast          : temporary non-blocking notification
- ModernTreeview : dark-styled ttk.Treeview wrapper
- PrimaryButton  : electric-blue accent action button
- GhostButton    : subtle secondary button
- DangerButton   : red destructive button
- InputRow       : label + entry field pair
- Section        : titled card panel wrapper
"""

import tkinter as tk
from tkinter import ttk

from theme import (  # noqa: E402
    BG_MAIN, BG_PANEL, BG_PANEL_LIGHT, BORDER, BORDER_FOCUS,
    ACCENT_BLUE, ACCENT_BLUE_HOVER, ACCENT_GREEN, ACCENT_GREEN_HOVER,
    ACCENT_AMBER, ACCENT_RED, TEXT_MAIN, TEXT_MUTED, TEXT_DIM,
    FONT_LABEL, FONT_LABEL_BOLD, FONT_BODY, FONT_BODY_BOLD,
    FONT_KPI_VALUE, FONT_KPI_LABEL, FONT_KPI_TREND, FONT_NAV,
    FONT_TABLE_HEADER, FONT_TABLE_ROW, FONT_GAUGE, FONT_STATUS,
    PAD_XS, PAD_S, PAD_M, PAD_L,
    ICON_MAP,
)


class KpiCard(tk.Frame):
    """A single KPI metric card."""

    def __init__(self, parent, title, value, subtitle="", trend=None,
                 trend_color=ACCENT_GREEN, accent=ACCENT_BLUE, **kwargs):
        super().__init__(parent, bg=BG_PANEL, highlightbackground=BORDER,
                         highlightthickness=1, **kwargs)
        self.configure(width=230, height=116)
        self.pack_propagate(False)
        self.grid_propagate(False)

        # Left accent strip
        strip = tk.Frame(self, bg=accent, width=3)
        strip.pack(side=tk.LEFT, fill=tk.Y)

        body = tk.Frame(self, bg=BG_PANEL)
        body.pack(side=tk.LEFT, fill=tk.BOTH, expand=True,
                  padx=PAD_S, pady=PAD_S)

        tk.Label(body, text=title, bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).pack(anchor="w")
        tk.Label(body, text=value, bg=BG_PANEL, fg=TEXT_MAIN,
                 font=FONT_KPI_VALUE).pack(anchor="w", pady=(1, 1))
        if subtitle:
            tk.Label(body, text=subtitle, bg=BG_PANEL, fg=TEXT_DIM,
                     font=FONT_LABEL).pack(anchor="w")
        if trend:
            chip = tk.Frame(body, bg=trend_color)
            chip.pack(anchor="w", pady=(4, 0))
            tk.Label(chip, text=trend, bg=trend_color, fg="#FFFFFF",
                     font=FONT_KPI_TREND, padx=5, pady=0).pack()


class TankGauge(tk.Frame):
    """Circular tank fill gauge with status tag and diagnostics."""

    def __init__(self, parent, fuel_type, current, capacity, status="Safe",
                 label_sub="Tank Level", **kwargs):
        super().__init__(parent, bg=BG_PANEL, highlightbackground=BORDER,
                         highlightthickness=1, **kwargs)
        self.fuel_type = fuel_type
        self.current = float(current or 0)
        self.capacity = float(capacity or 8000)
        self.status = status

        self.configure(width=250, height=250)
        self.pack_propagate(False)
        self.grid_propagate(False)

        # Header
        hdr = tk.Frame(self, bg=BG_PANEL)
        hdr.pack(fill=tk.X, padx=PAD_S, pady=(PAD_S, PAD_XS))
        tk.Label(hdr, text=fuel_type.upper(), bg=BG_PANEL, fg=TEXT_MAIN,
                 font=FONT_LABEL_BOLD).pack(side=tk.LEFT)
        self.status_lbl = tk.Label(hdr, text=status, bg=self._status_color(status),
                                   fg="#FFFFFF", font=FONT_STATUS, padx=4, pady=0)
        self.status_lbl.pack(side=tk.RIGHT)

        # Gauge canvas
        self.canvas = tk.Canvas(self, bg=BG_PANEL, highlightthickness=0,
                                width=140, height=140)
        self.canvas.pack(pady=(0, PAD_XS))

        # Volume text
        vol_frame = tk.Frame(self, bg=BG_PANEL)
        vol_frame.pack()
        self.vol_lbl = tk.Label(vol_frame, text="", bg=BG_PANEL, fg=TEXT_MAIN,
                                font=FONT_GAUGE)
        self.vol_lbl.pack()
        self.pct_lbl = tk.Label(vol_frame, text="", bg=BG_PANEL, fg=TEXT_MUTED,
                                font=FONT_LABEL)
        self.pct_lbl.pack()

        # Progress bar
        bar_frame = tk.Frame(self, bg=BG_PANEL)
        bar_frame.pack(fill=tk.X, padx=PAD_S, pady=(PAD_XS, PAD_S))
        tk.Label(bar_frame, text="Capacity", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_LABEL).pack(side=tk.LEFT)
        self.cap_lbl = tk.Label(bar_frame, text="", bg=BG_PANEL, fg=TEXT_MUTED,
                                font=FONT_LABEL)
        self.cap_lbl.pack(side=tk.RIGHT)
        self.bar_canvas = tk.Canvas(self, bg=BG_PANEL, highlightthickness=0,
                                    height=8)
        self.bar_canvas.pack(fill=tk.X, padx=PAD_S, pady=(0, PAD_S))

        self._draw()

    @staticmethod
    def _status_color(status):
        s = (status or "Safe").lower()
        if "shortage" in s or "critical" in s or "low" in s:
            return ACCENT_RED
        if "warning" in s or "pending" in s:
            return ACCENT_AMBER
        return ACCENT_GREEN

    def _level_color(self):
        pct = self._percent()
        if pct < 20:
            return ACCENT_RED
        if pct < 50:
            return ACCENT_AMBER
        return ACCENT_GREEN

    def _percent(self):
        if self.capacity <= 0:
            return 0.0
        return min(100.0, (self.current / self.capacity) * 100.0)

    def _draw(self):
        self.canvas.delete("all")
        cx, cy, r = 70, 70, 52
        pct = self._percent()
        level_color = self._level_color()
        # Background arc (track)
        self.canvas.create_arc(cx - r, cy - r, cx + r, cy + r,
                               start=135, extent=270,
                               outline=BORDER, width=10, style=tk.ARC)
        # Fill arc
        if pct > 0:
            extent = int(270 * pct / 100)
            self.canvas.create_arc(cx - r, cy - r, cx + r, cy + r,
                                   start=135, extent=extent,
                                   outline=level_color, width=10,
                                   style=tk.ARC)
        # Center percentage text inside the gauge
        self.canvas.create_text(cx, cy - 6, text="%.0f%%" % pct,
                                fill=TEXT_MAIN, font=FONT_GAUGE)
        self.canvas.create_text(cx, cy + 18, text="of cap", fill=TEXT_MUTED,
                                font=FONT_STATUS)
        # Outer ring accent
        self.canvas.create_oval(cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2,
                                outline=BORDER, width=1)

        self.vol_lbl.config(text="%.2f L" % self.current)
        self.pct_lbl.config(text="of %.0f L cap" % self.capacity)
        self.status_lbl.config(text=self.status, bg=self._status_color(self.status))

        # Progress bar (redraw with measured width)
        self.bar_canvas.delete("all")
        self.bar_canvas.update_idletasks()
        bw = int(self.bar_canvas.winfo_width() or 200)
        if bw < 10:
            bw = 200
        fill_w = int(bw * pct / 100)
        self.bar_canvas.create_rectangle(0, 0, bw, 8, fill=BORDER, outline="")
        self.bar_canvas.create_rectangle(0, 0, fill_w, 8, fill=level_color,
                                         outline="")
        self.cap_lbl.config(text="/ %.0f L" % self.capacity)


class Toast:
    """Temporary non-blocking notification bubble."""

    def __init__(self, parent, message, kind="success", duration=3000):
        colors = {
            "success": ACCENT_GREEN,
            "warning": ACCENT_AMBER,
            "error": ACCENT_RED,
            "info": ACCENT_BLUE,
        }
        bg = colors.get(kind, ACCENT_BLUE)
        self.win = tk.Toplevel(parent)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=bg)

        lbl = tk.Label(self.win, text=message, bg=bg, fg="#FFFFFF",
                       font=FONT_BODY_BOLD, padx=PAD_M, pady=PAD_S)
        lbl.pack()

        # Position bottom-right of parent
        self.win.update_idletasks()
        px = parent.winfo_rootx() + parent.winfo_width() - self.win.winfo_width() - 24
        py = parent.winfo_rooty() + parent.winfo_height() - self.win.winfo_height() - 24
        self.win.geometry("+%d+%d" % (px, py))

        self.win.after(duration, self.destroy)

    def destroy(self):
        try:
            self.win.destroy()
        except tk.TclError:
            pass


class ModernTreeview(ttk.Treeview):
    """Dark-styled Treeview wrapper."""

    def __init__(self, parent, columns, show="headings", height=10, **kwargs):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.Treeview",
                        background=BG_PANEL,
                        fieldbackground=BG_PANEL,
                        foreground=TEXT_MAIN,
                        bordercolor=BORDER,
                        borderwidth=0,
                        rowheight=30,
                        font=FONT_TABLE_ROW)
        style.configure("Dark.Treeview.Heading",
                        background=BG_PANEL_LIGHT,
                        foreground=TEXT_MAIN,
                        font=FONT_TABLE_HEADER,
                        bordercolor=BORDER,
                        borderwidth=1)
        style.map("Dark.Treeview.Heading",
                  background=[("active", BORDER_FOCUS)])

        super().__init__(parent, columns=columns, show=show, height=height,
                         style="Dark.Treeview", **kwargs)


class PrimaryButton(tk.Button):
    """Electric-blue accent action button."""

    def __init__(self, parent, text, command=None, icon="", **kwargs):
        super().__init__(parent, text=("%s %s" % (icon, text)).strip(),
                         command=command, bg=ACCENT_BLUE, fg="#FFFFFF",
                         activebackground=ACCENT_BLUE_HOVER,
                         activeforeground="#FFFFFF", font=FONT_BODY_BOLD,
                         bd=0, padx=PAD_M, pady=PAD_S, cursor="hand2",
                         relief=tk.FLAT, **kwargs)
        self.bind("<Enter>", lambda e: self.config(bg=ACCENT_BLUE_HOVER))
        self.bind("<Leave>", lambda e: self.config(bg=ACCENT_BLUE))


class GhostButton(tk.Button):
    """Subtle secondary button on dark surface."""

    def __init__(self, parent, text, command=None, icon="", **kwargs):
        super().__init__(parent, text=("%s %s" % (icon, text)).strip(),
                         command=command, bg=BG_PANEL_LIGHT, fg=TEXT_MAIN,
                         activebackground=BORDER_FOCUS,
                         activeforeground="#FFFFFF", font=FONT_BODY,
                         bd=0, padx=PAD_M, pady=PAD_S, cursor="hand2",
                         relief=tk.FLAT, **kwargs)
        self.bind("<Enter>", lambda e: self.config(bg=BORDER_FOCUS))
        self.bind("<Leave>", lambda e: self.config(bg=BG_PANEL_LIGHT))


class DangerButton(tk.Button):
    """Red destructive button."""

    def __init__(self, parent, text, command=None, icon="", **kwargs):
        super().__init__(parent, text=("%s %s" % (icon, text)).strip(),
                         command=command, bg=ACCENT_RED, fg="#FFFFFF",
                         activebackground="#DC2626",
                         activeforeground="#FFFFFF", font=FONT_BODY_BOLD,
                         bd=0, padx=PAD_M, pady=PAD_S, cursor="hand2",
                         relief=tk.FLAT, **kwargs)
        self.bind("<Enter>", lambda e: self.config(bg="#DC2626"))
        self.bind("<Leave>", lambda e: self.config(bg=ACCENT_RED))


class InputRow(tk.Frame):
    """Label + entry field pair with dark styling."""

    def __init__(self, parent, label, placeholder="", width=20,
                 show=None, variable=None, **kwargs):
        super().__init__(parent, bg=BG_PANEL, **kwargs)
        tk.Label(self, text=label, bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).pack(anchor="w")
        if variable is None:
            variable = tk.StringVar()
        ent = tk.Entry(self, textvariable=variable, width=width, show=show,
                       bg=BG_MAIN, fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                       highlightbackground=BORDER, highlightcolor=ACCENT_BLUE,
                       highlightthickness=1, bd=0, font=FONT_BODY,
                       relief=tk.FLAT)
        ent.pack(fill=tk.X, pady=(PAD_XS, 0))
        if placeholder:
            ent.insert(0, placeholder)
            ent.config(fg=TEXT_DIM)
            ent.bind("<FocusIn>", lambda e: self._clear_ph(ent, placeholder))
            ent.bind("<FocusOut>", lambda e: self._restore_ph(ent, placeholder))
        self.variable = variable
        self.entry = ent

    def _clear_ph(self, ent, ph):
        if ent.get() == ph:
            ent.delete(0, tk.END)
            ent.config(fg=TEXT_MAIN)

    def _restore_ph(self, ent, ph):
        if not ent.get():
            ent.insert(0, ph)
            ent.config(fg=TEXT_DIM)

    def get(self):
        val = self.variable.get()
        if val == self.entry.cget("placeholder") if hasattr(self.entry, "cget") else False:
            return ""
        return val

    def set(self, val):
        self.variable.set(val)

    def delete(self, first, last):
        self.entry.delete(first, last)


class Section(tk.Frame):
    """Titled card panel wrapper."""

    def __init__(self, parent, title, subtitle=None, **kwargs):
        super().__init__(parent, bg=BG_PANEL, highlightbackground=BORDER,
                         highlightthickness=1, **kwargs)
        hdr = tk.Frame(self, bg=BG_PANEL)
        hdr.pack(fill=tk.X, padx=PAD_M, pady=(PAD_M, PAD_S))
        tk.Label(hdr, text=title, bg=BG_PANEL, fg=TEXT_MAIN,
                 font=FONT_LABEL_BOLD).pack(side=tk.LEFT)
        if subtitle:
            tk.Label(hdr, text=subtitle, bg=BG_PANEL, fg=TEXT_DIM,
                     font=FONT_LABEL).pack(side=tk.LEFT, padx=(PAD_S, 0))
        self.body = tk.Frame(self, bg=BG_PANEL)
        self.body.pack(fill=tk.BOTH, expand=True, padx=PAD_M, pady=(0, PAD_M))
