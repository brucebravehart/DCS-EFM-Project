# Su-57 automated DCS test.
#  1. syncs the repo's SU57 folder into Saved Games\DCS\Mods\aircraft\SU57 (optional: -NoSync)
#  2. installs the autotest hook and builds the test mission
#  3. starts DCS, which loads the mission, flies a scripted input sequence and exits by itself
#  4. kills DCS on timeout, then prints the Su-57 log lines, hook log and telemetry verdict
# usage: powershell -File run_autotest.ps1 [-Timeout 600] [-Duration 75] [-MenuOnly] [-NoSync]
param(
    [int]$Timeout = 600,
    [int]$Duration = 75,
    # Retries for DCS crashing in its own startup (0x80000004 in random DCS modules). It happens on this PC
    # with and without mods (also DCS_updater / ModelViewer2); a plain relaunch gets through, no repair needed.
    [int]$MaxAttempts = 12,
    [switch]$MenuOnly,     # only check that DCS loads the mod and reaches the main menu
    [switch]$NoSync,
    [string]$DcsExe = "D:\Eagle Dynamics\DCS World\bin\DCS.exe",
    # Starting the game process directly with "--restarted" fails (0xC0000142): it only works when the
    # launcher spawns it. So the launcher must be switched off (Options > Misc, options.lua "launcher" = false)
    # and DCS.exe started without arguments.
    [string]$DcsArgs = "",
    [string]$Python = (Join-Path $PSScriptRoot "..\..\..\.venv\Scripts\python.exe"),
    [string]$Template = ""
)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = Resolve-Path (Join-Path $here "..\..\..")
$sg = Join-Path ([Environment]::GetFolderPath("UserProfile")) "Saved Games\DCS"
$work = Join-Path $sg "SU57_autotest"
$hooks = Join-Path $sg "Scripts\Hooks"
$log = Join-Path $sg "Logs\dcs.log"

if (Get-Process -Name DCS -ErrorAction SilentlyContinue) { throw "DCS is already running - close it first." }
$opts = Join-Path $sg "Config\options.lua"
if ((Test-Path $opts) -and (Select-String -Path $opts -Pattern '\["launcher"\]\s*=\s*true' -Quiet)) {
    throw "The DCS launcher is enabled (Options > Misc). It waits for a click, so automated runs cannot pass it - switch it off first."
}

# DCS's startup crashes (0x80000004 in random DCS modules) start after the PC resumed from sleep with the
# Hyper-V hypervisor active (Docker/WSL); a fresh restart (not "Shut down", which is hibernation with Fast
# Startup) makes DCS start first time. Warn so a run of crash retries is not mistaken for a mod problem.
$boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
$resume = Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = 'Microsoft-Windows-Power-Troubleshooter'; Id = 1; StartTime = $boot } -MaxEvents 1 -ErrorAction SilentlyContinue
if ($resume) {
    Write-Warning ("PC resumed from sleep at {0} (last restart {1}). DCS tends to crash at startup until the PC is restarted." -f $resume.TimeCreated, $boot)
}

New-Item -ItemType Directory -Force $work, $hooks | Out-Null
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $work "result.txt"), (Join-Path $work "hook.log"), (Join-Path $work "telemetry.csv")

if (-not $NoSync) {
    robocopy (Join-Path $repo "SU57") (Join-Path $sg "Mods\aircraft\SU57") /MIR /XD Source /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy failed ($LASTEXITCODE)" }
    Write-Host "mod synced to $sg\Mods\aircraft\SU57"
}
Copy-Item -Force (Join-Path $here "SU57_autotest_hook.lua") (Join-Path $hooks "SU57_autotest_hook.lua")

if (-not $Template) { $Template = Join-Path $sg "Missions\f14_1v1_client.miz" }
& $Python -I (Join-Path $here "make_mission.py") $Template (Join-Path $work "SU57_autotest.miz") 5000 700
if ($LASTEXITCODE -ne 0) { throw "mission build failed" }

