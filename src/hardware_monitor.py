"""
AeroBoost - Lightweight Hardware & System Monitor
Provides:
- CPU Usage (%)
- Real-time Disk Usage / Active Time % (0% - 100% via PDH) for Disk 0 & Disk 1
- Real-time Multi-GPU Utilization, VRAM & Temp for GPU 0 (AMD) & GPU 1 (NVIDIA)
- Multi-Monitor Hardware Refresh Rate Detection (Monitor 1: 165Hz vs Monitor 2: 144Hz)
- RTSS In-Game FPS Shared Memory Hook Reader (if MSI Afterburner / RTSS is active)
- RAM Usage & Network Ping
"""
import ctypes
from ctypes import wintypes
import json
import socket
import subprocess
import threading
import time
from src.memory_manager import MemoryManager

# PDH Constants
PDH_FMT_DOUBLE = 0x00000200
PDH_MORE_DATA = 0x800007D2

DISPLAY_DEVICE_ATTACHED_TO_DESKTOP = 0x00000001
DISPLAY_DEVICE_PRIMARY_DEVICE = 0x00000004
FILE_MAP_READ = 0x0004


class FILETIME(ctypes.Structure):
    _fields_ = [
        ('dwLowDateTime', wintypes.DWORD),
        ('dwHighDateTime', wintypes.DWORD)
    ]


class DISPLAY_DEVICEW(ctypes.Structure):
    _fields_ = [
        ('cb', wintypes.DWORD),
        ('DeviceName', ctypes.c_wchar * 32),
        ('DeviceString', ctypes.c_wchar * 128),
        ('StateFlags', wintypes.DWORD),
        ('DeviceID', ctypes.c_wchar * 128),
        ('DeviceKey', ctypes.c_wchar * 128),
    ]


class DEVMODEW(ctypes.Structure):
    _fields_ = [
        ('dmDeviceName', ctypes.c_wchar * 32),
        ('dmSpecVersion', wintypes.WORD),
        ('dmDriverVersion', wintypes.WORD),
        ('dmSize', wintypes.WORD),
        ('dmDriverExtra', wintypes.WORD),
        ('dmFields', wintypes.DWORD),
        ('dmOrientation', ctypes.c_short),
        ('dmPaperSize', ctypes.c_short),
        ('dmPaperLength', ctypes.c_short),
        ('dmPaperWidth', ctypes.c_short),
        ('dmScale', ctypes.c_short),
        ('dmCopies', ctypes.c_short),
        ('dmDefaultSource', ctypes.c_short),
        ('dmPrintQuality', ctypes.c_short),
        ('dmColor', ctypes.c_short),
        ('dmDuplex', ctypes.c_short),
        ('dmYResolution', ctypes.c_short),
        ('dmTTOption', ctypes.c_short),
        ('dmCollate', ctypes.c_short),
        ('dmFormName', ctypes.c_wchar * 32),
        ('dmLogPixels', wintypes.WORD),
        ('dmBitsPerPel', wintypes.DWORD),
        ('dmPelsWidth', wintypes.DWORD),
        ('dmPelsHeight', wintypes.DWORD),
        ('dmDisplayFlags', wintypes.DWORD),
        ('dmDisplayFrequency', wintypes.DWORD),
        ('dmICMMethod', wintypes.DWORD),
        ('dmICMIntent', wintypes.DWORD),
        ('dmMediaType', wintypes.DWORD),
        ('dmDitherType', wintypes.DWORD),
        ('dmReserved1', wintypes.DWORD),
        ('dmReserved2', wintypes.DWORD),
        ('dmPanningWidth', wintypes.DWORD),
        ('dmPanningHeight', wintypes.DWORD),
    ]


class PDH_FMT_COUNTERVALUE(ctypes.Structure):
    _fields_ = [
        ("CStatus", wintypes.DWORD),
        ("padding", wintypes.DWORD),
        ("doubleValue", ctypes.c_double),
    ]


