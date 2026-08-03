#!/usr/bin/env python3
"""
Build script for packaging CopyTrans into a standalone binary using PyInstaller.
Works on Windows 11, macOS, and Linux.
"""

import sys
import subprocess
import os
from pathlib import Path

def build():
    print("==================================================")
    print(" Building CopyTrans Standalone Desktop Executable")
    print("==================================================")

    current_dir = Path(__file__).parent.resolve()
    main_script = current_dir / "app.py"

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onedir",             # Output as directory (or --onefile)
        "--windowed",           # Hide console window
        "--name", "SnapPaper",
        "--clean",
        "--add-data", f"{current_dir / 'assets'}{os.pathsep}assets",
    ]

    # PyInstaller's --icon expects a platform-native format: .ico on Windows,
    # .icns on macOS. Skip it elsewhere rather than pass an incompatible file.
    if sys.platform == "win32":
        icon_path = current_dir / "assets" / "logo.ico"
        if icon_path.exists():
            cmd += ["--icon", str(icon_path)]

    cmd.append(str(main_script))

    print(f"Executing: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=current_dir)
    
    if result.returncode == 0:
        print("\n[SUCCESS] Build finished successfully!")
        print(f"Output location: {current_dir / 'dist' / 'SnapPaper'}")
    else:
        print("\n[ERROR] PyInstaller build failed!")
        sys.exit(result.returncode)

if __name__ == "__main__":
    build()
