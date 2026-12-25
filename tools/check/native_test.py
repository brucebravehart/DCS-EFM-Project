"""Compiles and runs SU57_EFM/tools/nativetest/test.cpp: the logic behind missile warning, data link and IRST, without DCS.

    python tools/check/native_test.py"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; E = ROOT / "SU57_EFM"
env = dict(os.environ); env["PATH"] = os.pathsep.join([r"C:\msys64\mingw64\bin", r"C:\msys64\ucrt64\bin", env.get("PATH", "")])
gxx = shutil.which("g++", path=env["PATH"])
if not gxx: sys.exit("g++ not found (install MSYS2 gcc)")
with tempfile.TemporaryDirectory() as d:
    exe = Path(d) / "nativetest.exe"
    subprocess.run([gxx, "-std=c++17", "-O2", "-static", "-o", str(exe), str(E / "tools/nativetest/test.cpp"), str(E / "src/Host.cpp")], env=env, check=True)
    r = subprocess.run([str(exe)], env=env, capture_output=True, text=True, timeout=60)
print(r.stdout.strip()); print("native test:", "PASS" if r.returncode == 0 else "FAILED"); sys.exit(bool(r.returncode))
