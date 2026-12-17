"""Login dialog for the Fuel Station desktop app.

Pure tkinter modal dialog that authenticates an operator against the
users stored in settings.json before the main application shell is shown.
"""

import tkinter as tk
from tkinter import messagebox

from theme import (  # noqa: E402
    BG_MAIN, BG_PANEL, BG_PANEL_LIGHT, BORDER, BORDER_FOCUS,
    ACCENT_BLUE, ACCENT_BLUE_HOVER, ACCENT_RED, TEXT_MAIN, TEXT_MUTED,
    TEXT_DIM, FONT_BRAND, FONT_TITLE, FONT_SUBTITLE, FONT_LABEL,
    FONT_LABEL_BOLD, FONT_STATUS, FONT_BODY, PAD_XS, PAD_S, PAD_M, PAD_L,
    ICON_EXIT, ICON_SALES,
)
from widgets import PrimaryButton, GhostButton  # noqa: E402


class LoginDialog(tk.Toplevel):
    """Modal login window. Blocks until the user logs in or cancels."""

    def __init__(self, parent, manager):
        super().__init__(parent)
        self.manager = manager
        self.result = None

        self.title("Login - Fuel Station")
        self.geometry("420x500")
        self.minsize(380, 460)
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)

        # Modal behaviour
        # transient() is NOT used because root is withdrawn;
        # on Windows it would hide the dialog. We use grab_set() instead.
        self.grab_set()

        # Center on parent
        self._center()

        # Build UI
        self._build_ui()

        # Handle window close as cancellation
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

    def _center(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry("%dx%d+%d+%d" % (w, h, x, y))

    # ------------------------------------------------------------------ #
    # UI
    # ------------------------------------------------------------------ #
    def _build_ui(self):
        outer = tk.Frame(self, bg=BG_MAIN)
        outer.pack(fill=tk.BOTH, expand=True, padx=PAD_L, pady=PAD_L)

        # Brand header
        header = tk.Frame(outer, bg=BG_MAIN)
        header.pack(fill=tk.X, pady=(0, PAD_L))

        icon_lbl = tk.Label(header, text=ICON_SALES, bg=BG_MAIN,
                            fg=ACCENT_BLUE, font=("Segoe UI", 36))
        icon_lbl.pack(anchor="center")

        tk.Label(header, text="FUEL STATION", bg=BG_MAIN, fg=TEXT_MAIN,
                 font=FONT_BRAND).pack(anchor="center", pady=(PAD_S, 0))
        tk.Label(header, text="Operator Login", bg=BG_MAIN, fg=TEXT_MUTED,
                 font=FONT_SUBTITLE).pack(anchor="center")

        # Login card
        card = tk.Frame(outer, bg=BG_PANEL,
                        highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill=tk.BOTH, expand=True)

        body = tk.Frame(card, bg=BG_PANEL)
        body.pack(fill=tk.BOTH, expand=True, padx=PAD_M, pady=PAD_M)

        # Username
        tk.Label(body, text="Username", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).pack(anchor="w", pady=(0, PAD_XS))
        self.user_var = tk.StringVar()
        user_ent = tk.Entry(body, textvariable=self.user_var, bg=BG_MAIN,
                            fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                            highlightbackground=BORDER,
                            highlightcolor=ACCENT_BLUE, highlightthickness=1,
                            bd=0, font=FONT_BODY, relief=tk.FLAT)
        user_ent.pack(fill=tk.X, pady=(0, PAD_M))
        user_ent.focus_set()

        # Password
        tk.Label(body, text="Password", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_LABEL).pack(anchor="w", pady=(0, PAD_XS))
        self.pass_var = tk.StringVar()
        pass_ent = tk.Entry(body, textvariable=self.pass_var, show="\u2022",
                            bg=BG_MAIN, fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                            highlightbackground=BORDER,
                            highlightcolor=ACCENT_BLUE, highlightthickness=1,
                            bd=0, font=FONT_BODY, relief=tk.FLAT)
        pass_ent.pack(fill=tk.X, pady=(0, PAD_L))

        # Error label (hidden by default)
        self.error_var = tk.StringVar(value="")
        self.error_lbl = tk.Label(body, textvariable=self.error_var,
                                  bg=BG_PANEL, fg=ACCENT_RED,
                                  font=FONT_STATUS)
        self.error_lbl.pack(anchor="w", pady=(0, PAD_S))

        # Default credentials hint
        hint = tk.Label(body, text="Default: admin / admin123", bg=BG_PANEL,
                        fg=TEXT_DIM, font=("Segoe UI", 8))
        hint.pack(anchor="w", pady=(0, PAD_M))

        # Buttons
        btn_row = tk.Frame(body, bg=BG_PANEL)
        btn_row.pack(fill=tk.X, pady=(PAD_S, 0))

        PrimaryButton(btn_row, "Login", command=self._do_login,
                      icon="\u2713").pack(side=tk.LEFT, padx=(0, PAD_S))
        GhostButton(btn_row, "Cancel", command=self._on_cancel,
                    icon=ICON_EXIT).pack(side=tk.LEFT)

        # Enter key triggers login
        self.bind("<Return>", lambda e: self._do_login())

    # ------------------------------------------------------------------ #
    # Actions
    # ------------------------------------------------------------------ #
    def _show_error(self, msg):
        self.error_var.set(msg)
        self.error_lbl.config(fg=ACCENT_RED)
        self.after(4000, lambda: self.error_var.set(""))

    def _do_login(self):
        username = self.user_var.get().strip()
        password = self.pass_var.get()
        if not username or not password:
            self._show_error("Please enter username and password.")
            return
        try:
            user = self.manager.authenticate(username, password)
        except Exception as e:
            self._show_error("Login error: %s" % str(e))
            return
        if user is None:
            self._show_error("Invalid username or password.")
            self.pass_var.set("")
            return
        self.result = user
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.destroy()
