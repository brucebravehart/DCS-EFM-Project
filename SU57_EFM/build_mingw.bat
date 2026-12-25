@echo off
rem Build SU57_EFM.dll with MinGW-w64 g++ (64-bit). Install e.g. MSYS2 -> "pacman -S mingw-w64-ucrt-x86_64-gcc"
rem and run this from the "MSYS2 UCRT64" shell or with ...\ucrt64\bin on PATH.
rem -static*: no libstdc++/libgcc DLL dependencies inside the DCS process.
rem -DUNICODE: the cockpit-parameter header calls GetModuleHandle with a wide string.
cd /d "%~dp0"
if not exist ..\SU57\bin mkdir ..\SU57\bin
g++ -std=c++17 -O2 -shared -static -static-libgcc -static-libstdc++ ^
    -DUNICODE -D_UNICODE -DWIN32_LEAN_AND_MEAN -DNOMINMAX ^
    -o ..\SU57\bin\SU57_EFM.dll ^
    src\Aero.cpp src\Engine.cpp src\FCS.cpp src\EFM.cpp src\Host.cpp src\Native.cpp src\AiDoors.cpp src\dllmain.cpp
if errorlevel 1 (echo BUILD FAILED & exit /b 1)
echo Built ..\SU57\bin\SU57_EFM.dll
objdump -p ..\SU57\bin\SU57_EFM.dll | findstr /i "DLL Name ed_fm_simulate ed_fm_set_command"
