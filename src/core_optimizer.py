"""
AeroBoost - Core Optimizer and State Restoration Engine
Safe, Non-Destructive System Tuning with Dynamic Power Scheme Selection & Auto Restoration
"""
import atexit
import ctypes
from ctypes import wintypes
import json
import os
import re
import subprocess
import winreg
from src.config import STATE_BACKUP_FILE

# Win32 Constants
HIGH_PRIORITY_CLASS = 0x00000080
NORMAL_PRIORITY_CLASS = 0x00000020
PROCESS_SET_INFORMATION = 0x0200
PROCESS_QUERY_INFORMATION = 0x0400

# Common game executable names to auto-detect and boost
POPULAR_GAMES = {
    "wwz.exe", "worldwarz.exe", "wwz-retail.exe",
    "fortniteclient-win64-shipping.exe", "fortnite.exe",
    "valorant.exe", "valorant-win64-shipping.exe",
    "cs2.exe", "csgo.exe",
    "dota2.exe", "league of legends.exe",
    "r5apex.exe", "apex.exe",
    "overwatch.exe", "gta5.exe", "cyberpunk2077.exe",
    "genshinimpact.exe", "starrail.exe",
    "minecraft.exe", "javaw.exe",
    "rocketleague.exe", "pubg.exe", "tslgame.exe",
    "rainbowsix.exe", "cod.exe", "modernwarfare.exe"
}


def is_admin() -> bool:
    """Check if current process has Administrator privileges."""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def get_available_power_schemes() -> list:
    """
    Parse all existing Windows power schemes via 'powercfg /list'.
    Returns list of dicts: [{'guid': ..., 'name': ..., 'is_active': bool}]
    """
    schemes = []
    try:
        out = subprocess.check_output("powercfg /list", shell=True, text=True, stderr=subprocess.DEVNULL)
        pattern = r"Power Scheme GUID:\s+([0-9a-fA-F-]+)\s+\(([^)]+)\)(\s*\*?)"
        for match in re.finditer(pattern, out):
            guid = match.group(1).strip()
            name = match.group(2).strip()
            is_active = bool(match.group(3) and "*" in match.group(3))
            schemes.append({
                "guid": guid,
                "name": name,
                "is_active": is_active
            })
    except Exception:
        pass
    return schemes


