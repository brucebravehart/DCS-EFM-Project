-- Controls indicator page: stick box with a moving cross (FM_STICK_ROLL / FM_STICK_PITCH, -1..1) and a throttle
-- bar (FM_THROTTLE, 0..1; afterburner above 0.8) and a rudder bar under the box (FM_PEDAL, -1..1). Values are
-- exported by the EFM (SU57_EFM/src/EFM.cpp).
-- Screen-space units: the screen height is -1..1 (as in the Community A-4E-C ControlsIndicator_page.lua).
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
SetCustomScale(1.0)

local RED    = MakeMaterial("arcade.tga", { 255, 0, 0, 255 })
local FAINT  = MakeMaterial("arcade.tga", { 255, 0, 0, 64 })
local YELLOW = MakeMaterial("arcade.tga", { 255, 255, 0, 255 })
local BACK   = MakeMaterial("arcade.tga", { 128, 0, 0, 96 })

local aspect = LockOn_Options.screen.aspect
local S      = 0.15                               -- half size of the stick box
local W      = 0.006                              -- line width
local TX     = S + 0.06                           -- throttle bar x, right of the stick box
local CX, CY = -aspect + S + 0.08, -1 + S + 0.08   -- box centre, lower left of the screen

local function add(e, parent)
	e.screenspace    = ScreenType.SCREENSPACE_TRUE
	e.use_mipfilter  = true
	e.parent_element = parent
	Add(e)
	return e
end

local function mesh(name, verts, idx, material, prim, parent)
	local e = CreateElement "ceMeshPoly"
	e.name = name; e.vertices = verts; e.indices = idx; e.material = material
	e.primitivetype = prim or "triangles"
	return add(e, parent)
end

local function quad(x0, y0, x1, y1) return { { x0, y0 }, { x0, y1 }, { x1, y1 }, { x1, y0 } } end

local root = CreateElement "ceSimple"
root.name = "ci_root"; root.init_pos = { CX, CY }
-- hidden until toggled (RCtrl+Enter -> Systems/hud.lua sets SHOW_CONTROLS), as in the Community A-4E-C
root.element_params = { "SHOW_CONTROLS" }
root.controllers = { { "parameter_in_range", 0, 0.5, 1.5 } }
add(root)

mesh("ci_back", quad(-S - 0.02, -S - 0.08, TX + 0.05, S + 0.02), default_box_indices, BACK, nil, "ci_root")
mesh("ci_box", quad(-S, -S, S, S), { 0, 1, 1, 2, 2, 3, 3, 0 }, RED, "lines", "ci_root").width = W
mesh("ci_axes", { { -S, 0 }, { S, 0 }, { 0, -S }, { 0, S } }, { 0, 1, 2, 3 }, FAINT, "lines", "ci_root").width = W

-- stick cross: moved by roll (right) and pitch (pull = down on the screen, as in the A-4E-C indicator)
local stick = CreateElement "ceSimple"
stick.name = "ci_stick"
stick.element_params = { "FM_STICK_ROLL", "FM_STICK_PITCH" }
stick.controllers = { { "move_left_right_using_parameter", 0, S }, { "move_up_down_using_parameter", 1, -S } }
add(stick, "ci_root")
local c = 0.03
mesh("ci_cross", { { -c, 0 }, { c, 0 }, { 0, -c }, { 0, c } }, { 0, 1, 2, 3 }, YELLOW, "lines", "ci_stick").width = 2 * W

-- throttle: frame, afterburner mark at 0.8, bar scaled by FM_THROTTLE
mesh("ci_thr_frame", quad(TX, -S, TX + 0.03, S), { 0, 1, 1, 2, 2, 3, 3, 0 }, RED, "lines", "ci_root").width = W
local ab = -S + 2 * S * 0.8
mesh("ci_thr_ab", { { TX - 0.01, ab }, { TX + 0.04, ab } }, { 0, 1 }, FAINT, "lines", "ci_root").width = W
local thr = CreateElement "ceSimple"
thr.name = "ci_thr"; thr.init_pos = { 0, -S }
add(thr, "ci_root")
-- a short marker that slides up the frame with the throttle
local mark = mesh("ci_thr_mark", quad(TX, -0.006, TX + 0.03, 0.006), default_box_indices, YELLOW, nil, "ci_thr")
mark.element_params = { "FM_THROTTLE" }
mark.controllers = { { "move_up_down_using_parameter", 0, 2 * S } }

-- rudder: frame under the stick box, marker moved by FM_PEDAL (right pedal = right)
local RY = -S - 0.05
mesh("ci_rud_frame", quad(-S, RY - 0.015, S, RY + 0.015), { 0, 1, 1, 2, 2, 3, 3, 0 }, RED, "lines", "ci_root").width = W
mesh("ci_rud_centre", { { 0, RY - 0.025 }, { 0, RY + 0.025 } }, { 0, 1 }, FAINT, "lines", "ci_root").width = W
local rud = mesh("ci_rud_mark", quad(-0.006, RY - 0.015, 0.006, RY + 0.015), default_box_indices, YELLOW, nil, "ci_root")
rud.element_params = { "FM_PEDAL" }
rud.controllers = { { "move_left_right_using_parameter", 0, S } }
