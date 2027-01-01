"""Su-57 page in DCS Options > Special (roadmap PK-6, ME-5, EW-6).

    python tools/options/make_options.py      -> SU57/Options/options.dlg, optionsDb.lua, optionsData.lua

DCS reads the page through SU57/entry.lua `Options = {{ nameId = "Su-57", dir = "Options", ... }}`; the cockpit
Lua reads values with get_plugin_option_value("Su-57", key, "local") (Systems/common.lua plugin_option).
Widgets follow DCS's naming rule: <key>Checkbox / <key>ComboList / <key>Slider (+ <key>Widget showing a slider's
value), the convention the stock modules, the Community A-4E-C and the Su-35S mod all use. Layout written here,
not copied: one column, a caption, the widget and a help line per option.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths   # noqa: E402

OUT = os.path.join(paths.MOD, "Options")

# (section title, column 0 / 1, [options]); an option is: key, kind, caption, help, default, extra
# (combo items [(label, value)] or slider (min, max)). A help line must fit one column: HELP_MAX characters.
SECTIONS = [
    ("Displays", 0, [
        ("cockpitLang", "combo", "Cockpit language", "Labels on the HUD, both displays and the helmet display", 3,
         [("As set in DCS (Gameplay tab)", 3), ("Russian", 1), ("English", 2)]),
        ("units", "combo", "Units", "Speed, height and distance. Fuel stays in kg", 1,
         [("Metric (km/h, m, km)", 1), ("Imperial (kt, ft, nm)", 2)]),
        ("mapRange", "combo", "Map range at start", "The ring on the map page is half this range", 2,
         [("20 km", 1), ("40 km", 2), ("80 km", 3), ("160 km", 4)]),
        ("hmdOn", "check", "Helmet display on at start", "Speed, height and target when you look away from the HUD", True, None),
        ("autoPages", "check", "Automatic display pages", "The right display changes page with the phase of flight", True, None)]),
    ("Pilot aids", 1, [
        ("pilotHints", "check", "Cockpit hints", "Says why a control did nothing, e.g. master arm is off", True, None),
        ("assistant", "check", "Pilot assistant", "Suggests the next action on the right display", True, None),
        ("voiceWarnings", "check", "Voice warnings", "Spoken warnings: stall, g limit, fire, fuel and others", True, None),
        ("failureMessages", "check", "Failure messages", "A text message when a system fails", True, None),
        ("ejectHoldTenths", "combo", "Eject key hold time", "How long to hold the key before the seat fires", 10,
         [("0.5 s", 5), ("1 s", 10), ("2 s", 20), ("3 s", 30)])]),
    ("Countermeasures: program 1", 0, [
        ("cmSalvos", "slider", "Salvos", "Salvos for each press of the dispense button", 2, (1, 8)),
        ("cmInterval", "combo", "Interval", "Time between two salvos", 1, [("0.25 s", 1), ("0.5 s", 2), ("1 s", 3)]),
        ("cmMix", "combo", "Mix", "Cartridges in each salvo", 3,
         [("1 chaff + 1 flare", 1), ("2 chaff + 1 flare", 2), ("1 chaff + 2 flares", 3), ("2 flares", 4), ("2 chaff", 5)])]),
]
OPTIONS = [o for _, _, opts in SECTIONS for o in opts]
HELP_MAX = 60
assert all(len(o[3]) <= HELP_MAX for o in OPTIONS)

COL_X, CAP_W, WIDGET_DX, ROW, HEAD = (20, 500), 200, 210, 48, 34


def lua_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def widget(name, kind, x, y, w, h, text="", skin=None, extra=""):
    sk = f'{{ ["params"] = {{ ["name"] = "{skin}" }} }}' if skin else "nil"
    return f"""				["{name}"] = {{
					["params"] = {{
						["bounds"] = {{ ["h"] = {h}, ["w"] = {w}, ["x"] = {x}, ["y"] = {y} }},
						["enabled"] = true, ["text"] = {lua_str(text)}, ["tooltip"] = "", ["visible"] = true, ["zindex"] = 1,{extra}
					}},
					["skin"] = {sk},
					["type"] = "{kind}",
				}},
