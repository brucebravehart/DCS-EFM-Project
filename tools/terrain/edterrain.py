"""Create, or load and re-save, DCS terrain files with ED's own edterrain4.dll.

Runs outside DCS. Only exported functions are called; nothing is unpacked or patched.
Always work on COPIES: open mode 0 WRITES to (and wipes) the file, mode 1 reads it.

  python edterrain.py empty <kind> <out>
  python edterrain.py resave <kind> <copy-of-source> <out>     kind: surface5 | sd5 | ref
"""
import ctypes as C
import os
import sys

BIN = os.environ.get("DCS_BIN", r"D:\Eagle Dynamics\DCS World\bin")
KINDS = {
    "surface5": "Surface5File@landscape5",
    "sd5": "SurfaceDetails5File@landscape4",
    "ref": "lReferenceFile@landscape4",
}
READ = 1
P = C.c_void_p


def main(argv):
    if len(argv) < 3 or argv[0] not in ("empty", "resave") or argv[1] not in KINDS \
            or len(argv) != (3 if argv[0] == "empty" else 4):
        sys.exit(__doc__)
    op, cls, out = argv[0], KINDS[argv[1]], os.path.abspath(argv[-1])
    src = os.path.abspath(argv[2]) if op == "resave" else None
    for path in filter(None, (src, out)):
        if os.path.normcase(path).startswith(os.path.normcase(os.path.dirname(BIN)) + os.sep):
            sys.exit("refusing to touch the DCS install: use a copy elsewhere")
    if os.path.exists(out):
        sys.exit("output exists: " + out)

    C.windll.kernel32.SetErrorMode(0x8003)
    os.add_dll_directory(BIN)
    libs = [C.WinDLL(os.path.join(BIN, n + ".dll"), winmode=0x1100)
            for n in ("edCore", "edterrainCore", "offshore", "edterrain4")]

    def fn(name, res, *args):
        for lib in libs:
            f = getattr(lib, name, None)
            if f:
                f.restype, f.argtypes = res, args
                return f
        sys.exit("DCS no longer exports " + name)

    # Object sizes are not published, so the buffers are far larger than needed.
    obj_buf, mmf_buf = C.create_string_buffer(1 << 20), C.create_string_buffer(1 << 16)
    obj, mmf = C.cast(obj_buf, P), C.cast(mmf_buf, P)
    fn("??0%s@@QEAA@XZ" % cls, P, P)(obj)
    if src:
        fn("??0MmfStream@io@@QEAA@XZ", P, P)(mmf)
        if not fn("?Open@MmfStream@io@@QEAA_NPEBDW4Mode@Stream@2@I@Z", C.c_bool,
                  P, C.c_char_p, C.c_int, C.c_uint)(mmf, src.encode(), READ, 0):
            sys.exit("cannot open " + src)
        if not fn("?load@%s@@UEAA_NAEAVMmfStream@io@@@Z" % cls, C.c_bool, P, P)(obj, mmf):
            sys.exit("not a valid %s file: %s" % (argv[1], src))
    ok = fn("?save@%s@@QEAA_NPEBD@Z" % cls, C.c_bool, P, C.c_char_p)(obj, out.encode())
    print("saved" if ok else "save failed", out, os.path.getsize(out) if ok else "", flush=True)
    os._exit(0 if ok else 1)  # skip ED's global destructors


if __name__ == "__main__":
    main(sys.argv[1:])
