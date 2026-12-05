"""
AeroBoost - Main GUI Interface
Futuristic Cyberpunk / Dark Mode Gamer Aesthetic
Ultra-lightweight (<15 MB RAM footprint)
Features:
- Enable Gaming Boost at the top
- Power Plan Tuning Engine with System Scan
- Multi-GPU Switching with Real-Time Load % (GPU 0: AMD / GPU 1: NVIDIA)
- Multi-Disk Active Usage % Monitoring (Disk 0 / Disk 1)
- Dual-Monitor In-App Telemetry & Anti-Sink Floating HUD (Display FPS)
"""
import ctypes
import os
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
import urllib.request

from src.config import (
    THEME, FONTS, APP_NAME, APP_VERSION, APP_UPDATE_TIME, APP_SUBTITLE,
    REMOTE_VERSION_URL, DIRECT_UPDATE_URL
)
from src.core_optimizer import OptimizerEngine, is_admin, get_available_power_schemes
from src.hardware_monitor import HardwareMonitor
from src.memory_manager import MemoryManager
from src.overlay_window import MiniGameOverlay


class CustomProgressBar(tk.Canvas):
    """Sleek neon progress bar with dynamic color."""
    def __init__(self, parent, width=135, height=6, bg=THEME["bg_card"], **kwargs):
        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, **kwargs)
        self.width = width
        self.height = height
        self.percent = 0.0
        self.bar_color = THEME["cyan"]
        self.draw()

    def set_value(self, percent: float, color=None):
        self.percent = max(0.0, min(100.0, percent))
        if color:
            self.bar_color = color
        self.draw()

    def draw(self):
        self.delete("all")
        self.create_rectangle(0, 0, self.width, self.height, fill="#1c2533", outline="")
        fill_w = int((self.percent / 100.0) * self.width)
        if fill_w > 0:
            self.create_rectangle(0, 0, fill_w, self.height, fill=self.bar_color, outline="")


class AeroBoostApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} v{APP_VERSION} - Portable Game Optimizer & Telemetry HUD")
        self.root.geometry("920x740")
        self.root.minsize(880, 660)
        self.root.configure(bg=THEME["bg_main"])
        
        # High DPI sharpness
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

        # Backend systems
        self.optimizer = OptimizerEngine()
        self.memory_mgr = MemoryManager()
        self.monitor = HardwareMonitor()
        self.overlay = MiniGameOverlay(self.root, self.monitor)
        
        # State
        self.admin_mode = is_admin()
        self.power_schemes = get_available_power_schemes()
        self.selected_target_scheme_guid = tk.StringVar(value="AUTO")
        
        # Build Interface
        self._build_header()
        self._build_hero_switch()
        self._build_power_plan_selector()
        self._build_telemetry_banner()
        self._build_metrics_grid()
        self._build_action_bar()
        self._build_bottom_tabs()

        # Start background monitor thread
        self.monitor.start_polling(interval=1.0)
        
        # UI Refresh Loop
        self._refresh_ui_loop()

        # Silent background update check
        threading.Thread(target=self._check_update, daemon=True).start()

        # Close handler
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_header(self):
        """Top Header with Title, Mode Badges, and Admin Status."""
        header_frame = tk.Frame(self.root, bg=THEME["bg_main"], pady=8, padx=20)
        header_frame.pack(fill="x")

        # Left Title
        left_box = tk.Frame(header_frame, bg=THEME["bg_main"])
        left_box.pack(side="left")

        title_lbl = tk.Label(
            left_box,
            text=f"⚡ {APP_NAME.upper()}",
            font=("Segoe UI", 16, "bold"),
            fg=THEME["cyan"],
            bg=THEME["bg_main"]
        )
        title_lbl.pack(anchor="w")

        sub_lbl = tk.Label(
            left_box,
            text=f"{APP_SUBTITLE}  •  v{APP_VERSION} Portable ({APP_UPDATE_TIME})",
            font=FONTS["subtitle"],
            fg=THEME["text_secondary"],
            bg=THEME["bg_main"]
        )
        sub_lbl.pack(anchor="w")

        # Right Badges
        right_box = tk.Frame(header_frame, bg=THEME["bg_main"])
        right_box.pack(side="right")

        self.check_update_btn = tk.Button(
            right_box,
            text="🔄 Cek Update",
            font=("Segoe UI", 8, "bold"),
            fg=THEME["text_primary"],
            bg="#1e293b",
            activebackground="#334155",
            activeforeground="#ffffff",
            relief="flat",
            padx=8,
            pady=2,
            cursor="hand2",
            command=self.manual_check_update
        )
        self.check_update_btn.pack(side="right", padx=4)

        admin_text = "🛡️ ADMIN ELEVATED" if self.admin_mode else "⚙️ STANDARD USER"
        admin_fg = THEME["green"] if self.admin_mode else THEME["yellow"]
        admin_badge = tk.Label(
            right_box,
            text=admin_text,
            font=("Segoe UI", 8, "bold"),
            fg=admin_fg,
            bg="#161f2d",
            padx=10,
            pady=4,
            relief="flat"
        )
        admin_badge.pack(side="right", padx=6)

        if not self.admin_mode:
            elevate_btn = tk.Button(
                right_box,
                text="⚡ Run As Admin",
                font=("Segoe UI", 8, "bold"),
                fg="#000000",
                bg=THEME["cyan"],
                activebackground="#38bdf8",
                relief="flat",
                padx=8,
                pady=2,
                cursor="hand2",
                command=self.restart_as_admin
            )
            elevate_btn.pack(side="right", padx=4)

    def _build_hero_switch(self):
        """Master Gaming Boost Card (At the top)."""
        self.hero_card = tk.Frame(
            self.root,
            bg=THEME["bg_card"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
            padx=18,
            pady=12
        )
        self.hero_card.pack(fill="x", padx=20, pady=(2, 6))

        info_frame = tk.Frame(self.hero_card, bg=THEME["bg_card"])
        info_frame.pack(side="left", fill="both", expand=True)

        self.boost_status_lbl = tk.Label(
            info_frame,
            text="STATUS: NORMAL MODE (SAFE DEFAULT)",
            font=("Segoe UI", 11, "bold"),
            fg=THEME["text_secondary"],
            bg=THEME["bg_card"]
        )
        self.boost_status_lbl.pack(anchor="w")

        self.boost_desc_lbl = tk.Label(
            info_frame,
            text="Safe 1.0ms Timer Resolution  •  Dynamic Power Scheme  •  Low-Latency TCP  •  100% Automatic State Restoration",
            font=FONTS["small"],
            fg=THEME["text_muted"],
            bg=THEME["bg_card"],
            pady=2
        )
        self.boost_desc_lbl.pack(anchor="w")

        self.toggle_btn = tk.Button(
            self.hero_card,
            text="ENABLE GAMING BOOST",
            font=("Segoe UI", 10, "bold"),
            bg="#1e293b",
            fg=THEME["cyan"],
            activebackground="#00f0ff",
            activeforeground="#000000",
            relief="flat",
            padx=20,
            pady=8,
            cursor="hand2",
            highlightthickness=1,
            highlightbackground=THEME["cyan"],
            command=self.toggle_gaming_boost
        )
        self.toggle_btn.pack(side="right")

    def _build_power_plan_selector(self):
        """Power Plan selection card (Directly under Gaming Boost)."""
        card = tk.Frame(self.root, bg="#10151f", highlightthickness=1, highlightbackground=THEME["border"], padx=16, pady=8)
        card.pack(fill="x", padx=20, pady=(0, 6))

        top_row = tk.Frame(card, bg="#10151f")
        top_row.pack(fill="x")

        tk.Label(
            top_row,
            text="⚡ Power Plan Tuning Engine (System Scan):",
            font=FONTS["body_bold"],
            fg=THEME["text_primary"],
            bg="#10151f"
        ).pack(side="left")

        active_plan_name = "Balanced"
        for s in self.power_schemes:
            if s["is_active"]:
                active_plan_name = s["name"]
                break

        self.active_plan_lbl = tk.Label(
            top_row,
            text=f"Initial System Plan: [{active_plan_name}] (Akan di-restore ke sini saat OFF)",
            font=FONTS["small"],
            fg=THEME["cyan"],
            bg="#10151f"
        )
        self.active_plan_lbl.pack(side="right")

        bot_row = tk.Frame(card, bg="#10151f")
        bot_row.pack(fill="x", pady=(4, 0))

        tk.Label(
            bot_row,
            text="Pilih Power Plan saat Boost aktif:",
            font=FONTS["small"],
            fg=THEME["text_secondary"],
            bg="#10151f"
        ).pack(side="left", padx=(0, 8))

        options_map = {"⚡ [AUTO] AeroBoost Recommended (Ultimate / High Performance)": "AUTO"}
        for s in self.power_schemes:
            key = f"🎮 {s['name']} ({s['guid'][:8]}...)"
            options_map[key] = s["guid"]

        self.power_options_map = options_map
        combo_values = list(options_map.keys())

        default_choice = combo_values[0]
        for key in combo_values:
            if "gaming mode" in key.lower():
                default_choice = key
                self.selected_target_scheme_guid.set(options_map[key])
                break

        self.plan_combo = ttk.Combobox(
            bot_row,
            values=combo_values,
            state="readonly",
            width=58,
            font=("Segoe UI", 9)
        )
        self.plan_combo.set(default_choice)
        self.plan_combo.pack(side="left", padx=4)
        self.plan_combo.bind("<<ComboboxSelected>>", self._on_plan_selected)

        tk.Button(
            bot_row,
            text="🔄 Rescan Plans",
            font=("Segoe UI", 8),
            bg="#1e293b",
            fg=THEME["text_secondary"],
            relief="flat",
            padx=8,
            command=self._rescan_power_plans
        ).pack(side="left", padx=6)

    def _on_plan_selected(self, event=None):
        selected_text = self.plan_combo.get()
        guid = self.power_options_map.get(selected_text, "AUTO")
        self.selected_target_scheme_guid.set(guid)
        self.log_message(f"[PLAN] Target power plan set to: {selected_text}")

    def _rescan_power_plans(self):
        self.power_schemes = get_available_power_schemes()
        options_map = {"⚡ [AUTO] AeroBoost Recommended (Ultimate / High Performance)": "AUTO"}
        active_plan_name = "Balanced"
        for s in self.power_schemes:
            key = f"🎮 {s['name']} ({s['guid'][:8]}...)"
            options_map[key] = s["guid"]
            if s["is_active"]:
                active_plan_name = s["name"]

        self.power_options_map = options_map
        self.plan_combo["values"] = list(options_map.keys())
        self.active_plan_lbl.configure(text=f"Initial System Plan: [{active_plan_name}] (Akan di-restore ke sini saat OFF)")
        self.log_message(f"[PLAN] Rescanned power schemes: {len(self.power_schemes)} found.")

    def _build_telemetry_banner(self):
        """In-App Telemetry HUD Banner (Dual-Monitor 2nd Screen view)."""
        self.telemetry_frame = tk.Frame(
            self.root,
            bg="#090d14",
            highlightthickness=1,
            highlightbackground="#1f293d",
            padx=14,
            pady=5
        )
        self.telemetry_frame.pack(fill="x", padx=20, pady=2)

        tk.Label(
            self.telemetry_frame,
            text="🖥️ IN-APP TELEMETRY HUD (Ideal for 2nd Monitor Screen):",
            font=("Segoe UI", 8, "bold"),
            fg=THEME["purple"],
            bg="#090d14"
        ).pack(side="left", padx=(0, 10))

        self.live_telemetry_lbl = tk.Label(
            self.telemetry_frame,
            text="FPS Target: 144 Hz | CPU: 0% | GPU: 0% | RAM: 0.0 GB | DISK USAGE: 0% | PING: -- ms",
            font=FONTS["mono_bold"],
            fg=THEME["cyan"],
            bg="#090d14"
        )
        self.live_telemetry_lbl.pack(side="left")

    def _build_metrics_grid(self):
        """5 Hardware Monitor Cards: CPU, RAM, GPU (with 0/1 switcher), DISK (with 0/1 switcher), Ping."""
        grid_frame = tk.Frame(self.root, bg=THEME["bg_main"])
        grid_frame.pack(fill="x", padx=20, pady=4)
        grid_frame.columnconfigure((0, 1, 2, 3, 4), weight=1, uniform="cards")

        # 1. CPU Card
        self.cpu_card = tk.Frame(grid_frame, bg=THEME["bg_card"], padx=10, pady=10, highlightthickness=1, highlightbackground=THEME["border"])
        self.cpu_card.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        tk.Label(self.cpu_card, text="CPU LOAD", font=FONTS["subheader"], fg=THEME["text_secondary"], bg=THEME["bg_card"]).pack(anchor="w")
        self.cpu_val_lbl = tk.Label(self.cpu_card, text="0%", font=FONTS["metric_value"], fg=THEME["cyan"], bg=THEME["bg_card"])
        self.cpu_val_lbl.pack(anchor="w", pady=(2, 0))
        self.cpu_bar = CustomProgressBar(self.cpu_card, width=135, height=5)
        self.cpu_bar.pack(anchor="w", pady=4)
        self.cpu_sub_lbl = tk.Label(self.cpu_card, text="Timer: 15.6ms Standard", font=FONTS["small"], fg=THEME["text_muted"], bg=THEME["bg_card"])
        self.cpu_sub_lbl.pack(anchor="w")

        # 2. RAM Card
        self.ram_card = tk.Frame(grid_frame, bg=THEME["bg_card"], padx=10, pady=10, highlightthickness=1, highlightbackground=THEME["border"])
        self.ram_card.grid(row=0, column=1, sticky="nsew", padx=3)
        tk.Label(self.ram_card, text="MEMORY (RAM)", font=FONTS["subheader"], fg=THEME["text_secondary"], bg=THEME["bg_card"]).pack(anchor="w")
        self.ram_val_lbl = tk.Label(self.ram_card, text="0.0 / 0.0 GB", font=("Segoe UI", 12, "bold"), fg=THEME["purple"], bg=THEME["bg_card"])
        self.ram_val_lbl.pack(anchor="w", pady=(4, 0))
        self.ram_bar = CustomProgressBar(self.ram_card, width=135, height=5)
        self.ram_bar.pack(anchor="w", pady=4)
        self.ram_sub_lbl = tk.Label(self.ram_card, text="Load: 0%", font=FONTS["small"], fg=THEME["text_muted"], bg=THEME["bg_card"])
        self.ram_sub_lbl.pack(anchor="w")

        # 3. GPU Card (with GPU 0 / GPU 1 switcher)
        self.gpu_card = tk.Frame(grid_frame, bg=THEME["bg_card"], padx=10, pady=10, highlightthickness=1, highlightbackground=THEME["border"])
        self.gpu_card.grid(row=0, column=2, sticky="nsew", padx=3)
        
        gpu_header = tk.Frame(self.gpu_card, bg=THEME["bg_card"])
        gpu_header.pack(fill="x")
        tk.Label(gpu_header, text="GPU", font=FONTS["subheader"], fg=THEME["text_secondary"], bg=THEME["bg_card"]).pack(side="left")
        
        # GPU Switcher Combobox
        gpu_options = []
        for g in self.monitor.gpus:
            lbl = f"GPU {g['index']}: {g['short_name']}"
            gpu_options.append(lbl)

        self.gpu_combo = ttk.Combobox(
            gpu_header,
            values=gpu_options,
            state="readonly",
            width=18,
            font=("Segoe UI", 8)
        )
        # Select dedicated NVIDIA GPU (GPU 1) by default if available
        init_gpu_idx = self.monitor.selected_gpu_index
        if 0 <= init_gpu_idx < len(gpu_options):
            self.gpu_combo.current(init_gpu_idx)
        elif gpu_options:
            self.gpu_combo.current(0)
        self.gpu_combo.pack(side="right")
        self.gpu_combo.bind("<<ComboboxSelected>>", self._on_gpu_switched)

        self.gpu_val_lbl = tk.Label(self.gpu_card, text="0%", font=FONTS["metric_value"], fg=THEME["green"], bg=THEME["bg_card"])
        self.gpu_val_lbl.pack(anchor="w", pady=(2, 0))
        self.gpu_bar = CustomProgressBar(self.gpu_card, width=135, height=5)
        self.gpu_bar.pack(anchor="w", pady=4)
        self.gpu_sub_lbl = tk.Label(self.gpu_card, text="Temp: 0°C • VRAM: 0 MB", font=FONTS["small"], fg=THEME["text_muted"], bg=THEME["bg_card"])
        self.gpu_sub_lbl.pack(anchor="w")

        # 4. DISK USAGE Card (Real-time Active Time % like Task Manager!)
        self.disk_card = tk.Frame(grid_frame, bg=THEME["bg_card"], padx=10, pady=10, highlightthickness=1, highlightbackground=THEME["border"])
        self.disk_card.grid(row=0, column=3, sticky="nsew", padx=3)

        disk_header = tk.Frame(self.disk_card, bg=THEME["bg_card"])
        disk_header.pack(fill="x")
        tk.Label(disk_header, text="DISK USAGE", font=FONTS["subheader"], fg=THEME["text_secondary"], bg=THEME["bg_card"]).pack(side="left")

        disk_options = [f"Disk {d['index']}: {d['letter']}:" for d in self.monitor.drives]
        self.disk_combo = ttk.Combobox(
            disk_header,
            values=disk_options,
            state="readonly",
            width=12,
            font=("Segoe UI", 8)
        )
        if disk_options:
            self.disk_combo.current(0)
        self.disk_combo.pack(side="right")
        self.disk_combo.bind("<<ComboboxSelected>>", self._on_disk_switched)

        self.disk_val_lbl = tk.Label(self.disk_card, text="0%", font=FONTS["metric_value"], fg="#38bdf8", bg=THEME["bg_card"])
        self.disk_val_lbl.pack(anchor="w", pady=(2, 0))
        self.disk_bar = CustomProgressBar(self.disk_card, width=135, height=5)
        self.disk_bar.pack(anchor="w", pady=4)
        self.disk_sub_lbl = tk.Label(self.disk_card, text="Active Time (0% Idle)", font=FONTS["small"], fg=THEME["text_muted"], bg=THEME["bg_card"])
        self.disk_sub_lbl.pack(anchor="w")

        # 5. Network / Display Card (with Monitor 1 / Monitor 2 switcher)
        self.ping_card = tk.Frame(grid_frame, bg=THEME["bg_card"], padx=10, pady=10, highlightthickness=1, highlightbackground=THEME["border"])
        self.ping_card.grid(row=0, column=4, sticky="nsew", padx=(4, 0))

        net_header = tk.Frame(self.ping_card, bg=THEME["bg_card"])
        net_header.pack(fill="x")
        tk.Label(net_header, text="NET & DISP", font=FONTS["subheader"], fg=THEME["text_secondary"], bg=THEME["bg_card"]).pack(side="left")

        mon_options = [m["label"] for m in self.monitor.attached_monitors]
        self.mon_combo = ttk.Combobox(
            net_header,
            values=mon_options,
            state="readonly",
            width=14,
            font=("Segoe UI", 8)
        )
        if 0 <= self.monitor.selected_monitor_index < len(mon_options):
            self.mon_combo.current(self.monitor.selected_monitor_index)
        elif mon_options:
            self.mon_combo.current(0)
        self.mon_combo.pack(side="right")
        self.mon_combo.bind("<<ComboboxSelected>>", self._on_monitor_switched)

        self.ping_val_lbl = tk.Label(self.ping_card, text="-- ms", font=FONTS["metric_value"], fg=THEME["yellow"], bg=THEME["bg_card"])
        self.ping_val_lbl.pack(anchor="w", pady=(2, 0))
        self.ping_bar = CustomProgressBar(self.ping_card, width=135, height=5)
        self.ping_bar.pack(anchor="w", pady=4)
        self.ping_sub_lbl = tk.Label(self.ping_card, text="Sync: 144 Hz", font=FONTS["small"], fg=THEME["text_muted"], bg=THEME["bg_card"])
        self.ping_sub_lbl.pack(anchor="w")

    def _on_monitor_switched(self, event=None):
        idx = self.mon_combo.current()
        if idx >= 0:
            self.monitor.selected_monitor_index = idx
            mon = self.monitor.attached_monitors[idx]
            self.log_message(f"[DISPLAY] Switched monitor sensor to: {mon['full_label']}")

    def _on_gpu_switched(self, event=None):
        idx = self.gpu_combo.current()
        if idx >= 0:
            self.monitor.selected_gpu_index = idx
            gpu = self.monitor.gpus[idx]
            self.log_message(f"[GPU] Monitored GPU switched to: GPU {idx} ({gpu['name']})")

    def _on_disk_switched(self, event=None):
        idx = self.disk_combo.current()
        if idx >= 0:
            self.monitor.selected_disk_index = idx
            drive = self.monitor.drives[idx]
            self.log_message(f"[DISK] Monitored Storage switched to: {drive['label']}")

    def _build_action_bar(self):
        """Action Buttons: RAM Clean, Updated Floating HUD (Display FPS), Restore Defaults."""
        bar = tk.Frame(self.root, bg=THEME["bg_main"], pady=8, padx=20)
        bar.pack(fill="x")

        self.ram_clean_btn = tk.Button(
            bar,
            text="🧹 Safe RAM Clean (Trim Working Sets)",
            font=FONTS["body_bold"],
            bg="#162235",
            fg=THEME["cyan"],
            activebackground="#00f0ff",
            activeforeground="#000000",
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
            highlightthickness=1,
            highlightbackground="#223954",
            command=self.clean_ram_clicked
        )
        self.ram_clean_btn.pack(side="left", padx=(0, 10))

        # HUD Toggle Button
        self.hud_btn = tk.Button(
            bar,
            text="🎮 Floating Mini HUD Overlay (Display FPS)",
            font=FONTS["body_bold"],
            bg="#241635",
            fg=THEME["purple"],
            activebackground="#a855f7",
            activeforeground="#ffffff",
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
            highlightthickness=1,
            highlightbackground="#4c2882",
            command=self.toggle_overlay_clicked
        )
        self.hud_btn.pack(side="left", padx=4)

        self.restore_btn = tk.Button(
            bar,
            text="🛡️ Restore System Defaults",
            font=FONTS["body_bold"],
            bg="#2a1818",
            fg=THEME["red"],
            activebackground="#f43f5e",
            activeforeground="#ffffff",
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
            highlightthickness=1,
            highlightbackground="#4a2222",
            command=self.restore_all_clicked
        )
        self.restore_btn.pack(side="right")

    def _build_bottom_tabs(self):
        """Split view: Top Memory Consumer Processes (Left) and Safety Audit Log (Right)."""
        bottom_frame = tk.Frame(self.root, bg=THEME["bg_main"], padx=20, pady=4)
        bottom_frame.pack(fill="both", expand=True)
        bottom_frame.columnconfigure(0, weight=1)
        bottom_frame.columnconfigure(1, weight=1)
        bottom_frame.rowconfigure(0, weight=1)

        procs_card = tk.Frame(bottom_frame, bg=THEME["bg_card"], padx=14, pady=10, highlightthickness=1, highlightbackground=THEME["border"])
        procs_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        p_header = tk.Frame(procs_card, bg=THEME["bg_card"])
        p_header.pack(fill="x", pady=(0, 4))
        tk.Label(p_header, text="📊 Active Resource Consumers", font=FONTS["body_bold"], fg=THEME["text_primary"], bg=THEME["bg_card"]).pack(side="left")
        tk.Label(p_header, text="<15 MB Overhead", font=FONTS["small"], fg=THEME["green"], bg=THEME["bg_card"]).pack(side="right")

        self.proc_listbox = tk.Listbox(
            procs_card,
            bg="#0d1117",
            fg=THEME["text_secondary"],
            selectbackground="#1e293b",
            selectforeground=THEME["cyan"],
            font=FONTS["mono"],
            relief="flat",
            highlightthickness=0,
            height=6
        )
        self.proc_listbox.pack(fill="both", expand=True)

        log_card = tk.Frame(bottom_frame, bg=THEME["bg_card"], padx=14, pady=10, highlightthickness=1, highlightbackground=THEME["border"])
        log_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        l_header = tk.Frame(log_card, bg=THEME["bg_card"])
        l_header.pack(fill="x", pady=(0, 4))
        tk.Label(l_header, text="🛡️ Safety Vault & Restore Audit", font=FONTS["body_bold"], fg=THEME["text_primary"], bg=THEME["bg_card"]).pack(side="left")
        tk.Label(l_header, text="100% Non-Destructive", font=FONTS["small"], fg=THEME["cyan"], bg=THEME["bg_card"]).pack(side="right")

        self.log_text = tk.Text(
            log_card,
            bg="#0d1117",
            fg="#94a3b8",
            font=FONTS["mono"],
            relief="flat",
            highlightthickness=0,
            wrap="word",
            height=6
        )
        self.log_text.pack(fill="both", expand=True)
        self.log_text.insert("end", "[INFO] AeroBoost ready. Multi-GPU and Real-Time Disk Active Usage active.\n")
        self.log_text.see("end")

    # -------------------------------------------------------------
    # Logic & Event Handlers
    # -------------------------------------------------------------
    def toggle_gaming_boost(self):
        if not self.optimizer.is_boosted:
            target_guid = self.selected_target_scheme_guid.get()
            res = self.optimizer.enable_gaming_boost(target_power_guid=target_guid)
            self.boost_status_lbl.configure(
                text="STATUS: ⚡ GAMING BOOST ACTIVE (OPTIMIZED)",
                fg=THEME["green"]
            )
            self.toggle_btn.configure(
                text="DISABLE & RESTORE STATE",
                bg=THEME["green"],
                fg="#000000",
                activebackground="#059669",
                highlightbackground=THEME["green"]
            )
            self.hero_card.configure(highlightbackground=THEME["green"])
            self.plan_combo.configure(state="disabled")
            self.log_message(f"[BOOST] Gaming Mode Activated! Power scheme applied, Timer 1.0ms, TCP tuned.")
            if res.get("boosted_games"):
                self.log_message(f"[GAME] Boosted active game priority: {', '.join(res['boosted_games'])}")
        else:
            self.optimizer.safe_revert()
            self.boost_status_lbl.configure(
                text="STATUS: NORMAL MODE (SAFE DEFAULT)",
                fg=THEME["text_secondary"]
            )
            self.toggle_btn.configure(
                text="ENABLE GAMING BOOST",
                bg="#1e293b",
                fg=THEME["cyan"],
                activebackground="#00f0ff",
                highlightbackground=THEME["cyan"]
            )
            self.hero_card.configure(highlightbackground=THEME["border"])
            self.plan_combo.configure(state="readonly")
            self.log_message("[RESTORE] Restored initial power plan & default Windows settings.")

    def clean_ram_clicked(self):
        self.ram_clean_btn.configure(text="⏳ Cleaning...", state="disabled")
        
        def _task():
            res = self.memory_mgr.safe_purge_ram()
            freed = res["freed_mb"]
            procs = res["trimmed_processes"]
            self.root.after(0, lambda: self._on_ram_cleaned(freed, procs))

        threading.Thread(target=_task, daemon=True).start()

    def _on_ram_cleaned(self, freed_mb, count):
        self.ram_clean_btn.configure(text="🧹 Safe RAM Clean (Trim Working Sets)", state="normal")
        msg = f"[RAM] Freed ~{freed_mb:.1f} MB memory safely across {count} processes!"
        self.log_message(msg)
        messagebox.showinfo(
            "Safe Memory Clean",
            f"Successfully trimmed working sets across {count} processes.\n"
            f"Freed approximate: {freed_mb:.1f} MB\n\n"
            "Safe method: No applications were terminated or closed."
        )

    def toggle_overlay_clicked(self):
        self.overlay.toggle()
        if self.overlay.is_visible:
            self.hud_btn.configure(bg="#6b21a8", text="🎮 Mini HUD: [ACTIVE] (Display FPS)")
            self.log_message("[HUD] Floating Mini HUD Overlay (Display FPS) opened (Anti-Sink Always-On-Top).")
        else:
            self.hud_btn.configure(bg="#241635", text="🎮 Floating Mini HUD Overlay (Display FPS)")
            self.log_message("[HUD] Floating Mini HUD Overlay closed.")

    def restore_all_clicked(self):
        self.optimizer.safe_revert()
        self.boost_status_lbl.configure(
            text="STATUS: NORMAL MODE (SAFE DEFAULT)",
            fg=THEME["text_secondary"]
        )
        self.toggle_btn.configure(
            text="ENABLE GAMING BOOST",
            bg="#1e293b",
            fg=THEME["cyan"],
            activebackground="#00f0ff",
            highlightbackground=THEME["cyan"]
        )
        self.hero_card.configure(highlightbackground=THEME["border"])
        self.plan_combo.configure(state="readonly")
        self.log_message("[RESTORE] Full reset executed. Power plan and timer match pre-run snapshot.")
        messagebox.showinfo("System Restore", "All system settings, power plans, and timer states have been restored to their original defaults.")

    def restart_as_admin(self):
        if self.admin_mode:
            return
        try:
            exe_or_py = sys.executable
            args = f'"{os.path.abspath(sys.argv[0])}"'
            ctypes.windll.shell32.ShellExecuteW(None, "runas", exe_or_py, args, None, 1)
            self.root.destroy()
        except Exception as e:
            messagebox.showerror("Elevation Error", f"Could not elevate: {e}")

    def log_message(self, text: str):
        self.log_text.insert("end", f"{text}\n")
        self.log_text.see("end")

    def _refresh_ui_loop(self):
        """Periodic UI updates for hardware meters."""
        snap = self.monitor.get_snapshot()

        # 1. CPU
        cpu = snap.get("cpu_percent", 0.0)
        self.cpu_val_lbl.configure(text=f"{cpu:.1f}%")
        cpu_color = THEME["red"] if cpu > 85 else (THEME["yellow"] if cpu > 65 else THEME["cyan"])
        self.cpu_bar.set_value(cpu, cpu_color)
        timer_status = "1.0ms Low Latency" if self.optimizer.timer_resolution_active else "15.6ms Standard"
        self.cpu_sub_lbl.configure(text=f"Timer: {timer_status}")

        # 2. RAM
        ram = snap.get("ram", {})
        used = ram.get("used_gb", 0.0)
        total = ram.get("total_gb", 16.0)
        load = ram.get("load_percent", 0)
        self.ram_val_lbl.configure(text=f"{used:.1f} / {total:.1f} GB")
        ram_color = THEME["red"] if load > 88 else (THEME["yellow"] if load > 75 else THEME["purple"])
        self.ram_bar.set_value(load, ram_color)
        self.ram_sub_lbl.configure(text=f"Load: {load}% • Avail: {ram.get('avail_gb', 0):.1f} GB")

        # 3. GPU (Selected GPU)
        gpu = snap.get("active_gpu", {})
        gpu_pct = gpu.get("utilization", 0)
        gpu_temp = gpu.get("temp_c", 0)
        gpu_vram = gpu.get("vram_used_mb", 0)
        gpu_tot = gpu.get("vram_total_mb", 4096)
        
        # Display real percentage for both AMD and NVIDIA
        self.gpu_val_lbl.configure(text=f"{gpu_pct}%")
        gpu_color = THEME["red"] if gpu_temp > 80 or gpu_pct > 90 else THEME["green"]
        self.gpu_bar.set_value(gpu_pct, gpu_color)

        if gpu.get("is_nvidia"):
            temp_str = f"Temp: {gpu_temp}°C • " if gpu_temp > 0 else ""
            self.gpu_sub_lbl.configure(text=f"{temp_str}VRAM: {gpu_vram}/{gpu_tot}MB")
        else:
            self.gpu_sub_lbl.configure(text=f"VRAM: {gpu_vram}/{gpu_tot}MB iGPU")

        # 4. DISK USAGE (Real-time Active Time % like Task Manager!)
        disk = snap.get("active_disk", {})
        active_pct = disk.get("active_time_pct", 0.0)
        disk_letter = disk.get("letter", "C")
        disk_used = disk.get("used_gb", 0.0)
        disk_tot = disk.get("total_gb", 0.0)

        self.disk_val_lbl.configure(text=f"{active_pct:.0f}%")
        disk_color = THEME["red"] if active_pct > 80 else (THEME["yellow"] if active_pct > 40 else "#38bdf8")
        self.disk_bar.set_value(active_pct, disk_color)
        
        # Sub-label shows drive status and capacity
        status_text = "Heavy Load" if active_pct > 80 else ("Active" if active_pct > 5 else "Idle")
        self.disk_sub_lbl.configure(text=f"{disk_letter}: {status_text} • {disk_used:.0f}/{disk_tot:.0f}GB")

        # 5. Latency / Ping & Display Hz / RTSS Actual FPS
        ping = snap.get("ping_ms", -1)
        hz = snap.get("display_hz", 60)
        actual_fps = snap.get("actual_game_fps")
        mon = snap.get("active_monitor", {})
        mon_id = mon.get("id", 1)

        if ping > 0:
            self.ping_val_lbl.configure(text=f"{ping} ms")
            p_color = THEME["green"] if ping < 50 else (THEME["yellow"] if ping < 90 else THEME["red"])
            self.ping_bar.set_value(min(100, int(ping * 1.5)), p_color)
        else:
            self.ping_val_lbl.configure(text="Online")
            self.ping_bar.set_value(20, THEME["yellow"])

        if actual_fps is not None and actual_fps > 0:
            self.ping_sub_lbl.configure(text=f"Actual FPS: {actual_fps} • Mon {mon_id}: {hz}Hz")
            fps_banner = f"FPS: {actual_fps} (Mon {mon_id}: {hz}Hz)"
        else:
            self.ping_sub_lbl.configure(text=f"Mon {mon_id} Sync: {hz} Hz")
            fps_banner = f"Mon {mon_id} Sync: {hz} Hz"

        # 6. In-App Telemetry Banner Update
        gpu_short = gpu.get("short_name", "GPU")
        gpu_str = f"{gpu_short}: {gpu_pct}%" + (f" {gpu_temp}°C" if gpu_temp > 0 else "")
        ping_str = f"{ping}ms" if ping > 0 else "--"
        banner_text = f"{fps_banner} | CPU: {cpu:.0f}% | {gpu_str} | RAM: {used:.1f} GB ({load}%) | DISK {disk_letter}: {active_pct:.0f}% | PING: {ping_str}"
        self.live_telemetry_lbl.configure(text=banner_text)

        # 7. Top Processes
        procs = snap.get("top_processes", [])
        if procs:
            self.proc_listbox.delete(0, "end")
            for p in procs:
                self.proc_listbox.insert("end", f"  • {p['name'][:22]:<22}  {p['ram_mb']:>6.1f} MB  (PID {p['pid']})")

        # 8. Flush pending logs from optimizer
        while self.optimizer.logs:
            entry = self.optimizer.logs.pop(0)
            self.log_message(entry)

        self.root.after(1000, self._refresh_ui_loop)

    # -------------------------------------------------------------
    # Auto-Update 1-Klik via GitHub Releases
    # -------------------------------------------------------------
    def manual_check_update(self):
        self.check_update_btn.configure(state="disabled", text="⏳ Mengecek...")
        threading.Thread(target=self._check_update, args=(True,), daemon=True).start()

    def _check_update(self, manual=False):
        try:
            req = urllib.request.Request(
                REMOTE_VERSION_URL,
                headers={"User-Agent": "AeroBoost-Updater"}
            )
            with urllib.request.urlopen(req, timeout=6) as resp:
                remote_raw = resp.read().decode("utf-8").strip()
            remote_ver_str = remote_raw.split("|")[0].strip()
            remote_ts = remote_raw.split("|")[1].strip() if "|" in remote_raw else ""

            local_tuple = tuple(map(int, APP_VERSION.split(".")))
            remote_tuple = tuple(map(int, remote_ver_str.split(".")))

            if remote_tuple > local_tuple:
                def _ask():
                    msg = (
                        f"Versi baru tersedia: v{remote_ver_str}"
                        + (f" ({remote_ts})" if remote_ts else "")
                        + f"\nVersi kamu sekarang: v{APP_VERSION}\n\n"
                        "Download & update otomatis sekarang?"
                    )
                    if messagebox.askyesno("🔄 Update Tersedia", msg):
                        self._start_auto_update()
                self.root.after(0, _ask)
            elif manual:
                self.root.after(0, lambda: messagebox.showinfo(
                    "Cek Update",
                    f"AeroBoost sudah versi terbaru (v{APP_VERSION})."
                ))
        except Exception:
            if manual:
                self.root.after(0, lambda: messagebox.showwarning(
                    "Cek Update",
                    "Gagal memeriksa update.\nPastikan koneksi internet aktif dan repo GitHub sudah tersedia."
                ))
        finally:
            if manual:
                self.root.after(0, lambda: self.check_update_btn.configure(
                    state="normal", text="🔄 Cek Update"
                ))

    def _start_auto_update(self):
        """Download AeroBoost.exe terbaru & ganti file .exe portabel secara otomatis."""
        if not getattr(sys, "frozen", False):
            messagebox.showinfo(
                "Mode Source Python",
                "Kamu sedang menjalankan AeroBoost dari source Python.\n"
                "Auto-update .exe aktif otomatis saat menjalankan AeroBoost.exe."
            )
            return

        win = tk.Toplevel(self.root)
        win.title("Mengunduh Update AeroBoost...")
        win.geometry("380x110")
        win.resizable(False, False)
        win.configure(bg=THEME["bg_main"])
        win.transient(self.root)
        win.grab_set()

        lbl = tk.Label(
            win,
            text="⬇️ Menghubungkan ke GitHub Releases...",
            font=FONTS["body_bold"],
            fg=THEME["cyan"],
            bg=THEME["bg_main"],
            pady=14
        )
        lbl.pack()

        pbar = CustomProgressBar(win, width=320, height=10, bg=THEME["bg_main"])
        pbar.pack(pady=4)

        def _download():
            try:
                current_exe = sys.executable
                tmp_dir = tempfile.gettempdir()
                new_exe = os.path.join(tmp_dir, "AeroBoost_update.exe")
                bat_path = os.path.join(tmp_dir, "aeroboost_self_update.bat")

                req = urllib.request.Request(
                    DIRECT_UPDATE_URL,
                    headers={"User-Agent": "AeroBoost-Updater"}
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    total = int(resp.headers.get("Content-Length", 0) or 0)
                    downloaded = 0
                    chunk_size = 65536
                    with open(new_exe, "wb") as f:
                        while True:
                            chunk = resp.read(chunk_size)
                            if not chunk:
                                break
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total > 0:
                                pct = (downloaded / total) * 100.0
                                d_mb = downloaded / (1024 * 1024)
                                t_mb = total / (1024 * 1024)
                                self.root.after(0, lambda p=pct, d=d_mb, t=t_mb: (
                                    pbar.set_value(p, THEME["green"]),
                                    lbl.configure(text=f"⬇️ Mengunduh update... {p:.0f}% ({d:.1f}/{t:.1f} MB)")
                                ))

                bat_script = (
                    "@echo off\r\n"
                    "timeout /t 2 /nobreak >nul\r\n"
                    f":retry\r\n"
                    f"move /y \"{new_exe}\" \"{current_exe}\" >nul 2>&1\r\n"
                    f"if errorlevel 1 (\r\n"
                    f"    timeout /t 1 /nobreak >nul\r\n"
                    f"    goto retry\r\n"
                    f")\r\n"
                    f"start \"\" \"{current_exe}\"\r\n"
                    f"del \"%~f0\"\r\n"
                )
                with open(bat_path, "w", encoding="utf-8") as bf:
                    bf.write(bat_script)

                def _launch_swap():
                    win.destroy()
                    self.on_close()
                    subprocess.Popen(
                        ["cmd", "/c", bat_path],
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
                    )
                    sys.exit(0)

                self.root.after(0, _launch_swap)
            except Exception as e:
                err = str(e)
                self.root.after(0, lambda: (
                    win.destroy(),
                    messagebox.showerror("Gagal Update", f"Gagal mengunduh update:\n{err}")
                ))

        threading.Thread(target=_download, daemon=True).start()

    def on_close(self):
        try:
            self.optimizer.safe_revert()
            self.monitor.stop_polling()
            self.overlay.hide()
        except Exception:
            pass
        self.root.destroy()