$dur = if ($MenuOnly) { 0 } else { $Duration }
$editor = [int](-not $MenuOnly)
# Everything from here on runs in try/finally: the trigger file and the hook are always removed again,
# even if the run is interrupted (Ctrl+C, error). A left-over request.txt makes the hook fly the
# scripted test inputs in normal play.
try {
"duration = $dur`nmenu_only = $([int][bool]$MenuOnly)`neditor = $editor" | Set-Content -Encoding ascii (Join-Path $work "request.txt")
$miz = Join-Path $work "SU57_autotest.miz"

# Flight runs: DCS is started with "--editor <miz>" (opens the mission editor with the test mission) and
# then gets Ctrl+P, the editor's Fly hotkey (MissionEditor/modules/me_menubar.lua). The hooks' Lua state
# cannot start a mission itself (the GUI's mission module is not reachable from it).
# WScript SendKeys does not reach DCS (DirectX window); SendInput with hardware scan codes does.
Add-Type -AssemblyName Microsoft.VisualBasic
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class SU57Keys {
    [StructLayout(LayoutKind.Sequential)] struct KEYBDINPUT { public ushort wVk, wScan; public uint dwFlags, time; public IntPtr dwExtraInfo; }
    // INPUT is 40 bytes on x64 (the union holds MOUSEINPUT); with a wrong size SendInput rejects every key
    [StructLayout(LayoutKind.Explicit, Size = 40)] struct INPUT { [FieldOffset(0)] public uint type; [FieldOffset(8)] public KEYBDINPUT ki; }
    [DllImport("user32.dll")] static extern uint SendInput(uint n, INPUT[] inputs, int size);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
    const uint KEYUP = 0x2, SCANCODE = 0x8;
    static INPUT Key(ushort scan, bool up) {
        INPUT i = new INPUT(); i.type = 1; i.ki.wScan = scan; i.ki.dwFlags = SCANCODE | (up ? KEYUP : 0); return i;
    }
    static uint Send(params INPUT[] seq) {
        uint sent = 0;
        foreach (INPUT i in seq) { sent += SendInput(1, new INPUT[] { i }, Marshal.SizeOf(typeof(INPUT))); System.Threading.Thread.Sleep(60); }
        return sent;
    }
    // Windows blocks SetForegroundWindow from a background process; a synthetic Alt tap lifts that lock.
    public static bool Focus(IntPtr h) {
        for (int k = 0; k < 5 && GetForegroundWindow() != h; k++) {
            Send(Key(0x38, false), Key(0x38, true));
            ShowWindow(h, 9); SetForegroundWindow(h); System.Threading.Thread.Sleep(300);
        }
        return GetForegroundWindow() == h;
    }
    public static uint Chord(ushort mod, ushort key) { return Send(Key(mod, false), Key(key, false), Key(key, true), Key(mod, true)); }
}
"@
function Send-FlyKey {
    $p = Get-Process -Name DCS -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
    if (-not $p) { return $false }
    if (-not [SU57Keys]::Focus($p.MainWindowHandle)) { Write-Host "could not bring DCS to the front"; return $false }
    Start-Sleep -Milliseconds 700
    return ([SU57Keys]::Chord(0x1D, 0x19) -eq 4)                         # Ctrl+P = editor Fly hotkey
}

function Stop-Dcs {
    # also closes the "Application Error" dialog a crashed DCS leaves behind
    Get-Process -Name DCS, WerFault -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
}
function Test-StartupCrash([datetime]$since) {
    # On this PC DCS sometimes dies in its own startup protection (0x80000004 in Inter/WorldGeneral.dll,
    # 0xC0000142, 0xC0000005 in ntdll) before it loads any mod. Those starts are retried, not reported.
    $logStarted = (Test-Path $log) -and ((Get-Item $log).LastWriteTime -gt $since) -and
                  (Select-String -Path $log -Pattern "Loading installed modules" -Quiet)
    if ($logStarted) { return $false }
    $ev = Get-WinEvent -FilterHashtable @{ LogName = 'Application'; ProviderName = 'Application Error'; StartTime = $since } -ErrorAction SilentlyContinue |
          Where-Object { $_.Message -match 'DCS\.exe' }
    return [bool]$ev
}

$tRun = Get-Date
$status = "TIMEOUT"
for ($attempt = 1; $attempt -le $MaxAttempts; $attempt++) {
    $t0 = Get-Date
    Write-Host "attempt $attempt/$MaxAttempts : starting DCS at $t0 (timeout $Timeout s)"
    if (-not $MenuOnly) {
        Start-Process -FilePath $DcsExe -ArgumentList @("--editor", "`"$miz`"") -WorkingDirectory (Split-Path $DcsExe)
    }
    elseif ($DcsArgs) { Start-Process -FilePath $DcsExe -ArgumentList $DcsArgs -WorkingDirectory (Split-Path $DcsExe) }
    else {
        # Launch through Explorer so DCS's parent is the desktop shell, like a double-click.
        Start-Process -FilePath "$env:WINDIR\explorer.exe" -ArgumentList "`"$DcsExe`""
    }
    $seen = $false; $goneSince = $null; $status = "TIMEOUT"; $guiUp = $null; $lastKey = $null
    $hookLog = Join-Path $work "hook.log"
    while (((Get-Date) - $t0).TotalSeconds -lt $Timeout) {
        Start-Sleep -Seconds 3
        if (-not $MenuOnly) {
            # GUI ready = the hook has loaded; then press Fly every 10 s until the simulation runs
            if (-not $guiUp -and (Test-Path $hookLog) -and ((Get-Item $hookLog).LastWriteTime -gt $t0)) { $guiUp = Get-Date }
            $flying = (Test-Path $hookLog) -and (Select-String -Path $hookLog -Pattern "mission load|simulation start|player aircraft" -Quiet)
            if ($guiUp -and -not $flying -and ((Get-Date) - $guiUp).TotalSeconds -gt 8 -and
                (-not $lastKey -or ((Get-Date) - $lastKey).TotalSeconds -gt 30)) {
                if (Send-FlyKey) { Write-Host "sent Ctrl+P (Fly) to DCS"; $lastKey = Get-Date }
            }
        }
        $running = [bool](Get-Process -Name DCS -ErrorAction SilentlyContinue)
        if ($running) { $seen = $true; $goneSince = $null }
        if (Test-Path (Join-Path $work "result.txt")) { $status = "FINISHED"; break }
        if ($MenuOnly -and (Test-Path $log) -and ((Get-Item $log).LastWriteTime -gt $t0) -and (Select-String -Path $log -Pattern "END OF INIT" -Quiet)) {
            Start-Sleep -Seconds 5; $status = "MENU_REACHED"; break
        }
        if (((Get-Date) - $t0).TotalSeconds -gt 10 -and (Test-StartupCrash $t0)) { $status = "STARTUP_CRASH"; break }
        if ($seen -and -not $running) {
            if (-not $goneSince) { $goneSince = Get-Date }
            elseif (((Get-Date) - $goneSince).TotalSeconds -gt 20) { $status = "DCS_EXITED_EARLY"; break }
        }
    }
    Start-Sleep -Seconds 5
    if (Get-Process -Name DCS -ErrorAction SilentlyContinue) { Write-Host "stopping DCS"; Stop-Dcs }
    if ($status -eq "DCS_EXITED_EARLY" -and (Test-StartupCrash $t0)) { $status = "STARTUP_CRASH" }
    if ($status -ne "STARTUP_CRASH") { break }
    Write-Host "DCS crashed during its own startup (not the mod) - retrying"
    Stop-Dcs
    Start-Sleep -Seconds 10
}
$t0 = $tRun
} finally {
    Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $work "request.txt"), (Join-Path $hooks "SU57_autotest_hook.lua")
    Write-Host "autotest hook and trigger removed"
}
Write-Host ("status: $status after {0:N0} s" -f ((Get-Date) - $t0).TotalSeconds)
& $Python -I (Join-Path $here "analyze.py") $work $log