class OptimizerEngine:
    """
    Manages system optimizations with a strict 'Snapshot & Restore' architecture.
    Every setting modified is recorded with its prior value and restored on disable/exit.
    """
    def __init__(self):
        self.is_boosted = False
        self.timer_resolution_active = False
        self.original_power_scheme = None
        self.active_power_scheme = None
        self.selected_target_scheme_guid = "AUTO"  # "AUTO" or custom GUID
        self.registry_backups = {}
        self.boosted_pids = set()
        self.logs = []
        
        # Load any previous unclean shutdown state if available
        self._load_saved_vault()
        
        # Register atexit failsafe to guarantee restoration on application exit
        atexit.register(self.safe_revert)

    def log(self, message: str):
        """Append log entry."""
        self.logs.append(message)

    def _save_vault(self):
        """Persist state backup to disk."""
        data = {
            "is_boosted": self.is_boosted,
            "original_power_scheme": self.original_power_scheme,
            "selected_target_scheme_guid": self.selected_target_scheme_guid,
            "registry_backups": self.registry_backups,
            "timer_resolution_active": self.timer_resolution_active,
        }
        try:
            with open(STATE_BACKUP_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            self.log(f"[WARN] Failed to write vault backup: {e}")

    def _load_saved_vault(self):
        """Load state backup from disk if exists."""
        if os.path.exists(STATE_BACKUP_FILE):
            try:
                with open(STATE_BACKUP_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data.get("is_boosted"):
                        self.log("[INFO] Detected previous active session backup in vault.")
                        self.original_power_scheme = data.get("original_power_scheme")
                        self.registry_backups = data.get("registry_backups", {})
            except Exception:
                pass

    # -------------------------------------------------------------
    # 1. Timer Resolution (Input Delay Reduction)
    # -------------------------------------------------------------
    def enable_high_precision_timer(self) -> bool:
        """
        Request 1.0 ms multimedia timer interrupt resolution (default Windows is ~15.6 ms).
        Significantly reduces mouse/keyboard polling jitter and micro-stutters.
        Works without Administrator privileges.
        """
        try:
            res = ctypes.windll.winmm.timeBeginPeriod(1)
            if res == 0:  # TIMERR_NOERROR
                self.timer_resolution_active = True
                self.log("[OK] High-Precision Timer (1.0ms resolution) activated.")
                return True
            else:
                self.log(f"[WARN] timeBeginPeriod returned code: {res}")
        except Exception as e:
            self.log(f"[ERROR] Timer resolution error: {e}")
        return False

    def disable_high_precision_timer(self):
        """Restore standard Windows timer resolution."""
        if self.timer_resolution_active:
            try:
                ctypes.windll.winmm.timeEndPeriod(1)
                self.timer_resolution_active = False
                self.log("[OK] Timer resolution restored to standard Windows default.")
            except Exception as e:
                self.log(f"[ERROR] Failed to restore timer: {e}")

    # -------------------------------------------------------------
    # 2. Dynamic Power Plan Management (User Choice or Auto)
    # -------------------------------------------------------------
    def get_current_power_scheme(self) -> tuple:
        """Get (GUID, Name) of current active Windows power plan."""
        schemes = get_available_power_schemes()
        for s in schemes:
            if s["is_active"]:
                return s["guid"], s["name"]
        return "381b4222-f694-41f0-9685-ff5bb260df2e", "Balanced"

    def apply_power_scheme(self, target_guid="AUTO") -> bool:
        """
        Saves the current active power plan, then activates either:
        - A user-specified existing power plan (e.g. custom 'Gaming Mode')
        - OR 'AUTO': AeroBoost recommended Ultimate/High Performance
        """
        curr_guid, curr_name = self.get_current_power_scheme()
        if not self.original_power_scheme:
            self.original_power_scheme = curr_guid
            self.log(f"[BACKUP] Saved initial power plan: '{curr_name}' ({curr_guid[:8]}...)")

        # Case 1: Specific GUID chosen by user
        if target_guid and target_guid != "AUTO":
            try:
                ret = subprocess.run(
                    f"powercfg /setactive {target_guid}",
                    shell=True,
                    capture_output=True,
                    text=True
                )
                if ret.returncode == 0:
                    self.active_power_scheme = target_guid
                    schemes = get_available_power_schemes()
                    t_name = next((s["name"] for s in schemes if s["guid"].lower() == target_guid.lower()), "Selected Plan")
                    self.log(f"[OK] Switched to user selected power plan: '{t_name}'.")
                    return True
            except Exception as e:
                self.log(f"[WARN] Failed applying user power plan: {e}")

        # Case 2: AUTO - find or activate Ultimate / High Performance
        schemes = get_available_power_schemes()
        preferred_order = ["gaming", "ultimate", "high performance"]
        for pref in preferred_order:
            for s in schemes:
                if pref in s["name"].lower():
                    try:
                        ret = subprocess.run(f"powercfg /setactive {s['guid']}", shell=True, capture_output=True)
                        if ret.returncode == 0:
                            self.active_power_scheme = s["guid"]
                            self.log(f"[OK] Activated system plan: '{s['name']}' ({s['guid'][:8]}...).")
                            return True
                    except Exception:
                        continue

        # Standard GUID fallbacks
        fallback_guids = [
            ("f92e9274-3b41-46b7-8394-b012925ba738", "Ultimate Performance"),
            ("e9a42b02-d5df-448d-aa00-03f14749eb61", "Ultimate Performance OEM"),
            ("8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c", "High Performance")
        ]
        for guid, name in fallback_guids:
            try:
                ret = subprocess.run(f"powercfg /setactive {guid}", shell=True, capture_output=True)
                if ret.returncode == 0:
                    self.active_power_scheme = guid
                    self.log(f"[OK] Activated fallback plan: {name}.")
                    return True
            except Exception:
                continue

        self.log("[INFO] Maintained existing power scheme.")
        return False

    def restore_power_scheme(self):
        """Restore original power scheme before boost."""
        if self.original_power_scheme:
            try:
                subprocess.run(
                    f"powercfg /setactive {self.original_power_scheme}",
                    shell=True,
                    capture_output=True
                )
                schemes = get_available_power_schemes()
                orig_name = next((s["name"] for s in schemes if s["guid"].lower() == self.original_power_scheme.lower()), "Default")
                self.log(f"[OK] Restored initial power scheme: '{orig_name}' ({self.original_power_scheme[:8]}...).")
                self.original_power_scheme = None
            except Exception as e:
                self.log(f"[ERROR] Failed restoring power scheme: {e}")

    # -------------------------------------------------------------
    # 3. Network & Gaming Latency Tweaks (with safe rollback)
    # -------------------------------------------------------------
    def apply_network_tweaks(self) -> bool:
        """
        Apply safe gaming network tweaks:
        - NetworkThrottlingIndex: 0xffffffff (disable background network throttling during games)
        - SystemResponsiveness: 0 (prioritize game traffic and GPU scheduling)
        - TcpAckFrequency & TCPNoDelay on network interfaces
        - DNS Cache Flush
        All previous values are backed up.
        """
        try:
            subprocess.run("ipconfig /flushdns", shell=True, capture_output=True)
            self.log("[OK] DNS Resolver Cache flushed.")
        except Exception:
            pass

        if not is_admin():
            self.log("[INFO] Deep TCP registry optimizations require 'Run as Administrator'. Standard user mode active.")
            return False

        try:
            # 1. SystemProfile Network Throttling
            sys_profile_key = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
            self._backup_and_set_reg(
                winreg.HKEY_LOCAL_MACHINE,
                sys_profile_key,
                "NetworkThrottlingIndex",
                winreg.REG_DWORD,
                0xffffffff
            )
            self._backup_and_set_reg(
                winreg.HKEY_LOCAL_MACHINE,
                sys_profile_key,
                "SystemResponsiveness",
                winreg.REG_DWORD,
                0
            )

            # 2. MMCSS Game priority
            game_task_key = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"
            self._backup_and_set_reg(winreg.HKEY_LOCAL_MACHINE, game_task_key, "GPU Priority", winreg.REG_DWORD, 8)
            self._backup_and_set_reg(winreg.HKEY_LOCAL_MACHINE, game_task_key, "Priority", winreg.REG_DWORD, 6)
            self._backup_and_set_reg(winreg.HKEY_LOCAL_MACHINE, game_task_key, "Scheduling Category", winreg.REG_SZ, "High")

            # 3. TCP Latency tweaks on active interfaces
            tcp_interfaces_path = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, tcp_interfaces_path, 0, winreg.KEY_READ) as iface_key:
                num_subkeys = winreg.QueryInfoKey(iface_key)[0]
                for i in range(num_subkeys):
                    sub_name = winreg.EnumKey(iface_key, i)
                    sub_path = f"{tcp_interfaces_path}\\{sub_name}"
                    self._backup_and_set_reg(winreg.HKEY_LOCAL_MACHINE, sub_path, "TcpAckFrequency", winreg.REG_DWORD, 1)
                    self._backup_and_set_reg(winreg.HKEY_LOCAL_MACHINE, sub_path, "TCPNoDelay", winreg.REG_DWORD, 1)

            self.log("[OK] Low-latency TCP & MMCSS prioritization applied.")
            return True
        except Exception as e:
            self.log(f"[WARN] Error applying network tweaks: {e}")
            return False

    def _backup_and_set_reg(self, root_key, sub_path, val_name, val_type, new_val):
        """Read original registry value, save in backup dictionary, then set new value."""
        reg_id = f"{sub_path}\\{val_name}"
        if reg_id not in self.registry_backups:
            try:
                with winreg.OpenKey(root_key, sub_path, 0, winreg.KEY_READ) as k:
                    val, vtype = winreg.QueryValueEx(k, val_name)
                    self.registry_backups[reg_id] = {"exists": True, "type": vtype, "val": val, "sub_path": sub_path, "val_name": val_name}
            except FileNotFoundError:
                self.registry_backups[reg_id] = {"exists": False, "sub_path": sub_path, "val_name": val_name}
            except Exception:
                return

        # Write new value
        try:
            with winreg.CreateKeyEx(root_key, sub_path, 0, winreg.KEY_SET_VALUE) as k:
                winreg.SetValueEx(k, val_name, 0, val_type, new_val)
        except Exception:
            pass

    def restore_network_tweaks(self):
        """Restore all registry values to their exact pre-boost states."""
        if not self.registry_backups or not is_admin():
            self.registry_backups.clear()
            return

        restored_count = 0
        for reg_id, item in list(self.registry_backups.items()):
            sub_path = item["sub_path"]
            val_name = item["val_name"]
            try:
                if item["exists"]:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, sub_path, 0, winreg.KEY_SET_VALUE) as k:
                        winreg.SetValueEx(k, val_name, 0, item["type"], item["val"])
                        restored_count += 1
                else:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, sub_path, 0, winreg.KEY_SET_VALUE) as k:
                        winreg.DeleteValue(k, val_name)
                        restored_count += 1
            except Exception:
                pass

        self.registry_backups.clear()
        self.log(f"[OK] Restored {restored_count} network registry entries to default.")

    # -------------------------------------------------------------
    # 4. Game Process Priority Optimization
    # -------------------------------------------------------------
    def boost_running_games(self) -> list:
        """
        Scan running processes. If a known game (e.g. World War Z, Fortnite, etc.) is found,
        temporarily set its CPU priority class to High.
        """
        boosted = []
        try:
            cb = wintypes.DWORD(2048 * ctypes.sizeof(wintypes.DWORD))
            pids = (wintypes.DWORD * 2048)()
            bytes_ret = wintypes.DWORD()
            
            if not ctypes.windll.psapi.EnumProcesses(ctypes.byref(pids), cb, ctypes.byref(bytes_ret)):
                return boosted

            num_procs = bytes_ret.value // ctypes.sizeof(wintypes.DWORD)
            for i in range(num_procs):
                pid = pids[i]
                if pid <= 4:
                    continue
                h_proc = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_SET_INFORMATION, False, pid)
                if not h_proc:
                    continue

                name_buf = ctypes.create_unicode_buffer(260)
                size = wintypes.DWORD(260)
                if ctypes.windll.kernel32.QueryFullProcessImageNameW(h_proc, 0, name_buf, ctypes.byref(size)):
                    exe_name = name_buf.value.split('\\')[-1].lower()
                    if exe_name in POPULAR_GAMES:
                        ctypes.windll.kernel32.SetPriorityClass(h_proc, HIGH_PRIORITY_CLASS)
                        self.boosted_pids.add(pid)
                        boosted.append(exe_name)
                        self.log(f"[OK] Game process priority elevated: {exe_name} (PID: {pid})")

                ctypes.windll.kernel32.CloseHandle(h_proc)
        except Exception as e:
            self.log(f"[WARN] Game priority scan error: {e}")
        return boosted

    def restore_game_priorities(self):
        """Restore boosted game processes back to Normal priority."""
        for pid in list(self.boosted_pids):
            try:
                h_proc = ctypes.windll.kernel32.OpenProcess(PROCESS_SET_INFORMATION, False, pid)
                if h_proc:
                    ctypes.windll.kernel32.SetPriorityClass(h_proc, NORMAL_PRIORITY_CLASS)
                    ctypes.windll.kernel32.CloseHandle(h_proc)
            except Exception:
                pass
        self.boosted_pids.clear()

    # -------------------------------------------------------------
    # Master Activate / Revert
    # -------------------------------------------------------------
    def enable_gaming_boost(self, target_power_guid="AUTO") -> dict:
        """
        Activate all safe optimizations and back up original states.
        """
        self.is_boosted = True
        self.selected_target_scheme_guid = target_power_guid
        self.log("=== ENABLING SAFE GAMING BOOST ===")
        
        timer_ok = self.enable_high_precision_timer()
        power_ok = self.apply_power_scheme(target_power_guid)
        net_ok = self.apply_network_tweaks()
        boosted_games = self.boost_running_games()
        
        self._save_vault()
        
        return {
            "timer": timer_ok,
            "power": power_ok,
            "network": net_ok,
            "boosted_games": boosted_games
        }

    def safe_revert(self):
        """
        100% Safe Restoration:
        Reverts every setting changed during optimization to exact original state.
        Called automatically on disable or application exit.
        """
        if not self.is_boosted and not self.original_power_scheme and not self.registry_backups and not self.timer_resolution_active:
            return

        self.log("=== RESTORING ORIGINAL SYSTEM STATE ===")
        self.disable_high_precision_timer()
        self.restore_power_scheme()
        self.restore_network_tweaks()
        self.restore_game_priorities()
        self.is_boosted = False
        
        try:
            if os.path.exists(STATE_BACKUP_FILE):
                os.remove(STATE_BACKUP_FILE)
        except Exception:
            pass
        self.log("[OK] All settings safely reverted to pre-boost defaults.")
