-- Small helpers for building HUD / MFI pages (ceStringPoly text, ceMeshPoly lines, grouping).
-- Coordinates: pages are written with the display centre = 0,0 and the edges at about +-1.
-- Positions are in the indicator's scale units: metres for MFIs, milliradians for the collimator HUD after
-- SetScale(MILLYRADIANS). They are multiplied by UNIT (set it in the page file before dofile'ing this one).
-- Font sizes (stringdefs) and line widths are NOT affected by SetScale: they stay in base units (metres /
-- radians), as in the Community A-4E-C HUD (font height 0.0058 under MILLYRADIANS). They are multiplied by
-- SIZE_UNIT, which defaults to UNIT (right for metres); the HUD sets SIZE_UNIT = UNIT / 1000.
-- COLLIMATED = true (HUD only): every drawn element gets collimated = true and additive_alpha = true, as in the
-- Community A-4E-C and the stock F/A-18C HUD. Without it DCS draws the symbols flat on the combiner plane instead
-- of projecting them to infinity, and milliradian positions no longer line up with the font / line sizes.
-- The group nodes (ceSimple) are collimated too: the A-4E-C collimates its ceSimple origin and the F/A-18C sets a
-- page-wide collimated = true that its helpers apply to every element. A non-collimated parent leaves its children
-- hanging off a node that sits flat on the combiner.
UNIT = UNIT or 1
SIZE_UNIT = SIZE_UNIT or UNIT
COLLIMATED = COLLIMATED or false
local function u(v) return v * UNIT end
local function su(v) return v * SIZE_UNIT end
local function finish(e)
	if COLLIMATED then
		e.collimated = true
		e.additive_alpha = true
	end
	e.use_mipfilter = true
	Add(e)
	return e
end
local function add_node(g)          -- ceSimple group node
	if COLLIMATED then g.collimated = true end
	Add(g)
end

function group(name, param, lo, hi, parent)
	local g = CreateElement "ceSimple"
	g.name = name
	g.parent_element = parent
	if param then
		g.element_params = { param }
		g.controllers = { { "parameter_in_range", 0, lo, hi } }
	end
	add_node(g)
	return name
end

-- Static group whose children are drawn relative to (x, y).
function offset_group(name, parent, x, y)
	local g = CreateElement "ceSimple"
	g.name = name
	g.parent_element = parent
	g.init_pos = { u(x), u(y), 0 }
	add_node(g)
	return name
end

-- Group shown while vis_param is about 1 and moved by x_param / y_param times scale (page units).
-- The move controllers work in base units (metres / radians), like font sizes, NOT in SetScale units: on the
-- HUD (MILLYRADIANS) a gain of UNIT moved a symbol 130 rad per page unit, i.e. off the glass. So the gain is
-- SIZE_UNIT (= UNIT on the MFIs, UNIT / 1000 on the HUD).
function moving_group(name, parent, vis_param, x_param, y_param, scale)
	local g = CreateElement "ceSimple"
	g.name = name
	g.parent_element = parent
	g.element_params = { vis_param, x_param, y_param }
	g.controllers = { { "parameter_in_range", 0, 0.5, 1.5 },
	                  { "move_left_right_using_parameter", 1, SIZE_UNIT * (scale or 1) },
	                  { "move_up_down_using_parameter", 2, SIZE_UNIT * (scale or 1) } }
	add_node(g)
	return name
end

-- Circle of radius r around (cx, cy) as a closed line strip.
function circle(name, parent, cx, cy, r, material, width, n)
	n = n or 48
	local v = {}
	for k = 0, n do
		local a = 2 * math.pi * k / n
		v[#v + 1] = { cx + r * math.sin(a), cy + r * math.cos(a) }
	end
	return lines(name, parent, v, material, width)
end

function text(name, parent, x, y, fmt, param, align, size, font)
	local e = CreateElement "ceStringPoly"
	e.name = name
	e.parent_element = parent
	e.material = font
	e.init_pos = { u(x), u(y), 0 }
	e.alignment = align or "CenterCenter"
	e.stringdefs = { su(size), su(size) * 0.75, 0, 0 }
	e.formats = { fmt }
	e.element_params = { param }
	e.controllers = { { "text_using_parameter", 0, 0 } }
	return finish(e)
end

local function raw_label(name, parent, x, y, value, align, size, font, param, lo, hi)
	local e = CreateElement "ceStringPoly"
	e.name = name
	e.parent_element = parent
	e.material = font
	e.init_pos = { u(x), u(y), 0 }
	e.alignment = align or "CenterCenter"
	e.stringdefs = { su(size), su(size) * 0.75, 0, 0 }
	e.value = value
	if param then
		e.element_params = { param }
		e.controllers = { { "parameter_in_range", 0, lo, hi } }
	end
	return finish(e)
end

-- Cockpit language (lang_ru.lua): a label listed there is built twice, each under a language group switched by
-- COCKPIT_LANG_EN (0 = Russian, the default, 1 = English). The groups add no offset, so positions are unchanged.
if LANG_RU == nil and LockOn_Options and LockOn_Options.script_path then
	pcall(dofile, LockOn_Options.script_path .. "lang_ru.lua")
end
LANG_RU = LANG_RU or {}
local lang_groups = {}
local function lang_group(parent, ru)
	local key = tostring(parent or "top") .. (ru and "_lang_ru" or "_lang_en")
	if not lang_groups[key] then
		if ru then group(key, "COCKPIT_LANG_EN", -0.5, 0.5, parent) else group(key, "COCKPIT_LANG_EN", 0.5, 1.5, parent) end
		lang_groups[key] = key
	end
	return key
end

-- Label with explicit English and Russian text (for words whose translation depends on the place).
function tlabel(name, parent, x, y, en, ru, align, size, font, param, lo, hi)
	if not ru or ru == en then return raw_label(name, parent, x, y, en, align, size, font, param, lo, hi) end
	raw_label(name, lang_group(parent, false), x, y, en, align, size, font, param, lo, hi)
	return raw_label(name .. "_ru", lang_group(parent, true), x, y, ru, align, size, font, param, lo, hi)
end

function label(name, parent, x, y, value, align, size, font, param, lo, hi)
	return tlabel(name, parent, x, y, value, LANG_RU[value], align, size, font, param, lo, hi)
end

-- Filled rectangle (two triangles), e.g. a display background.
function fill_rect(name, parent, x0, y0, x1, y1, material)
	local e = CreateElement "ceMeshPoly"
	e.name = name
	e.parent_element = parent
	e.primitivetype = "triangles"
	e.material = material
	e.vertices = { { u(x0), u(y0) }, { u(x0), u(y1) }, { u(x1), u(y1) }, { u(x1), u(y0) } }
	e.indices = { 0, 1, 2, 0, 2, 3 }
	return finish(e)
end

function lines(name, parent, verts, material, width)
	local e = CreateElement "ceMeshPoly"
	e.name = name
	e.parent_element = parent
	e.primitivetype = "lines"
	e.material = material
	local sv = {}
	for i, v in ipairs(verts) do sv[i] = { u(v[1]), u(v[2]) } end
	e.vertices = sv
	local idx = {}
	for i = 0, #verts - 2 do idx[#idx + 1] = i; idx[#idx + 1] = i + 1 end
	e.indices = idx
	e.width = su(width or 0.004)
	return finish(e)
end
