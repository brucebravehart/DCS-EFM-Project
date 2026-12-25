"""Is the installed DCS the build that the missile warning, data link and IRST were checked against?

    python tools/native/dcs_build.py              # check (exit code 1 = the three sensors switch themselves off)
    python tools/native/dcs_build.py --update     # DCS was updated: adopt the new build if nothing relevant changed
                                                  # (then rebuild the DLL: SU57_EFM/build_mingw.bat)

SU57_EFM/src/Native.cpp calls functions of DCS that are not an official interface. DcsBuild.h holds the time stamps of
the DLLs it was made for and four addresses. After a DCS update this tool finds the addresses again and compares the
machine code of the functions whose data layout Native.cpp relies on with layout.json. If any of them changed it
refuses, and names them: then Native.cpp has to be looked at by hand. It only reads files. Needs objdump (MSYS2).
"""
import hashlib, json, re, struct, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC, OUT, LAYOUT = ROOT / "SU57_EFM/src/Native.cpp", ROOT / "SU57_EFM/src/DcsBuild.h", Path(__file__).with_name("layout.json")
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
DCS = Path(ARGS[0] if ARGS else r"D:\Eagle Dynamics\DCS World")
OBJDUMP = next((p for p in (r"C:\msys64\mingw64\bin\objdump.exe", r"C:\msys64\ucrt64\bin\objdump.exe") if Path(p).exists()), "objdump")
DLLS = ("CockpitBase", "WorldGeneral", "World", "edCore", "wRadio")
WHERE = {"cockpit": "CockpitBase", "c": "CockpitBase", "general": "WorldGeneral", "g": "WorldGeneral", "dcs.general": "WorldGeneral",
         "world": "World", "core": "edCore", "e": "edCore", "r": "wRadio"}
# Functions whose code shows the member offsets, sizes and virtual-function numbers that Native.cpp uses.
LAYOUT_OF = [("CockpitBase", p) for p in ("?get_contacts@avMLWS@", "??1avMLWS@cockpit@@UEAA", "?ClearThreats@avMLWS@", "?findByID@avMLWS@",
             "?get_spike_world@avMLWS@", "?update@avMLWS@", "??0MWS_Threat@cockpit@@QEAA@XZ", "??0avIRSensor@cockpit@@QEAA@XZ", "?search@avIRSensor@",
             "?setElecPower@avIRSensor@cockpit@@UEAA", "?setPlatformInitialLocalPosition@avPlatform@", "?c_LA@cockpit@@")] \
          + [("wRadio", p) for p in ("??0wDatalinkCommunicator@@QEAA@V?$cPointer", "??0wTransiverOwner@@QEAA@_N", "??1wTransiverOwner@@UEAA",
             "??0DlinkNetSendTransiverStatusCmn@@QEAA@W4", "?get_msgs_gueue@", "?getCommunicator@wDatalinkCommunicator@", "?send_msg@wDatalinkCommunicator@",
             "?packAirPPLI@", "?unpackAirPPLI@", "?unpackAirTrack@", "?setEnabledReceiverBits@wDatalinkCommunicator@")]


