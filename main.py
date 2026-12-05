"""
AeroBoost - Portable Game & System Optimizer
Entry point
"""
import ctypes
import os
import signal
import sys
import tkinter as tk

from src.ui_main import AeroBoostApp


def set_high_dpi():
    """Enable per-monitor DPI awareness for sharp fonts on Windows."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main():
    set_high_dpi()
    root = tk.Tk()
    app = AeroBoostApp(root)
    
    # Handle console signals if run via CLI
    def signal_handler(sig, frame):
        app.on_close()
        sys.exit(0)

    try:
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    except Exception:
        pass

    root.mainloop()


if __name__ == "__main__":
    main()
