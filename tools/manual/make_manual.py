"""Pilot manual (roadmap T-10): manual.md (text) + the key tables read from the input profiles, so the keys in the manual are
always the ones the mod binds. Writes SU57/Docs/Manual.md (no pictures) and "SU57/Docs/Su-57 Pilot Manual.pdf" (with the
pictures of make_images.py, printed by Microsoft Edge). Usage: python tools/manual/make_manual.py [--check]   (needs lupa, Pillow)"""
import base64, hashlib, html, io, os, re, subprocess, sys, tempfile
from lupa import LuaRuntime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(paths.MOD, "Docs", "Manual.md"); PDF = os.path.join(paths.MOD, "Docs", "Su-57 Pilot Manual.pdf"); STAMP = os.path.join(HERE, "pdf_source.sha256")
EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"


def bindings():
    """{category: [(key, name)]} of the keyboard profile's Su-57 entries, loaded as DCS loads it."""
    lua = LuaRuntime()
    lua.execute("_ = function(s) return s end; iCommandToggleMirrors = 1625; external_profile = function() return { keyCommands = {}, axisCommands = {} } end")
    d = os.path.join(paths.MOD, "Input", "Su-57", "keyboard").replace("\\", "/") + "/"
    lua.globals().folder = d
    res = lua.execute(f"return dofile([[{d}default.lua]])")
    out = {}
    for c in res.keyCommands.values():
        if not c.combos: continue
        cb = c.combos[1]; mods = list(cb.reformers.values()) if cb.reformers else []
        cat = c.category if isinstance(c.category, str) else list(c.category.values())[0]
        out.setdefault(cat, []).append(("+".join(mods + [cb.key]), c.name))
    return out


def sticks():
    """Markdown tables of the ready-made stick and throttle layouts (Input/Su-57/stick_layouts.lua)."""
    lay = LuaRuntime().execute(open(os.path.join(paths.MOD, "Input", "Su-57", "stick_layouts.lua"), encoding="utf-8").read()); out = []
    num = lambda k: (not k.startswith("JOY_BTN"), "POV" in k, int("".join(c for c in k if c.isdigit()) or 0), k)
    show = lambda k: k.replace("JOY_BTN_POV1_", "Hat ").replace("JOY_BTN", "Button ").replace("JOY_", "Axis ")
    for dev in sorted(lay.keys()):
        rows = {k: v for part in (lay[dev]["keys"], lay[dev]["axes"]) for k, v in part.items() if v}
        out += [f"### {dev}", "", "| Control | Action |", "|---|---|"] + [f"| {show(k)} | {rows[k]} |" for k in sorted(rows, key=num)] + [""]
    return "\n".join(out).rstrip()


def code(key):
    key = {"Back": "Backspace"}.get(key, key); return f"`` {key} ``" if "`" in key else f"`{key}`"


def text():
    tab = []
    for cat, rows in bindings().items():
        tab += [f"### {cat}", "", "| Key | Action |", "|---|---|"] + [f"| {code(k)} | {n} |" for k, n in rows] + [""]
    return open(os.path.join(HERE, "manual.md"), encoding="utf-8").read().replace("<!-- KEYS -->", "\n".join(tab).rstrip()).replace("<!-- STICKS -->", sticks())


CSS = """
@page { size: A4; margin: 17mm 16mm 16mm; @bottom-center { content: counter(page); font: 8.5pt Segoe UI; color: #777; } }
@page :first { margin: 0; @bottom-center { content: ""; } }
body { font: 10pt/1.45 "Segoe UI", Arial, sans-serif; color: #1c1f24; margin: 0; }
.cover { height: 297mm; width: 210mm; background: #0a0d12; color: #fff; position: relative; overflow: hidden; break-after: page; }
.cover img { position: absolute; top: 0; left: 50%; transform: translateX(-50%); height: 200mm; }
.cover div { position: absolute; left: 18mm; right: 18mm; top: 212mm; }
.cover h1 { font-size: 46pt; margin: 0; line-height: 1; } .cover p { font-size: 13pt; color: #c3cad3; margin: 4mm 0 0; }
h2 { font-size: 19pt; color: #7a1518; border-bottom: 1.5pt solid #7a1518; padding-bottom: 1.5mm; margin: 9mm 0 4mm; break-after: avoid; }
h2.new { break-before: page; margin-top: 0; } h3 { font-size: 12.5pt; margin: 6mm 0 2mm; break-after: avoid; }
p, ul, ol { margin: 0 0 3mm; } ul, ol { padding-left: 6mm; } li { margin-bottom: 1mm; }
table { border-collapse: collapse; width: 100%; margin: 0 0 4mm; } th { text-align: left; background: #ece8e0; } td, th { border-bottom: .5pt solid #cfcac0; padding: 1.1mm 2mm; vertical-align: top; }
tr, figure, table { break-inside: avoid; } .keys table { break-inside: auto; } td:first-child { font-weight: 600; } code { font: 9pt Consolas, monospace; background: #efece6; border: .5pt solid #d5d0c6; border-radius: 2pt; padding: 0 1.2mm; white-space: nowrap; }
.figs { display: flex; gap: 4mm; margin: 2mm 0 4mm; break-inside: avoid; } figure { margin: 0; flex: 1; } figure img { width: 100%; display: block; border-radius: 1.5mm; background: #000; } figcaption { font-size: 8.5pt; color: #5a5f66; margin-top: 1mm; }
.one figure { flex: 0 0 auto; margin: 0 auto; } .one img { width: auto; max-width: 100%; max-height: 92mm; }
.keys { columns: 2; column-gap: 7mm; font-size: 8.5pt; } .keys h3 { margin-top: 3mm; } .keys td, .keys th { padding: .48mm 1.2mm; } .keys code { font-size: 8pt; white-space: normal; } .keys td:first-child { width: 42%; }
.toc { columns: 2; list-style: none; padding: 0; } .toc a { color: inherit; text-decoration: none; }
"""


