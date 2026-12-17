"""Entry point for the Fuel Station Shift Sales and Tank Reconciliation app.

Startup flow:
    1. Create hidden Tk root window (root.withdraw())
    2. Show splash screen as tk.Toplevel (overrideredirect, centered)
    3. After 4500 ms, close splash and show login dialog
    4. On successful login, show main dashboard (App as Toplevel of root)
    5. root.mainloop() runs exactly once

Logout flow:
    - Logout closes the dashboard Toplevel and returns to login dialog
    - All within the same root.mainloop()

Run from the project root:
    python main.py
"""

import os
import sys
import traceback
import tkinter as tk

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")
for _d in (ROOT_DIR, FRONTEND_DIR):
    if _d not in sys.path:
        sys.path.insert(0, _d)

from frontend.splash import SplashScreen  # noqa: E402
from frontend.login import LoginDialog    # noqa: E402
from frontend.app import App              # noqa: E402
from backend.fuel_manager import FuelManager  # noqa: E402


def main():
    """Application entry point: splash -> login -> dashboard."""
    root = tk.Tk()
    root.withdraw()  # Hide the main window until login succeeds

    manager = FuelManager()
    current_user = [None]  # Mutable container so callbacks can update it

    def do_logout():
        """Called by App when user logs out: clear user and show login again."""
        current_user[0] = None
        show_login()

    def show_login():
        """Show the modal login dialog after splash closes or after logout."""
        try:
            login = LoginDialog(root, manager)
            # Make the login dialog appear on top even though root is withdrawn
            login.deiconify()
            login.lift()
            login.focus_force()
            login.grab_set()

            root.wait_window(login)  # Safe: mainloop is running

            if login.result is None:
                # User cancelled or closed the login window
                root.destroy()
                return

            # Login successful - show the main dashboard
            current_user[0] = login.result
            App(root, manager=manager, current_user=login.result, on_logout=do_logout)
        except Exception:
            traceback.print_exc()
            root.destroy()

    def close_splash():
        """Destroy splash and open login dialog."""
        try:
            splash.destroy()
            root.update_idletasks()
            show_login()
        except Exception:
            traceback.print_exc()
            root.destroy()

    # Show splash screen (tk.Toplevel, not the root window)
    splash = SplashScreen(root)
    splash.update_idletasks()

    # Schedule splash close after 4500 ms (4.5 seconds)
    root.after(4500, close_splash)

    # Start the Tkinter event loop (only once)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # Print full traceback to the terminal for debugging
        traceback.print_exc()
        print("\n" + "=" * 60)
        print("APPLICATION STARTUP ERROR")
        print("=" * 60)
        print("Error: %s" % str(e))
        print("=" * 60)
        sys.exit(1)
