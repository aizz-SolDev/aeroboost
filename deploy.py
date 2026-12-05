import os
import shutil

src_exe = r"C:\Users\diori\.gemini\antigravity\scratch\AeroBoost_Package\AeroBoost\AeroBoost.exe"
src_readme = r"C:\Users\diori\.gemini\antigravity\scratch\AeroBoost_Package\AeroBoost\README.md"
dest_folder = r"C:\Users\diori\Downloads\AeroBoost"
dest_exe = os.path.join(dest_folder, "AeroBoost.exe")
dest_old = os.path.join(dest_folder, "AeroBoost_old.exe")
dest_readme = os.path.join(dest_folder, "README.md")

# Try to update README first
try:
    shutil.copy2(src_readme, dest_readme)
    print("README.md updated.")
except Exception as e:
    print("README error:", e)

# Try renaming locked exe
try:
    if os.path.exists(dest_old):
        try:
            os.remove(dest_old)
        except Exception:
            pass
    os.rename(dest_exe, dest_old)
    shutil.copy2(src_exe, dest_exe)
    print("Hot-swap succeeded! AeroBoost.exe replaced with the newest version.")
except Exception as e:
    print("Could not rename existing exe:", e)
    # Save as AeroBoost_v2.exe
    v2_path = os.path.join(dest_folder, "AeroBoost_v2.exe")
    shutil.copy2(src_exe, v2_path)
    print("Copied as AeroBoost_v2.exe in Downloads folder!")
