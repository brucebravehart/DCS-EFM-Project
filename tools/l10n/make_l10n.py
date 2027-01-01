"""Russian texts of the Su-57: key bindings, cockpit tooltips and hints, options page, mission editor, menus (roadmap AC-5).
Reads tools/l10n/ru.txt, writes SU57/l10n/ru/LC_MESSAGES/messages.mo, the place where the stock modules (C-101, AJS37 ...)
keep theirs. Fails if a name in the mod has no translation, or a translation no longer matches a name.
Usage: python tools/l10n/make_l10n.py [--check]
"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ru.txt")
OUT = os.path.join(paths.MOD, "l10n", "ru", "LC_MESSAGES", "messages.mo")
# names that stay as they are: type designations, and the author's name
SAME = {"Su-57", "Robert", "AM", "HE-T", "HE-T / AP-T", "S-70 Okhotnik", "R-862 V/UHF",
        "Show controls indicator"}      # DCS's own name: common_bindings.lua compares it with DCS's translation


def used():
    files = [os.path.join(paths.MOD, *p) for p in (("Cockpit", "Scripts", "clickabledata.lua"), ("entry.lua",), ("SU57.lua",))]
    for d in (("Input",), ("Options",), ("Missions",), ("Cockpit", "Scripts", "Systems")):
        for root, _, names in os.walk(os.path.join(paths.MOD, *d)):
            files += [os.path.join(root, n) for n in names if n.endswith(".lua")]
    txt = "\n".join(open(f, encoding="utf-8").read() for f in files)
    return {m[1] for m in re.findall(r"""(?:_|\btr)\((['"])(.+?)\1\)""", txt)} - SAME


def table():
    out = {}
    for ln in open(SRC, encoding="utf-8"):
        ln = ln.strip()
        if not ln or ln.startswith("#"): continue
        # a name may itself hold " = " ("... (centre = none)"): split before the first Cyrillic or last separator
        en, ru = ln.rsplit(" = ", 1)
        out[en] = ru
    return out


def mo(cat):
    """GNU gettext binary catalogue: keys sorted, header entry first."""
    cat = {"": "Content-Type: text/plain; charset=UTF-8\nLanguage: ru\n", **cat}
    ks = sorted(cat, key=lambda k: k.encode()); ids = strs = b""; off = []
    for k in ks:
        a, b = k.encode(), cat[k].encode()
        off.append((len(a), len(ids), len(b), len(strs))); ids += a + b"\0"; strs += b + b"\0"
    n = len(ks); start = 28 + 16 * n
    head = struct.pack("<7I", 0x950412DE, 0, n, 28, 28 + 8 * n, 0, 0)
    o = b"".join(struct.pack("<2I", la, start + oa) for la, oa, _, _ in off)
    t = b"".join(struct.pack("<2I", lb, start + len(ids) + ob) for _, _, lb, ob in off)
    return head + o + t + ids + strs


def main():
    cat, names = table(), used()
    missing, stale = sorted(names - set(cat)), sorted(set(cat) - names)
    for m in missing: print("no translation:", m)
    for s in stale: print("not used any more:", s)
    data = mo(cat)
    if "--check" in sys.argv:
        if not os.path.isfile(OUT) or open(OUT, "rb").read() != data: missing.append("x"); print("messages.mo is out of date: run make_l10n.py")
    else:
        os.makedirs(os.path.dirname(OUT), exist_ok=True); open(OUT, "wb").write(data); print("wrote", OUT, len(cat), "names")
    print("l10n:", "FAIL" if missing or stale else "PASS")
    return 1 if missing or stale else 0


if __name__ == "__main__":
    sys.exit(main())
