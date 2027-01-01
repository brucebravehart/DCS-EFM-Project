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
-- Parameters and controllers of an element. With DIM_PARAM set (HUD) every element also takes its opacity from that parameter.
-- Always go through here and never read e.element_params / e.controllers back: DCS returns something else than the table
-- that was written (0.18.0: "table expected, got string" stopped the whole HUD page).
DIM_PARAM = DIM_PARAM or false
function bind(e, params, controllers)
	local ps, cs = {}, {}                                -- copies: callers may share their tables
	for i, v in ipairs(params or {}) do ps[i] = v end
	for i, v in ipairs(controllers or {}) do cs[i] = v end
	if DIM_PARAM then ps[#ps + 1] = DIM_PARAM; cs[#cs + 1] = { "opacity_using_parameter", #ps - 1, 1 } end
	if #ps > 0 then e.element_params = ps; e.controllers = cs end
	return e
end
-- DCS draws a node with everything below it before the next node of the same parent, whatever the order of creation.
-- top[parent] = the last thing added under it: a group can only take more elements without ending up under others while
-- it is still that last thing (see lang_group).
local top = {}
local function finish(e, name, parent, params, controllers)
	bind(e, params, controllers)
	top[parent or "top"] = name
	if COLLIMATED then
		e.collimated = true
		e.additive_alpha = true
	end
	e.use_mipfilter = true
	Add(e)
	return e
end
-- For opaque screens, at the end of the page: a black sheet over the whole screen, its opacity = param (0 = full
-- brightness). It darkens everything evenly, so dark text on a lit key stays readable.
function dim_sheet(name, parent, w, h, param)
	bind(fill_rect(name, parent, -w, -h, w, h, "SU57_BG"), { param }, { { "opacity_using_parameter", 0, 1 } })
end
local function add_node(g, name, parent)          -- ceSimple group node
	top[parent or "top"] = name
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
	add_node(g, name, parent)
	return name
end

-- Static group whose children are drawn relative to (x, y).
function offset_group(name, parent, x, y)
	local g = CreateElement "ceSimple"
	g.name = name
	g.parent_element = parent
	g.init_pos = { u(x), u(y), 0 }
	add_node(g, name, parent)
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
	add_node(g, name, parent)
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
	e.stringdefs = { su(size), su(size) * 0.75, -su(size) * 0.13, 0 }   -- third: letter spacing (tightened)
	e.formats = { fmt }
	return finish(e, name, parent, { param }, { { "text_using_parameter", 0, 0 } })
end

local function raw_label(name, parent, x, y, value, align, size, font, param, lo, hi)
	local e = CreateElement "ceStringPoly"
	e.name = name
	e.parent_element = parent
	e.material = font
	e.init_pos = { u(x), u(y), 0 }
	e.alignment = align or "CenterCenter"
	e.stringdefs = { su(size), su(size) * 0.75, -su(size) * 0.13, 0 }   -- third: letter spacing (tightened)
	e.value = value
	return finish(e, name, parent, param and { param }, param and { { "parameter_in_range", 0, lo, hi } })
end

-- Cockpit language (lang_ru.lua): a label listed there is built twice, each under a language group switched by
-- COCKPIT_LANG_EN (0 = Russian, the default, 1 = English). The groups add no offset, so positions are unchanged. A pair of
-- groups is reused only while nothing else was added under the parent, or later panels would cover the labels.
if LANG_RU == nil and LockOn_Options and LockOn_Options.script_path then
	pcall(dofile, LockOn_Options.script_path .. "lang_ru.lua")
end
LANG_RU = LANG_RU or {}
local lang_groups = {}
local function lang_group(parent, ru)
	local at = parent or "top"
	local lg = lang_groups[at]
	if not lg or top[at] ~= lg.ru then
		local n = (lg and lg.n or 0) + 1
		local base = tostring(at) .. "_lang" .. n
		lg = { n = n, en = base .. "_en", ru = base .. "_ru" }
		lang_groups[at] = lg
		group(lg.en, "COCKPIT_LANG_EN", 0.5, 1.5, parent)
		group(lg.ru, "COCKPIT_LANG_EN", -0.5, 0.5, parent)
	end
	return ru and lg.ru or lg.en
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
	return finish(e, name, parent)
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
	e.width = su(width or LINE_W or 0.004)          -- LINE_W: thicker lines of a page (the HUD)
	return finish(e, name, parent)
end

-- Textured rectangle centred on (x, y), w x h page units; uv = { material, u0, v0, u1, v1 } (MFI/sprites.lua).
function sprite(name, parent, x, y, w, h, uv)
	local e = CreateElement "ceTexPoly"
	e.name = name
	e.parent_element = parent
	e.material = uv[1]
	e.init_pos = { u(x), u(y), 0 }
	local a, b = u(w) / 2, u(h) / 2
	e.vertices = { { -a, b }, { a, b }, { a, -b }, { -a, -b } }
	e.tex_coords = { { uv[2], uv[3] }, { uv[4], uv[3] }, { uv[4], uv[5] }, { uv[2], uv[5] } }
	e.indices = { 0, 1, 2, 0, 2, 3 }
	return finish(e, name, parent)
end

-- Picture stretched in 9 parts so that its corners keep their shape (panels, keys, value fields; SPRITES of make_display_art.ui_art).
-- kind -> picture size (px), corner (px): side, top, bottom; corner on the page: side, top, bottom
local PANEL = { panel = { 256, 256, 24, 24, 24, 0.030, 0.030, 0.030 }, panelh = { 256, 256, 24, 76, 24, 0.030, 0.095, 0.030 } }
for _, k in ipairs({ "key", "keyon", "field", "alert", "caution" }) do PANEL[k] = { 128, 64, 16, 16, 16, 0.020, 0.020, 0.020 } end
function panel(name, parent, x0, y0, x1, y1, kind, prm, lo, hi)
	local d, uv = PANEL[kind or "panel"], SPRITES[kind or "panel"]
	local e = CreateElement "ceTexPoly"
	e.name = name
	e.parent_element = parent
	e.material = uv[1]
	local X, Y = { x0, x0 + d[6], x1 - d[6], x1 }, { y1, y1 - d[7], y0 + d[8], y0 }
	local U, V = { 0, d[3] / d[1], 1 - d[3] / d[1], 1 }, { 0, d[4] / d[2], 1 - d[5] / d[2], 1 }
	local v, t, idx = {}, {}, {}
	for j = 1, 4 do for i = 1, 4 do
		v[#v + 1] = { u(X[i]), u(Y[j]) }
		t[#t + 1] = { uv[2] + (uv[4] - uv[2]) * U[i], uv[3] + (uv[5] - uv[3]) * V[j] }
	end end
	for j = 0, 2 do for i = 0, 2 do
		local a = j * 4 + i
		for _, k in ipairs({ a, a + 1, a + 5, a, a + 5, a + 4 }) do idx[#idx + 1] = k end
	end end
	e.vertices = v; e.tex_coords = t; e.indices = idx
	return finish(e, name, parent, prm and { prm }, prm and { { "parameter_in_range", 0, lo, hi } })
end

-- Filled convex polygon.
function fill_poly(name, parent, verts, material)
	local e = CreateElement "ceMeshPoly"
	e.name = name
	e.parent_element = parent
	e.primitivetype = "triangles"
	e.material = material
	local area = 0                                    -- always clockwise, as fill_rect: the back of a triangle may not be drawn
	for i, q in ipairs(verts) do local r = verts[i % #verts + 1]; area = area + q[1] * r[2] - r[1] * q[2] end
	if area > 0 then local w = {}; for i = #verts, 1, -1 do w[#w + 1] = verts[i] end; verts = w end
	local v, idx = {}, {}
	for i, q in ipairs(verts) do
		v[i] = { u(q[1]), u(q[2]) }
		if i > 2 then idx[#idx + 1] = 0; idx[#idx + 1] = i - 2; idx[#idx + 1] = i - 1 end
	end
	e.vertices = v; e.indices = idx
	return finish(e, name, parent)
end

-- Filled circle.
function disc(name, parent, x, y, r, material)
	local v = {}
	for k = 0, 23 do v[k + 1] = { x + r * math.sin(2 * math.pi * k / 24), y + r * math.cos(2 * math.pi * k / 24) } end
	return fill_poly(name, parent, v, material)
end

-- Rectangle outline.
function frame(name, parent, x0, y0, x1, y1, material, width)
	local v = { { x0, y0 }, { x0, y1 }, { x1, y1 }, { x1, y0 }, { x0, y0 } }
	return lines(name, parent, v, material, width)
end
