"""Splash screen for the Fuel Station desktop app.

Shows a centered window with the app name and version for a few seconds,
then closes automatically so the login screen can appear.
"""

import tkinter as tk

from theme import (  # noqa: E402
    BG_MAIN, BG_PANEL, ACCENT_BLUE, TEXT_MAIN, TEXT_MUTED,
    FONT_BRAND, FONT_TITLE, FONT_SUBTITLE, PAD_XS, PAD_M, PAD_L,
    ICON_SALES,
)


class SplashScreen(tk.Toplevel):
    """Splash screen shown briefly before the login dialog.

    Timing is controlled by the caller via root.after(); this widget
    only draws the UI and centers itself.
    """

    def __init__(self, parent):
        super().__init__(parent)

        self.title("Fuel Station - Splash")
        self.geometry("500x350")
        self.resizable(False, False)
        self.configure(bg=BG_MAIN)

        # Remove window decorations for a clean splash look
        self.overrideredirect(True)

        # Make it stay on top
        self.attributes("-topmost", True)

        # Center the window
        self._center()

        # Build UI
        self._build_ui()

    def _center(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry("%dx%d+%d+%d" % (w, h, x, y))

    def _build_ui(self):
        # Main container
        container = tk.Frame(self, bg=BG_MAIN)
        container.pack(fill=tk.BOTH, expand=True)

        # Top accent bar
        accent_bar = tk.Frame(container, bg=ACCENT_BLUE, height=6)
        accent_bar.pack(side=tk.TOP, fill=tk.X)

        # Content area
        content = tk.Frame(container, bg=BG_MAIN)
        content.pack(expand=True)

        # Fuel pump icon
        icon_lbl = tk.Label(content, text=ICON_SALES, bg=BG_MAIN,
                            fg=ACCENT_BLUE, font=("Segoe UI", 48))
        icon_lbl.pack(pady=(PAD_L, PAD_M))

        # App name
        tk.Label(content, text="FUEL STATION", bg=BG_MAIN, fg=TEXT_MAIN,
                 font=FONT_BRAND).pack(pady=(0, PAD_XS))

        # Subtitle
        tk.Label(content, text="Shift Sales & Tank Reconciliation",
                 bg=BG_MAIN, fg=TEXT_MUTED, font=FONT_SUBTITLE).pack(pady=(0, PAD_L))

        # Version
        tk.Label(content, text="Version 5.2", bg=BG_MAIN, fg=TEXT_MUTED,
                 font=("Segoe UI", 9)).pack(pady=(0, PAD_M))

        # Loading message
        self.status_lbl = tk.Label(content, text="Loading...", bg=BG_MAIN,
                                   fg=TEXT_MUTED, font=("Segoe UI", 9, "italic"))
        self.status_lbl.pack(pady=(0, PAD_M))
