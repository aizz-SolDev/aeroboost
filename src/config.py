"""
AeroBoost - Portable Game & System Optimizer
Config and Theme Constants
"""
import os
import sys

def get_version_info():
    """Read version & build timestamp from VERSION.txt (supports PyInstaller _MEIPASS)."""
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(os.path.join(os.path.dirname(sys.executable), "VERSION.txt"))
        if hasattr(sys, "_MEIPASS"):
            candidates.append(os.path.join(sys._MEIPASS, "VERSION.txt"))
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates.append(os.path.join(base_dir, "VERSION.txt"))

    for path in candidates:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    raw = f.read().strip()
                parts = raw.split("|")
                ver = parts[0].strip()
                ts = parts[1].strip() if len(parts) > 1 else ""
                return ver, ts
            except Exception:
                pass
    return "1.0.1", "25 Nov 2026"


APP_NAME = "AeroBoost"
APP_VERSION, APP_UPDATE_TIME = get_version_info()
APP_SUBTITLE = "Safe Gaming Optimizer & Ultra-Light System HUD"

# GitHub Auto-Update Config
GITHUB_REPO = "aizz-SolDev/aeroboost"
REMOTE_VERSION_URL = f"https://raw.githubusercontent.com/{GITHUB_REPO}/main/VERSION.txt"
DIRECT_UPDATE_URL = f"https://github.com/{GITHUB_REPO}/releases/latest/download/AeroBoost.exe"

# Theme Colors (Futuristic Cyber/Dark Gamer Palette)
THEME = {
    "bg_main": "#0b0e14",         # Deep midnight obsidian
    "bg_card": "#131822",         # Slate card background
    "bg_card_hover": "#1a2230",   # Slightly lighter hover
    "bg_card_active": "#1f293b",  # Active element
    "border": "#232e3d",          # Subtle border
    "border_highlight": "#00f0ff",# Neon cyan border
    
    # Accent colors
    "cyan": "#00f0ff",            # Primary accent
    "purple": "#8b5cf6",          # Secondary accent
    "green": "#10b981",           # Success / Active state
    "yellow": "#f59e0b",          # Warning / Pending state
    "red": "#f43f5e",             # Danger / High load
    
    # Text colors
    "text_primary": "#ffffff",    # Crisp white
    "text_secondary": "#94a3b8",  # Muted slate gray
    "text_muted": "#64748b",      # Subtle text
    "text_accent": "#38bdf8",     # Sky blue
}

# Fonts
FONTS = {
    "title": ("Segoe UI", 16, "bold"),
    "subtitle": ("Segoe UI", 9),
    "header": ("Segoe UI", 12, "bold"),
    "subheader": ("Segoe UI", 10, "bold"),
    "body": ("Segoe UI", 9),
    "body_bold": ("Segoe UI", 9, "bold"),
    "small": ("Segoe UI", 8),
    "mono": ("Consolas", 9),
    "mono_bold": ("Consolas", 10, "bold"),
    "metric_value": ("Segoe UI", 18, "bold"),
    "metric_unit": ("Segoe UI", 9),
}

# User Data & Backup Directory (Portable design with graceful fallback)
def get_storage_dir():
    # 1. Try local data folder in executable's directory (true portable mode)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    local_data = os.path.join(base_dir, "data")
    try:
        os.makedirs(local_data, exist_ok=True)
        return local_data
    except Exception:
        pass

    # 2. Try AppData Local
    try:
        appdata = os.path.join(os.environ.get("LOCALAPPDATA", ""), "AeroBoost")
        os.makedirs(appdata, exist_ok=True)
        return appdata
    except Exception:
        pass

    # 3. Fallback to temp or current working dir
    return base_dir

DATA_DIR = get_storage_dir()
STATE_BACKUP_FILE = os.path.join(DATA_DIR, "system_restore_vault.json")
