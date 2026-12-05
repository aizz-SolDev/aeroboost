import os
import shutil

src_dir = r"C:\Users\diori\.gemini\antigravity\scratch\AeroBoost"
pkg_dir = r"C:\Users\diori\.gemini\antigravity\scratch\AeroBoost_Package\AeroBoost"
os.makedirs(pkg_dir, exist_ok=True)

shutil.copy2(os.path.join(src_dir, "dist", "AeroBoost.exe"), os.path.join(pkg_dir, "AeroBoost.exe"))
shutil.copy2(os.path.join(src_dir, "README.md"), os.path.join(pkg_dir, "README.md"))

bat_path = os.path.join(pkg_dir, "Jalankan_AeroBoost.bat")
with open(bat_path, "w", encoding="utf-8") as f:
    f.write('@echo off\nstart "" "%~dp0AeroBoost.exe"\n')

print("Prepared package contents:")
for item in os.listdir(pkg_dir):
    p = os.path.join(pkg_dir, item)
    print(f" - {item} ({os.path.getsize(p)} bytes)")
