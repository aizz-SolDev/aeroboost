"""
AeroBoost - Floating In-Game Mini HUD (Pantang Tenggelam / Anti-Sink Always-On-Top)
Engineered for games like World War Z, Fortnite, Valorant, and Steam/Epic Games.
Uses continuous Win32 HWND_TOPMOST re-assertion so the HUD is never buried.
"""
import ctypes
from ctypes import wintypes
import tkinter as tk
from src.config import THEME, FONTS

HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040

GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000


class RECT(ctypes.Structure):
    _fields_ = [
        ('left', wintypes.LONG),
        ('top', wintypes.LONG),
        ('right', wintypes.LONG),
        ('bottom', wintypes.LONG),
    ]


MonitorEnumProc = ctypes.WINFUNCTYPE(
    wintypes.BOOL,
    wintypes.HMONITOR,
    wintypes.HDC,
    ctypes.POINTER(RECT),
    wintypes.LPARAM
)


def get_system_monitors():
    monitors = []
    def _cb(hMonitor, hdcMonitor, lprcMonitor, dwData):
        r = lprcMonitor.contents
        monitors.append({
            "x": r.left,
            "y": r.top,
            "w": r.right - r.left,
            "h": r.bottom - r.top
        })
        return True
    try:
        cb = MonitorEnumProc(_cb)
        ctypes.windll.user32.EnumDisplayMonitors(None, None, cb, 0)
    except Exception:
        pass
    if not monitors:
        monitors.append({"x": 0, "y": 0, "w": 1920, "h": 1080})
    return monitors