class Image:
    def __init__(self, name):
        self.path = DCS / "bin" / f"{name}.dll"
        b = self.b = self.path.read_bytes()
        pe = struct.unpack_from("<I", b, 60)[0]
        n, self.stamp, opt = struct.unpack_from("<H", b, pe + 6)[0], struct.unpack_from("<I", b, pe + 8)[0], struct.unpack_from("<H", b, pe + 20)[0]
        self.base, self.size = struct.unpack_from("<Q", b, pe + 48)[0], struct.unpack_from("<I", b, pe + 80)[0]
        exp, self.imp = struct.unpack_from("<I", b, pe + 136)[0], struct.unpack_from("<I", b, pe + 144)[0]
        self.secs = {b[o:o + 8].strip(b"\0").decode(): struct.unpack_from("<4I", b, o + 8) for o in range(pe + 24 + opt, pe + 24 + opt + 40 * n, 40)}
        count = struct.unpack_from("<I", b, self.off(exp) + 24)[0]
        funcs, names, ords = struct.unpack_from("<3I", b, self.off(exp) + 28)
        self.exports = {}
        for i in range(count):
            k = struct.unpack_from("<H", b, self.off(ords) + 2 * i)[0]
            self.exports[self.text(struct.unpack_from("<I", b, self.off(names) + 4 * i)[0])] = struct.unpack_from("<I", b, self.off(funcs) + 4 * k)[0]
        vs, va, rs, raw = self.secs[".pdata"]
        self.funcs = {f[0]: f[1] for f in struct.iter_unpack("<3I", b[raw:raw + vs // 12 * 12])}

    def off(self, rva):
        return next(rva - va + raw for vs, va, rs, raw in self.secs.values() if va <= rva < va + max(vs, rs))

    def rva(self, off):
        return next(off - raw + va for vs, va, rs, raw in self.secs.values() if raw <= off < raw + rs)

    def text(self, rva):
        o = self.off(rva)
        return self.b[o:self.b.index(b"\0", o)].decode("latin1")

    def import_slot(self, fn):
        p = self.imp
        while (d := struct.unpack_from("<5I", self.b, self.off(p)))[3]:
            i = 0
            while v := struct.unpack_from("<Q", self.b, self.off(d[0]) + 8 * i)[0]:
                if not v >> 63 and self.text(v + 2) == fn:
                    return d[4] + 8 * i
                i += 1
            p += 20

    def vtable(self, cls):
        """(address, first function) of the class's only virtual table, through its run-time type information."""
        t = self.rva(self.b.find(b".?AV" + cls.encode() + b"\0")) - 16
        k = -1
        while (k := self.b.find(struct.pack("<I", t), k + 1)) >= 0:
            col = k - 12
            if struct.unpack_from("<I", self.b, col)[0] == 1 and struct.unpack_from("<I", self.b, col + 20)[0] == self.rva(col):
                q = self.b.find(struct.pack("<Q", self.base + self.rva(col)))
                if q >= 0:
                    return self.rva(q) + 8, struct.unpack_from("<Q", self.b, q + 8)[0] - self.base

    def code(self, rva):
        """The function's instructions with everything that merely moves around taken out."""
        end = self.funcs.get(rva)
        if not end:                                    # leaf function: up to the padding
            end = rva + re.compile(rb"\xcc\xcc").search(self.b, self.off(rva)).start() - self.off(rva)
        t = subprocess.run([OBJDUMP, "-d", "--no-show-raw-insn", f"--start-address={self.base + rva:#x}", f"--stop-address={self.base + end:#x}",
                            str(self.path)], capture_output=True, text=True, timeout=60).stdout
        lines = [x.split("\t")[-1].strip() for x in t[t.index(">:") + 2:].strip().splitlines()]
        def target(m):
            a = int(m[1], 16) - self.base
            return f"+{a - rva:#x}" if rva <= a < end else "X"
        return "\n".join(re.sub(r"\b0x(?=18\w{7}\b)", "0x", re.sub(r"\b(0x18[0-9a-f]{7})\b", target, re.sub(r"-?0x\w+\(%rip\).*", "RIP", x))) for x in lines)


# The lookup of a world object by its number has no name. It is short: registry->find(id), then object->self().
FIND = re.compile(rb"\x48\x83\xec\x28\x48\x8b\x05....\x8b\xd1\x48\x8b\x08\x48\x8b\x01\xff\x50\x10\x48\x85\xc0\x74\x11\x48\x8b\x08\x48\x8b\x51\x38\x48\x8b\xc8\x48\x83\xc4\x28\x48\xff\xe2\x48\x83\xc4\x28\xc3", re.S)

img = {n: Image(n) for n in DLLS}
c = img["CockpitBase"]
bad = 0
used = re.findall(r'bind\(([\w.]+), \w+, "(\?[^"]+)"\)', SRC.read_text(encoding="utf-8"))
for where, fn in used:
    if fn not in img[WHERE[where]].exports:
        bad += 1
        print("FAIL no longer in", WHERE[where], fn)
finds = [m.start() for m in FIND.finditer(c.b)]
table = c.vtable("MLWS_contact@cockpit@@")
if len(finds) != 1 or not table:
    print("FAIL object lookup or contact class not found", finds, table)
    sys.exit(1)
values = {"malloc": c.import_slot("malloc"), "free": c.import_slot("free"), "contact": table[0], "dtor": table[1], "find": c.rva(finds[0])}
prints = {}
for dll, prefix in LAYOUT_OF:
    n = next((k for k in img[dll].exports if k.startswith(prefix)), None)
    prints[prefix] = hashlib.sha256(img[dll].code(img[dll].exports[n]).encode()).hexdigest()[:16] if n else "missing"
version = json.loads((DCS / "autoupdate.cfg").read_text(encoding="utf-8")).get("version", "?")
header = f"""#pragma once
// Written by tools/native/dcs_build.py --update; do not edit. The DCS build Native.cpp was checked against.
#include <cstddef>
#include <cstdint>
namespace su57 {{ namespace build {{
constexpr const char* kVersion = "{version}";
struct Image {{ const wchar_t* name; std::uint32_t stamp, size; }};
constexpr Image {", ".join(f'k{n[0].upper() + n[1:]}{{L"{n}.dll", {i.stamp:#x}, {i.size:#x}}}' for n, i in img.items())};
constexpr std::size_t kMallocSlot = {values['malloc']:#x}, kFreeSlot = {values['free']:#x}, kContactTable = {values['contact']:#x},
                      kContactDtor = {values['dtor']:#x}, kFindObject = {values['find']:#x};
}}}}
"""
print(f"DCS {version}: {len(used)} functions looked up, {len(prints)} layouts read, {bad} missing")
if "--accept-layout" in sys.argv:                      # after Native.cpp was compared with the new code by hand
    LAYOUT.write_text(json.dumps({"checked": version, "functions": prints}, indent=1) + "\n", encoding="utf-8")
old = json.loads(LAYOUT.read_text(encoding="utf-8"))["functions"]
for k, v in prints.items():
    if old.get(k) != v:
        bad += 1
        print("CHANGED", k)
same = OUT.exists() and OUT.read_text(encoding="utf-8").replace("\r\n", "\n").split("kVersion")[1].split("\n", 1)[1] == header.split("kVersion")[1].split("\n", 1)[1]
if bad:
    print("Not usable as it is: the three sensors must stay off on this build until Native.cpp has been checked against it.")
elif same:
    print("ok   DcsBuild.h fits the installed DCS")
elif "--update" in sys.argv:
    OUT.write_text(header, encoding="utf-8")
    print("DcsBuild.h updated: rebuild the DLL (SU57_EFM/build_mingw.bat) and copy the mod again")
else:
    bad = 1
    print("DCS has another build than DcsBuild.h, but the code is the same: run this with --update, then rebuild the DLL")
sys.exit(bad > 0)