def picture(path, width=1500):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if "hud_" in path: im = im.crop((70, 40, 766, 680))
    im.thumbnail((width, width), Image.LANCZOS); b = io.BytesIO(); im.save(b, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def inline(s):
    parts = re.split(r"(``.+?``|`[^`]+`)", s); out = []
    for p in parts:
        if p.startswith("`") and len(p) > 2: out.append("<code>" + html.escape(p[3:-3] if p.startswith("`` ") else p[1:-1]) + "</code>"); continue
        out.append(re.sub(r"\*([^*]+)\*", r"<i>\1</i>", re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", html.escape(p, quote=False))))
    return re.sub(r"\b(R|Kh|KAB|S|FAB|RBK)-(?=\d)", "\\1\u2011", "".join(out))        # no line break inside a weapon's name


def to_html(md):
    """The few Markdown forms the manual uses: headings, paragraphs, lists, tables, pictures (neighbours stand side by side)."""
    out, toc, blocks, keys = [], [], re.split(r"\n\s*\n", md.strip()), False
    for b in blocks:
        lines = b.split("\n")
        if b.startswith("# "): continue
        if b.startswith("## "):
            t = lines[0][3:]; n = len(toc); toc.append(t)
            if keys: out.append("</div>")
            keys = "Default keys" in t or "layouts" in t
            out.append(f'<h2 id="s{n}" class="{"new" if keys else ""}">{inline(t)}</h2>' + ('<div class="keys">' if keys else ""))
        elif b.startswith("### "): out.append(f"<h3>{inline(lines[0][4:])}</h3>")
        elif b.startswith("!["):
            figs = [re.fullmatch(r"!\[(.*)\]\((.*)\)", l).groups() for l in lines]
            out.append(f'<div class="figs{" one" if len(figs) == 1 else ""}">' + "".join(f'<figure><img src="{picture(os.path.join(HERE, p))}"><figcaption>{inline(c)}</figcaption></figure>' for c, p in figs) + "</div>")
        elif b.startswith("|"):
            assert all(l.startswith("|") and l.endswith("|") for l in lines), b
            rows = [[inline(c.strip()) for c in l.strip("|").split("|")] for l in lines]; head = "".join(f"<th>{c}</th>" for c in rows[0])
            assert all(len(r) == len(rows[0]) for r in rows), b
            out.append("<table>" + (f"<thead><tr>{head}</tr></thead>" if any(rows[0]) else "") + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows[2:]) + "</table>")
        else:
            tag, items, run = None, [], []
            def flush():
                nonlocal tag, items
                if tag: out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>")
                tag, items = None, []
            for l in lines:
                m = re.match(r"(- |\d+\. )(.*)", l)
                if m: tag = "ul" if m[1] == "- " else "ol"; items.append(m[2])
                elif tag: items[-1] += " " + l.strip()
                else: run.append(l)
            if run: out.append(f"<p>{inline(' '.join(run))}</p>")
            flush()
    if keys: out.append("</div>")
    contents = '<h2 class="new">Contents</h2><ul class="toc">' + "".join(f'<li><a href="#s{i}">{html.escape(t)}</a></li>' for i, t in enumerate(toc)) + "</ul>"
    ver = re.search(r'version\s*=\s*"([\d.]+)"', open(os.path.join(paths.MOD, "entry.lua"), encoding="utf-8").read())[1]
    first = out[0]; cover = f'<div class="cover"><img src="{picture(os.path.join(paths.MOD, "Skins", "1", "ME", "base-menu-window.png"), 2200)}"><div><h1>Su-57</h1><p>Pilot manual &middot; mod version {ver}</p></div></div>'
    return f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Su-57 pilot manual</title><style>{CSS}</style></head><body>{cover}{contents}{first}{"".join(out[1:])}</body></html>'


def make_pdf(page):
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "manual.html"); tmp = os.path.join(d, "manual.pdf"); open(src, "w", encoding="utf-8").write(page)
        subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-first-run", "--disable-extensions", f"--user-data-dir={os.path.join(d, 'p')}", "--no-pdf-header-footer",
                        f"--print-to-pdf={tmp}", "file:///" + src.replace("\\", "/")], check=True, timeout=90, capture_output=True)
        data = open(tmp, "rb").read()
    assert data.startswith(b"%PDF") and len(data) > 200000; open(PDF, "wb").write(data); print("wrote", PDF, len(data) // 1024, "kB")


if __name__ == "__main__":
    t = text(); page = to_html(t); sha = hashlib.sha256(page.encode()).hexdigest(); t = re.sub(r"(!\[.*\]\(.*\)\n)+\n", "", t)
    if "--check" in sys.argv:
        ok = os.path.isfile(OUT) and open(OUT, encoding="utf-8").read() == t and os.path.isfile(PDF) and os.path.isfile(STAMP) and open(STAMP).read().strip() == sha
        print("manual:", "PASS" if ok else "FAIL (run tools/manual/make_manual.py)"); sys.exit(not ok)
    open(OUT, "w", encoding="utf-8", newline="\n").write(t); print("wrote", OUT); make_pdf(page); open(STAMP, "w").write(sha + "\n")