class MiniGameOverlay:
    """
    Compact, draggable, translucent Always-On-Top Mini HUD.
    Features Continuous Topmost Re-Assertion to stay strictly on top of games like World War Z.
    """
    def __init__(self, root, monitor):
        self.root = root
        self.monitor = monitor
        self.window = None
        self.hwnd = 0
        self.is_visible = False
        self.opacity = 0.90
        
        # Drag state
        self._drag_start_x = 0
        self._drag_start_y = 0

    def toggle(self):
        if self.is_visible:
            self.hide()
        else:
            self.show()

    def show(self):
        if self.window is not None:
            return

        self.window = tk.Toplevel(self.root)
        self.window.title("AeroBoost Mini HUD")
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.attributes("-alpha", self.opacity)
        self.window.configure(bg="#000000")
        
        # Position at top-right corner of primary monitor
        monitors = get_system_monitors()
        primary = monitors[0]
        hud_w = 520
        hud_h = 38
        pos_x = primary["x"] + primary["w"] - hud_w - 30
        pos_y = primary["y"] + 25
        self.window.geometry(f"{hud_w}x{hud_h}+{pos_x}+{pos_y}")

        # Drag handlers
        self.window.bind("<Button-1>", self._on_drag_start)
        self.window.bind("<B1-Motion>", self._on_drag_motion)
        self.window.bind("<Button-3>", self._show_context_menu)

        # Canvas with futuristic neon cyan border
        self.canvas = tk.Canvas(
            self.window,
            width=hud_w,
            height=hud_h,
            bg="#0d1117",
            highlightthickness=1,
            highlightbackground="#00f0ff"
        )
        self.canvas.pack(fill="both", expand=True)

        self.canvas.bind("<Button-1>", self._on_drag_start)
        self.canvas.bind("<B1-Motion>", self._on_drag_motion)
        self.canvas.bind("<Button-3>", self._show_context_menu)

        # Canvas labels
        self.lbl_tag = self.canvas.create_text(
            45, 19, text="⚡ AERO", fill="#00f0ff", font=("Segoe UI", 9, "bold")
        )
        self.lbl_fps = self.canvas.create_text(
            115, 19, text="FPS: 144", fill="#10b981", font=("Consolas", 10, "bold")
        )
        self.lbl_cpu = self.canvas.create_text(
            185, 19, text="CPU: 0%", fill="#38bdf8", font=("Consolas", 9, "bold")
        )
        self.lbl_gpu = self.canvas.create_text(
            275, 19, text="GPU: 0% 0°C", fill="#a855f7", font=("Consolas", 9, "bold")
        )
        self.lbl_ram = self.canvas.create_text(
            370, 19, text="RAM: 0.0G", fill="#fbbf24", font=("Consolas", 9, "bold")
        )
        self.lbl_disk = self.canvas.create_text(
            440, 19, text="DSK: 0%", fill="#38bdf8", font=("Consolas", 9, "bold")
        )
        self.lbl_ping = self.canvas.create_text(
            490, 19, text="20ms", fill="#34d399", font=("Consolas", 9, "bold")
        )

        self.window.update_idletasks()
        self.hwnd = self.window.winfo_id()
        
        # Apply Windows extended window styles (Always on top + Toolwindow)
        try:
            ex_style = ctypes.windll.user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
            ctypes.windll.user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, ex_style | WS_EX_TOPMOST | WS_EX_TOOLWINDOW)
        except Exception:
            pass

        self.is_visible = True
        self._update_loop()

    def hide(self):
        if self.window is not None:
            try:
                self.window.destroy()
            except Exception:
                pass
            self.window = None
            self.hwnd = 0
        self.is_visible = False

    def _on_drag_start(self, event):
        self._drag_start_x = event.x
        self._drag_start_y = event.y

    def _on_drag_motion(self, event):
        x = self.window.winfo_x() - self._drag_start_x + event.x
        y = self.window.winfo_y() - self._drag_start_y + event.y
        self.window.geometry(f"+{x}+{y}")

    def snap_to_monitor(self, mon_index: int):
        monitors = get_system_monitors()
        if mon_index < len(monitors) and self.window:
            m = monitors[mon_index]
            hud_w = 520
            pos_x = m["x"] + m["w"] - hud_w - 30
            pos_y = m["y"] + 25
            self.window.geometry(f"+{pos_x}+{pos_y}")

    def _show_context_menu(self, event):
        menu = tk.Menu(self.window, tearoff=0, bg="#131822", fg="#ffffff", activebackground="#00f0ff", activeforeground="#000000")
        
        monitors = get_system_monitors()
        if len(monitors) > 1:
            for idx, m in enumerate(monitors):
                menu.add_command(
                    label=f"🖥️ Snap to Monitor {idx+1} ({m['w']}x{m['h']})",
                    command=lambda i=idx: self.snap_to_monitor(i)
                )
            menu.add_separator()

        menu.add_command(label="Opacity: 100%", command=lambda: self._set_opacity(1.0))
        menu.add_command(label="Opacity: 90%", command=lambda: self._set_opacity(0.90))
        menu.add_command(label="Opacity: 70%", command=lambda: self._set_opacity(0.70))
        menu.add_separator()
        menu.add_command(label="Close HUD Overlay", command=self.hide)
        menu.tk_popup(event.x_root, event.y_root)

    def _set_opacity(self, alpha):
        self.opacity = alpha
        if self.window:
            self.window.attributes("-alpha", alpha)

    def _update_loop(self):
        if not self.is_visible or self.window is None:
            return

        # Continuous Topmost Assertion: forcefully keep on top of game windows
        try:
            if self.hwnd:
                ctypes.windll.user32.SetWindowPos(
                    self.hwnd,
                    HWND_TOPMOST,
                    0, 0, 0, 0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW
                )
            self.window.lift()
        except Exception:
            pass

        snap = self.monitor.get_snapshot()
        
        # Actual FPS (if RTSS active) or Monitor Refresh Rate Sync
        actual_fps = snap.get("actual_game_fps")
        hz = snap.get("display_hz", 60)
        if actual_fps is not None and actual_fps > 0:
            self.canvas.itemconfig(self.lbl_fps, text=f"FPS: {actual_fps}", fill="#10b981")
        else:
            self.canvas.itemconfig(self.lbl_fps, text=f"SYNC: {hz}Hz", fill="#38bdf8")
        
        # CPU
        cpu = snap.get("cpu_percent", 0.0)
        cpu_color = "#f43f5e" if cpu > 85 else ("#fbbf24" if cpu > 65 else "#38bdf8")
        self.canvas.itemconfig(self.lbl_cpu, text=f"CPU: {cpu:.0f}%", fill=cpu_color)
        
        # GPU (Active Selected GPU)
        gpu = snap.get("active_gpu", {})
        gpu_pct = gpu.get("utilization", 0)
        gpu_temp = gpu.get("temp_c", 0)
        if gpu.get("is_nvidia"):
            temp_str = f" {gpu_temp}°C" if gpu_temp > 0 else ""
            self.canvas.itemconfig(self.lbl_gpu, text=f"RTX: {gpu_pct}%{temp_str}")
        else:
            self.canvas.itemconfig(self.lbl_gpu, text=f"AMD: {gpu_pct}%")
            
        # RAM
        ram = snap.get("ram", {})
        used = ram.get("used_gb", 0.0)
        ram_pct = ram.get("load_percent", 0)
        ram_color = "#f43f5e" if ram_pct > 88 else ("#fbbf24" if ram_pct > 75 else "#fbbf24")
        self.canvas.itemconfig(self.lbl_ram, text=f"RAM: {used:.1f}G", fill=ram_color)
        
        # Disk Usage % (Active Time %)
        disk = snap.get("active_disk", {})
        disk_pct = disk.get("active_time_pct", 0.0)
        disk_letter = disk.get("letter", "C")
        disk_color = "#f43f5e" if disk_pct > 80 else ("#fbbf24" if disk_pct > 40 else "#38bdf8")
        self.canvas.itemconfig(self.lbl_disk, text=f"{disk_letter}: {disk_pct:.0f}%", fill=disk_color)

        # Ping
        ping = snap.get("ping_ms", -1)
        if ping > 0:
            ping_color = "#10b981" if ping < 50 else ("#fbbf24" if ping < 90 else "#f43f5e")
            self.canvas.itemconfig(self.lbl_ping, text=f"{ping}ms", fill=ping_color)
        else:
            self.canvas.itemconfig(self.lbl_ping, text="--ms", fill="#94a3b8")

        self.root.after(1000, self._update_loop)