"""


def make_dlg():
    kids = [widget("nameLabel", "Static", COL_X[0], 15, 600, 24, "$SU57_TITLE", "staticOptionsTitleSkin")]
    ys = [55, 55]
    for n, (_, col, opts) in enumerate(SECTIONS):
        X0, y = COL_X[col], ys[col]; WIDGET_X = X0 + WIDGET_DX
        kids.append(widget(f"section{n}Label", "Static", X0, y, 440, 24, f"$SU57_SECTION{n}", "staticOptionsTitleSkin"))
        section(kids, opts, X0, WIDGET_X, y + HEAD); ys[col] = y + HEAD + ROW * len(opts) + 10
    return page("".join(kids))


def section(kids, opts, X0, WIDGET_X, y):
    for key, kind, cap, hlp, default, extra in opts:
        kids.append(widget(key + "Label", "Static", X0, y, CAP_W, 24, "$SU57_" + key, "staticOptionsCaptionSkin"))
        if kind == "check":
            kids.append(widget(key + "Checkbox", "CheckBox", WIDGET_X, y + 3, 40, 24, "", "checkBoxSkin_options",
                               '\n\t\t\t\t\t\t["state"] = true, ["tabOrder"] = 0,'))
        elif kind == "combo":
            kids.append(widget(key + "ComboList", "ComboList", WIDGET_X, y, 220, 24, "", "comboListSkin_options",
                               '\n\t\t\t\t\t\t["tabOrder"] = 0,'))
        else:
            lo, hi = extra
            kids.append(widget(key + "Slider", "HorzSlider", WIDGET_X, y - 2, 180, 24, "", "horzSliderSkin_options",
                               f'\n\t\t\t\t\t\t["step"] = 1, ["range"] = {{ ["max"] = {hi}, ["min"] = {lo} }}, ["tabOrder"] = 0,'))
            kids.append(widget(key + "Widget", "Static", WIDGET_X + 190, y, 50, 24, "0", "staticOptionsSliderValueSkin"))
        kids.append(widget(key + "Help", "Static", X0 + 10, y + 21, 450, 20, "$SU57_" + key + "_HELP", "staticSkin2"))
        y += ROW


def page(kids):
    return f"""-- Su-57 page in Options > Special. Generated by tools/options/make_options.py: edit that script, not this file.
dialog = {{
	["children"] = {{
		["containerPlugin"] = {{
			["children"] = {{
{kids}			}},
			["params"] = {{
				["bounds"] = {{ ["h"] = 600, ["w"] = 974, ["x"] = 0, ["y"] = 0 }},
				["enabled"] = true, ["text"] = "", ["tooltip"] = "", ["visible"] = true, ["zindex"] = 2,
			}},
			["skin"] = {{ ["params"] = {{ ["name"] = "panelSkin" }} }},
			["type"] = "Panel",
		}},
	}},
	["params"] = {{
		["bounds"] = {{ ["h"] = 851, ["w"] = 1135, ["x"] = 0, ["y"] = 0 }},
		["draggable"] = true, ["enabled"] = true, ["hasCursor"] = true, ["lockFlow"] = false, ["modal"] = false,
		["offscreen"] = false, ["resizable"] = false, ["text"] = "Su-57", ["zOrder"] = 0,
	}},
	["skin"] = {{ ["params"] = {{ ["name"] = "windowSkin" }} }},
	["type"] = "Window",
}}
"""


def make_db():
    rows = []
    for key, kind, cap, hlp, default, extra in OPTIONS:
        if kind == "check":
            rows.append(f"\t{key} = DbOption.new():setValue({'true' if default else 'false'}):checkbox(),")
        elif kind == "slider":
            rows.append(f"\t{key} = DbOption.new():setValue({default}):slider(Range({extra[0]}, {extra[1]})),")
        else:
            items = ", ".join(f"DbOption.Item(_({lua_str(l)})):Value({v})" for l, v in extra)
            rows.append(f"\t{key} = DbOption.new():setValue({default}):combo({{ {items} }}),")
    return ("-- Su-57 options database (values, defaults, widget kinds). Generated by tools/options/make_options.py.\n"
            "local DbOption = require('Options.DbOption')\nlocal Range = DbOption.Range\nlocal i18n = require('i18n')\n"
            "local _ = i18n.ptranslate\n\nreturn {\n" + "\n".join(rows) + "\n}\n")


def make_data():
    rows = ['\tSU57_TITLE = _("Su-57"),'] + [f'\tSU57_SECTION{n} = _("{t}"),' for n, (t, _, _) in enumerate(SECTIONS)]
    for key, kind, cap, hlp, *_ in OPTIONS:
        rows.append(f"\tSU57_{key} = _({lua_str(cap)}),")
        rows.append(f"\tSU57_{key}_HELP = _({lua_str(hlp)}),")
    return "-- Su-57 options page texts. Generated by tools/options/make_options.py.\ncdata = {\n" + "\n".join(rows) + "\n}\n"


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, text in (("options.dlg", make_dlg()), ("optionsDb.lua", make_db()), ("optionsData.lua", make_data())):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
            fh.write(text)
    print("written:", OUT, [o[0] for o in OPTIONS])


if __name__ == "__main__":
    main()
