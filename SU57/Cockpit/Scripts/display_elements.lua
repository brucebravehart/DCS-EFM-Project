-- Small helpers for building HUD / MFI pages (ceStringPoly text, ceMeshPoly lines, grouping).
-- Coordinates: display centre = 0,0; the edges are about +-1 (scaled by the PNT_* connectors).
-- Text and positions need tuning in DCS once the cockpit model with connectors exists.

function group(name, param, lo, hi, parent)
	local g = CreateElement "ceSimple"
	g.name = name
	g.parent_element = parent
	if param then
		g.element_params = { param }
		g.controllers = { { "parameter_in_range", 0, lo, hi } }
	end
	Add(g)
	return name
end

function text(name, parent, x, y, fmt, param, align, size, font)
	local e = CreateElement "ceStringPoly"
	e.name = name
	e.parent_element = parent
	e.material = font
	e.init_pos = { x, y, 0 }
	e.alignment = align or "CenterCenter"
	e.stringdefs = { size, size * 0.75, 0, 0 }
	e.formats = { fmt }
	e.element_params = { param }
	e.controllers = { { "text_using_parameter", 0, 0 } }
	e.use_mipfilter = true
	Add(e)
	return e
end

function label(name, parent, x, y, value, align, size, font, param, lo, hi)
	local e = CreateElement "ceStringPoly"
	e.name = name
	e.parent_element = parent
	e.material = font
	e.init_pos = { x, y, 0 }
	e.alignment = align or "CenterCenter"
	e.stringdefs = { size, size * 0.75, 0, 0 }
	e.value = value
	if param then
		e.element_params = { param }
		e.controllers = { { "parameter_in_range", 0, lo, hi } }
	end
	e.use_mipfilter = true
	Add(e)
	return e
end

function lines(name, parent, verts, material, width)
	local e = CreateElement "ceMeshPoly"
	e.name = name
	e.parent_element = parent
	e.primitivetype = "lines"
	e.material = material
	e.vertices = verts
	local idx = {}
	for i = 0, #verts - 2 do idx[#idx + 1] = i; idx[#idx + 1] = i + 1 end
	e.indices = idx
	e.width = width or 0.004
	e.use_mipfilter = true
	Add(e)
	return e
end
