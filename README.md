# ⚡ AeroBoost - Portable Game Optimizer & Lightweight System HUD

**AeroBoost** adalah aplikasi optimizer dan monitor performa gaming Windows portabel (single `.exe`) yang dirancang khusus untuk **100% aman (non-destructive)** dan **dapat langsung dipindah ke perangkat mana saja tanpa instalasi**.

---

## 🌟 Fitur Utama & Pembaruan Terbaru

### 1. ⚡ Gaming Boost & Dynamic Power Plan Engine
* **Tombol Master di Paling Atas**: Status sistem dan tombol master **"ENABLE GAMING BOOST"** berada di posisi paling atas untuk aktivasi cepat 1-klik sebelum bermain game.
* **Scan Seluruh Power Plan di PC**: Tepat di bawahnya, AeroBoost membaca seluruh skema daya yang ada di Windows Anda (termasuk power plan kustom yang Anda buat sendiri, seperti *Gaming Mode*, *Balanced*, *Super Saving*, *Ultimate Performance*, dll.).
* **100% State Restoration**:
  * AeroBoost mencatat power plan awal Anda sebelum dioptimalkan (misal: *Balanced*).
  * Saat **ENABLE GAMING BOOST** ditekan, sistem berganti ke power plan target pilihan Anda (misal: *Gaming Mode*).
  * Begitu tombol dimatikan (**DISABLE**) atau aplikasi ditutup, sistem **otomatis kembali 100% ke power plan awal** Anda!

### 2. 🎮 Multi-GPU Sensor Real-Time (GPU 0 & GPU 1)
* **Membaca Real-Time Load % untuk Semua GPU**:
  * **GPU 1: NVIDIA GeForce RTX 3050 Laptop GPU** *(Dedicated GPU)* — Menampilkan beban %, pemakaian VRAM (hingga 4GB), dan suhu GPU real-time (°C) via driver NVIDIA.
  * **GPU 0: AMD Radeon(TM) Graphics** *(Integrated GPU)* — Menampilkan utilisasi 3D render engine real-time (0%–100%) dan VRAM via Windows Performance Data Helper.
* **Bebas Beralih**: Anda bisa mengganti tampilan GPU secara instan via dropdown pada kartu GPU. Secara default, kartu NVIDIA dipilih otomatis saat startup.

### 3. 💾 Disk Usage % (Active Time Real-Time Seperti Task Manager)
* **Bukan Sekadar Kapasitas, tapi Utilisasi Kerja (Usage %)**:
  * Menampilkan **Active Time % (0% - 100%)** persis seperti di Windows Task Manager!
  * 0% saat idle, dan naik hingga 100% saat game sedang loading aset, downloading, atau rendering data.
* **Pilihan Disk 0 & Disk 1**:
  * **Disk 0**: `C: [Area 51]` *(System SSD)*
  * **Disk 1**: `D: [Games Zone]` *(Gaming SSD)*
  * Bisa dipilih secara instan melalui dropdown pada kartu DISK USAGE.

### 4. 🛡️ In-Game Mini HUD (Pantang Tenggelam / Anti-Sink Always-on-Top)
* **Tampil Selalu di Paling Depan**:
  * Dirancang khusus dengan *continuous Win32 HWND_TOPMOST assertion* sehingga tidak akan tertimpa atau tenggelam di belakang game seperti **World War Z**, **Fortnite**, **Valorant**, dll.
* **Format Telemetri Lengkap**:
  `⚡ AERO | FPS: ~144 | CPU: 18% | GPU: RTX 64% 52°C | RAM: 5.4G | DSK: 4% | 22ms`
* **Tips Khusus Game Layar Penuh (Seperti World War Z)**:
  * Pastikan pengaturan tampilan game Anda diatur ke mode **"Borderless Windowed"** (atau *Windowed Fullscreen* / *Tanpa Batas*). Ini adalah standar kompetitif agar overlay HUD Windows dapat mengambang bebas di atas game tanpa terpotong render exclusive.
* **Multi-Monitor Snap**: Klik kanan pada HUD untuk langsung memindahkannya ke Monitor 1 atau Monitor 2, atau drag bebas dengan klik kiri.

### 5. 🛡️ Safe Memory Cleaner ("Smart Purge")
* **Tanpa Force-Kill / Crash**: Menggunakan Windows API resmi `psapi.EmptyWorkingSet`.
* Memerintahkan Windows Memory Manager untuk memangkas Private Working Set dari proses-proses yang idle ke standby memory. Melegakan RAM untuk game tanpa membuat browser tertutup atau data hilang.

### 6. 🚀 Input Latency & Network Tweaks
* **High-Precision Timer (1.0ms)**: Mengaktifkan interrupt timer 1.0ms (`timeBeginPeriod`) untuk menghilangkan micro-stuttering dan input delay mouse/keyboard.
* **Low-Latency TCP**: Mengoptimalkan `TcpAckFrequency` dan `TCPNoDelay` serta menonaktifkan *Network Throttling Index* saat bermain game (dengan backup dan restore penuh).
* **Game Priority Elevation**: Menaikkan prioritas proses game aktif ke *High Priority*.

---

## 🚀 Cara Menjalankan

1. Jalankan `AeroBoost.exe` dari folder Downloads Anda.
2. Pilih target Power Plan yang ingin digunakan (misal: *Gaming Mode*).
3. Klik tombol **"ENABLE GAMING BOOST"** di bagian atas.
4. Klik **"🎮 Floating Mini HUD Overlay (Display FPS)"** untuk menampilkan HUD di layar game Anda, atau geser jendela AeroBoost ke monitor kedua.
5. Setelah selesai bermain, matikan tombol atau tutup aplikasi: semua settingan Windows Anda otomatis kembali normal seperti semula!