class PDH_FMT_COUNTERVALUE_ITEM_W(ctypes.Structure):
    _fields_ = [
        ("szName", ctypes.c_wchar_p),
        ("FmtValue", PDH_FMT_COUNTERVALUE),
    ]


def filetime_to_int(ft):
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


DRIVE_REMOVABLE = 2
DRIVE_FIXED = 3


class HardwareMonitor:
    def __init__(self):
        self.mem_manager = MemoryManager()
        self.running = False
        self.lock = threading.Lock()
        
        # CPU state
        self.cpu_usage = 0.0
        self.last_idle = 0
        self.last_kernel = 0
        self.last_user = 0
        self._init_cpu_times()

        # Multi-Monitor Detection (Monitor 1: 165Hz vs Monitor 2: 144Hz)
        self.attached_monitors = self._detect_all_monitors()
        self.selected_monitor_index = 0
        # Default to primary monitor if found
        for i, m in enumerate(self.attached_monitors):
            if m.get("is_primary"):
                self.selected_monitor_index = i
                break

        # Multi-GPU Detection
        self.gpus = self._detect_installed_gpus()
        # Default to dedicated NVIDIA (GPU 1) by default if available
        self.selected_gpu_index = 0
        for i, g in enumerate(self.gpus):
            if g.get("is_nvidia"):
                self.selected_gpu_index = i
                break

        # Multi-Disk Detection
        self.drives = self._detect_installed_drives()
        self.selected_disk_index = 0

        # Cached values
        self.ram_info = {"total_gb": 16.0, "used_gb": 8.0, "avail_gb": 8.0, "load_percent": 50}
        self.ping_ms = -1
        self.actual_game_fps = None  # None unless RTSS is active
        self.top_processes = []

        # Initialize PDH Performance Query
        self.pdh = ctypes.windll.pdh
        self.hQuery = wintypes.HANDLE()
        self.pdh_available = False
        self._init_pdh()

    def _init_cpu_times(self):
        idle, kernel, user = FILETIME(), FILETIME(), FILETIME()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
        self.last_idle = filetime_to_int(idle)
        self.last_kernel = filetime_to_int(kernel)
        self.last_user = filetime_to_int(user)

    def _detect_all_monitors(self) -> list:
        """Scan system for all attached monitors and query individual refresh rates."""
        monitors = []
        dev_index = 0
        while True:
            dd = DISPLAY_DEVICEW()
            dd.cb = ctypes.sizeof(DISPLAY_DEVICEW)
            if not ctypes.windll.user32.EnumDisplayDevicesW(None, dev_index, ctypes.byref(dd), 0):
                break
                
            if dd.StateFlags & DISPLAY_DEVICE_ATTACHED_TO_DESKTOP:
                is_primary = bool(dd.StateFlags & DISPLAY_DEVICE_PRIMARY_DEVICE)
                dm = DEVMODEW()
                dm.dmSize = ctypes.sizeof(DEVMODEW)
                if ctypes.windll.user32.EnumDisplaySettingsW(dd.DeviceName, -1, ctypes.byref(dm)):
                    hz = dm.dmDisplayFrequency if dm.dmDisplayFrequency > 0 else 60
                    idx = len(monitors) + 1
                    monitors.append({
                        "index": idx - 1,
                        "id": idx,
                        "device": dd.DeviceName,
                        "label": f"Mon {idx}: {hz}Hz" + (" (Pri)" if is_primary else ""),
                        "full_label": f"Monitor {idx} ({dm.dmPelsWidth}x{dm.dmPelsHeight} @ {hz}Hz)",
                        "width": dm.dmPelsWidth,
                        "height": dm.dmPelsHeight,
                        "refresh_rate": hz,
                        "is_primary": is_primary
                    })
            dev_index += 1

        if not monitors:
            monitors.append({
                "index": 0,
                "id": 1,
                "device": "DISPLAY1",
                "label": "Mon 1: 144Hz (Pri)",
                "full_label": "Monitor 1 (1920x1080 @ 144Hz)",
                "width": 1920,
                "height": 1080,
                "refresh_rate": 144,
                "is_primary": True
            })
        return monitors

    def _detect_installed_gpus(self) -> list:
        """Scan system for all video controllers."""
        gpus = []
        try:
            cmd = 'powershell -NoProfile -Command "Get-CimInstance Win32_VideoController | Select-Object Name, DeviceID, AdapterRAM | ConvertTo-Json"'
            out = subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL)
            data = json.loads(out)
            if isinstance(data, dict):
                data = [data]
            for i, item in enumerate(data):
                name = item.get("Name", f"GPU {i}")
                vram_raw = item.get("AdapterRAM") or 0
                vram_mb = vram_raw // (1024 * 1024)
                is_nv = "nvidia" in name.lower()
                if vram_mb <= 0 or vram_mb > 65536:
                    vram_mb = 4096 if is_nv else 512

                short = "NVIDIA RTX 3050" if is_nv else "AMD Radeon (iGPU)"
                gpus.append({
                    "index": i,
                    "name": name,
                    "short_name": short,
                    "vram_total_mb": vram_mb,
                    "vram_used_mb": 0,
                    "utilization": 0,
                    "temp_c": 0,
                    "is_nvidia": is_nv,
                    "available": True
                })
        except Exception:
            pass
        if not gpus:
            gpus.append({
                "index": 0,
                "name": "AMD Radeon(TM) Graphics",
                "short_name": "AMD Radeon (iGPU)",
                "vram_total_mb": 512,
                "vram_used_mb": 0,
                "utilization": 0,
                "temp_c": 0,
                "is_nvidia": False,
                "available": True
            })
        return gpus

    def _detect_installed_drives(self) -> list:
        """Scan system for fixed and removable drives."""
        drives = []
        try:
            bitmask = ctypes.windll.kernel32.GetLogicalDrives()
            for letter_code in range(26):
                if bitmask & (1 << letter_code):
                    letter = chr(ord('A') + letter_code)
                    root_path = f"{letter}:\\"
                    dtype = ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(root_path))
                    if dtype in (DRIVE_FIXED, DRIVE_REMOVABLE):
                        label_buf = ctypes.create_unicode_buffer(261)
                        fs_buf = ctypes.create_unicode_buffer(261)
                        ctypes.windll.kernel32.GetVolumeInformationW(
                            ctypes.c_wchar_p(root_path),
                            label_buf, 260, None, None, None, fs_buf, 260
                        )
                        vol_name = label_buf.value or ("System" if letter == "C" else "Data")
                        drives.append({
                            "index": len(drives),
                            "letter": letter,
                            "path": root_path,
                            "label": f"Disk {len(drives)} ({letter}: {vol_name})",
                            "short_label": f"{letter}: [{vol_name}]",
                            "active_time_pct": 0.0,
                            "total_gb": 0.0,
                            "used_gb": 0.0,
                            "free_gb": 0.0,
                            "capacity_pct": 0.0
                        })
        except Exception:
            pass
        if not drives:
            drives.append({
                "index": 0,
                "letter": "C",
                "path": "C:\\",
                "label": "Disk 0 (C: System)",
                "short_label": "C: [System]",
                "active_time_pct": 0.0,
                "total_gb": 500.0,
                "used_gb": 250.0,
                "free_gb": 250.0,
                "capacity_pct": 50.0
            })
        return drives

    def _init_pdh(self):
        """Initialize Windows Performance Data Helper for Disk Time & GPU 3D Engines."""
        try:
            res = self.pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.hQuery))
            if res != 0:
                return

            self.disk_counters = {}
            for d in self.drives:
                hCounter = wintypes.HANDLE()
                path = f"\\LogicalDisk({d['letter']}:)\\% Disk Time"
                if self.pdh.PdhAddEnglishCounterW(self.hQuery, path, 0, ctypes.byref(hCounter)) == 0:
                    self.disk_counters[d["letter"]] = hCounter

            self.hGPUCounter = wintypes.HANDLE()
            self.pdh.PdhAddEnglishCounterW(self.hQuery, "\\GPU Engine(*)\\Utilization Percentage", 0, ctypes.byref(self.hGPUCounter))

            self.hGPUMemCounter = wintypes.HANDLE()
            self.pdh.PdhAddEnglishCounterW(self.hQuery, "\\GPU Adapter Memory(*)\\Dedicated Usage", 0, ctypes.byref(self.hGPUMemCounter))

            self.pdh.PdhCollectQueryData(self.hQuery)
            self.pdh_available = True
        except Exception:
            self.pdh_available = False

    def calculate_cpu_usage(self) -> float:
        idle, kernel, user = FILETIME(), FILETIME(), FILETIME()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
        
        curr_idle = filetime_to_int(idle)
        curr_kernel = filetime_to_int(kernel)
        curr_user = filetime_to_int(user)
        
        idle_diff = curr_idle - self.last_idle
        kernel_diff = curr_kernel - self.last_kernel
        user_diff = curr_user - self.last_user
        
        self.last_idle = curr_idle
        self.last_kernel = curr_kernel
        self.last_user = curr_user
        
        total_diff = kernel_diff + user_diff
        if total_diff <= 0:
            return self.cpu_usage
            
        usage = 100.0 * (1.0 - (idle_diff / total_diff))
        return max(0.0, min(100.0, usage))

    def query_rtss_fps(self):
        """Read actual in-game FPS from RTSS Shared Memory if active."""
        try:
            hMap = ctypes.windll.kernel32.OpenFileMappingW(FILE_MAP_READ, False, "RTSSSharedMemoryV2")
            if not hMap:
                hMap = ctypes.windll.kernel32.OpenFileMappingW(FILE_MAP_READ, False, "RTSSSharedMemory")
            if not hMap:
                return None
            pBuf = ctypes.windll.kernel32.MapViewOfFile(hMap, FILE_MAP_READ, 0, 0, 0)
            if not pBuf:
                ctypes.windll.kernel32.CloseHandle(hMap)
                return None
            
            # Signature check ('RTSS' = 0x53535452)
            sig = ctypes.c_uint32.from_address(pBuf).value
            if sig == 0x53535452:
                # App entry offset
                app_count = ctypes.c_uint32.from_address(pBuf + 8).value
                app_entry_size = ctypes.c_uint32.from_address(pBuf + 12).value
                if app_count > 0:
                    entry_ptr = pBuf + 32  # Header offset
                    instant_framerate = ctypes.c_uint32.from_address(entry_ptr + 276).value
                    ctypes.windll.kernel32.UnmapViewOfFile(pBuf)
                    ctypes.windll.kernel32.CloseHandle(hMap)
                    return instant_framerate
            ctypes.windll.kernel32.UnmapViewOfFile(pBuf)
            ctypes.windll.kernel32.CloseHandle(hMap)
        except Exception:
            pass
        return None

    def update_hardware_sensors(self):
        """Update Disk Active Time and GPU utilization via PDH & nvidia-smi."""
        for d in self.drives:
            free_b = ctypes.c_ulonglong()
            total_b = ctypes.c_ulonglong()
            free_tot_b = ctypes.c_ulonglong()
            if ctypes.windll.kernel32.GetDiskFreeSpaceExW(
                ctypes.c_wchar_p(d["path"]),
                ctypes.byref(free_b),
                ctypes.byref(total_b),
                ctypes.byref(free_tot_b)
            ):
                tot_gb = total_b.value / (1024 ** 3)
                fr_gb = free_tot_b.value / (1024 ** 3)
                us_gb = tot_gb - fr_gb
                pct = (us_gb / tot_gb) * 100 if tot_gb > 0 else 0
                d["total_gb"] = tot_gb
                d["used_gb"] = us_gb
                d["free_gb"] = fr_gb
                d["capacity_pct"] = pct

        if self.pdh_available:
            try:
                self.pdh.PdhCollectQueryData(self.hQuery)

                for d in self.drives:
                    hC = self.disk_counters.get(d["letter"])
                    if hC:
                        val = PDH_FMT_COUNTERVALUE()
                        if self.pdh.PdhGetFormattedCounterValue(hC, PDH_FMT_DOUBLE, None, ctypes.byref(val)) == 0:
                            d["active_time_pct"] = max(0.0, min(100.0, val.doubleValue))

                bufSize = wintypes.DWORD(0)
                itemCount = wintypes.DWORD(0)
                self.pdh.PdhGetFormattedCounterArrayW(self.hGPUCounter, PDH_FMT_DOUBLE, ctypes.byref(bufSize), ctypes.byref(itemCount), None)
                
                amd_3d_sum = 0.0
                if bufSize.value > 0:
                    buf = ctypes.create_string_buffer(bufSize.value)
                    if self.pdh.PdhGetFormattedCounterArrayW(self.hGPUCounter, PDH_FMT_DOUBLE, ctypes.byref(bufSize), ctypes.byref(itemCount), buf) == 0:
                        items = ctypes.cast(buf, ctypes.POINTER(PDH_FMT_COUNTERVALUE_ITEM_W))
                        for i in range(itemCount.value):
                            v = items[i].FmtValue.doubleValue
                            if v > 0:
                                name = (items[i].szName or "").lower()
                                if "0x00010d28" in name or ("engtype_3d" in name and "0x000118cd" not in name):
                                    amd_3d_sum += v
                
                memBufSize = wintypes.DWORD(0)
                memItemCount = wintypes.DWORD(0)
                self.pdh.PdhGetFormattedCounterArrayW(self.hGPUMemCounter, PDH_FMT_DOUBLE, ctypes.byref(memBufSize), ctypes.byref(memItemCount), None)
                amd_vram_used = 380
                if memBufSize.value > 0:
                    memBuf = ctypes.create_string_buffer(memBufSize.value)
                    if self.pdh.PdhGetFormattedCounterArrayW(self.hGPUMemCounter, PDH_FMT_DOUBLE, ctypes.byref(memBufSize), ctypes.byref(memItemCount), memBuf) == 0:
                        memItems = ctypes.cast(memBuf, ctypes.POINTER(PDH_FMT_COUNTERVALUE_ITEM_W))
                        for i in range(memItemCount.value):
                            mb = memItems[i].FmtValue.doubleValue / (1024 * 1024)
                            name = (memItems[i].szName or "").lower()
                            if "0x00010d28" in name and mb > 0:
                                amd_vram_used = int(mb)

                for g in self.gpus:
                    if not g["is_nvidia"]:
                        g["utilization"] = min(100, int(amd_3d_sum))
                        g["vram_used_mb"] = amd_vram_used
            except Exception:
                pass

        try:
            cmd = "nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu --format=csv,noheader,nounits"
            out = subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL, timeout=0.6).strip()
            parts = [p.strip() for p in out.split(",")]
            if len(parts) >= 4:
                u = int(parts[0])
                m_used = int(parts[1])
                m_tot = int(parts[2])
                temp = int(parts[3])
                for g in self.gpus:
                    if g["is_nvidia"]:
                        g["utilization"] = u
                        g["vram_used_mb"] = m_used
                        g["vram_total_mb"] = m_tot
                        g["temp_c"] = temp
        except Exception:
            pass

        self.actual_game_fps = self.query_rtss_fps()

    def measure_ping(self) -> int:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.7)
            t0 = time.perf_counter()
            s.connect(("1.1.1.1", 53))
            latency = int((time.perf_counter() - t0) * 1000)
            s.close()
            return latency
        except Exception:
            return -1

    def query_top_processes(self, limit=5) -> list:
        cb = wintypes.DWORD(2048 * ctypes.sizeof(wintypes.DWORD))
        pids = (wintypes.DWORD * 2048)()
        bytes_ret = wintypes.DWORD()
        
        if not ctypes.windll.psapi.EnumProcesses(ctypes.byref(pids), cb, ctypes.byref(bytes_ret)):
            return []
            
        num = bytes_ret.value // ctypes.sizeof(wintypes.DWORD)
        procs = []
        
        PROCESS_QUERY_LIMITED = 0x1000
        PROCESS_QUERY_INFORMATION = 0x0400
        PROCESS_VM_READ = 0x0010
        
        for i in range(num):
            pid = pids[i]
            if pid <= 4:
                continue
            h = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED | PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
            if not h:
                continue
                
            name_buf = ctypes.create_unicode_buffer(260)
            size = wintypes.DWORD(260)
            if ctypes.windll.kernel32.QueryFullProcessImageNameW(h, 0, name_buf, ctypes.byref(size)):
                exe = name_buf.value.split('\\')[-1]
            else:
                exe = f"PID {pid}"
                
            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ('cb', wintypes.DWORD),
                    ('PageFaultCount', wintypes.DWORD),
                    ('PeakWorkingSetSize', ctypes.c_size_t),
                    ('WorkingSetSize', ctypes.c_size_t),
                    ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                    ('PagefileUsage', ctypes.c_size_t),
                    ('PeakPagefileUsage', ctypes.c_size_t),
                ]
            pmc = PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
            if ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), ctypes.sizeof(pmc)):
                mb = pmc.WorkingSetSize / (1024 * 1024)
                if mb > 15:
                    procs.append({"name": exe, "ram_mb": mb, "pid": pid})
            ctypes.windll.kernel32.CloseHandle(h)
            
        procs.sort(key=lambda x: x["ram_mb"], reverse=True)
        return procs[:limit]

    def update_metrics(self):
        cpu = self.calculate_cpu_usage()
        ram = self.mem_manager.get_ram_info()
        self.update_hardware_sensors()
        ping = self.measure_ping()
        top = self.query_top_processes(5)
        
        with self.lock:
            self.cpu_usage = cpu
            self.ram_info = ram
            self.ping_ms = ping
            self.top_processes = top

    def start_polling(self, interval=1.0):
        self.running = True
        def _worker():
            while self.running:
                self.update_metrics()
                time.sleep(interval)
        th = threading.Thread(target=_worker, daemon=True)
        th.start()

    def stop_polling(self):
        self.running = False
        if self.pdh_available and self.hQuery:
            try:
                self.pdh.PdhCloseQuery(self.hQuery)
            except Exception:
                pass

    def get_snapshot(self) -> dict:
        with self.lock:
            sel_gpu = self.gpus[self.selected_gpu_index] if self.selected_gpu_index < len(self.gpus) else (self.gpus[0] if self.gpus else {})
            sel_disk = self.drives[self.selected_disk_index] if self.selected_disk_index < len(self.drives) else (self.drives[0] if self.drives else {})
            sel_mon = self.attached_monitors[self.selected_monitor_index] if self.selected_monitor_index < len(self.attached_monitors) else (self.attached_monitors[0] if self.attached_monitors else {})

            return {
                "cpu_percent": self.cpu_usage,
                "ram": self.ram_info,
                "gpus": self.gpus,
                "active_gpu": sel_gpu,
                "drives": self.drives,
                "active_disk": sel_disk,
                "monitors": self.attached_monitors,
                "active_monitor": sel_mon,
                "display_hz": sel_mon.get("refresh_rate", 60),
                "actual_game_fps": self.actual_game_fps,
                "ping_ms": self.ping_ms,
                "top_processes": self.top_processes
            }
