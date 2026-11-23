"""Builds SU57_autotest.miz: one player Su-57, air start, from an existing mission used as a template.

usage: python make_mission.py <template.miz> <out.miz> [alt_m] [speed_kmh]
The template only supplies the boilerplate (options, warehouses, coalitions, weather). Every aircraft
group is removed except the first plane group, which becomes the player Su-57.
Needs: pip install lupa
"""
import sys, zipfile
from lupa.luajit21 import LuaRuntime

template, out = sys.argv[1], sys.argv[2]
alt = float(sys.argv[3]) if len(sys.argv) > 3 else 5000.0
speed = float(sys.argv[4]) if len(sys.argv) > 4 else 700.0

zin = zipfile.ZipFile(template)
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute(zin.read("mission").decode("utf-8"))

edit = lua.eval(r'''function(alt, speed)
  local player
  for side, c in pairs(mission.coalition) do
    for _, country in ipairs(c.country or {}) do
      for _, cat in ipairs({"plane", "helicopter", "vehicle", "ship", "static"}) do
        local grp = country[cat]
        if grp and grp.group then
          local keep = {}
          for _, g in ipairs(grp.group) do
            if cat == "plane" and not player then player = g; keep[1] = g end
          end
          grp.group = keep
          if #keep == 0 then country[cat] = nil end
        end
      end
    end
  end
  assert(player, "template has no plane group")
  local u = player.units[1]
  player.units = { u }
  player.name = "SU57_TEST"; u.name = "SU57_TEST-1"
  u.type = "Su-57"; u.skill = "Player"; u.alt = alt; u.alt_type = "BARO"; u.speed = speed
  u.livery_id = nil; u.AddPropAircraft = {}; u.datalinks = nil; u.Radio = nil; u.callsign = nil
  u.payload = { pylons = {}, fuel = 7000, flare = 96, chaff = 96, gun = 100 }
  player.task = "CAP"; player.uncontrolled = false
  local p1 = player.route.points[1]
  p1.alt = alt; p1.alt_type = "BARO"; p1.speed = speed; p1.type = "Turning Point"; p1.action = "Turning Point"
  p1.task = { id = "ComboTask", params = { tasks = {} } }
  local p2 = player.route.points[2] or {}
  for k, v in pairs(p1) do if p2[k] == nil then p2[k] = v end end
  p2.alt = alt; p2.x = p1.x + 100000; p2.y = p1.y; p2.speed = speed
  p2.task = { id = "ComboTask", params = { tasks = {} } }
  player.route.points = { p1, p2 }
  player.x = p1.x; player.y = p1.y; u.x = p1.x; u.y = p1.y; u.heading = 1.5708
  mission.requiredModules = {}
  mission.trig = { actions = {}, events = {}, custom = {}, func = {}, flag = {}, conditions = {}, customStartup = {}, funcStartup = {} }
  mission.trigrules = {}
end''')
edit(alt, speed / 3.6)

serialize = lua.eval(r'''function(name, root)
  local out = {}
  local function key(k)
    if type(k) == "number" then return "[" .. k .. "]" end
    return string.format("[%q]", k)
  end
  local function val(v, ind)
    local t = type(v)
    if t == "table" then
      out[#out+1] = "\n" .. ind .. "{\n"
      local keys = {}
      for k in pairs(v) do keys[#keys+1] = k end
      table.sort(keys, function(a, b)
        if type(a) == type(b) then return a < b end
        return type(a) == "number" end)
      for _, k in ipairs(keys) do
        out[#out+1] = ind .. "\t" .. key(k) .. " = "
        val(v[k], ind .. "\t")
        out[#out+1] = ",\n"
      end
      out[#out+1] = ind .. "}"
    elseif t == "string" then out[#out+1] = string.format("%q", v)
    elseif t == "number" then out[#out+1] = string.format("%.17g", v)
    else out[#out+1] = tostring(v) end
  end
  out[#out+1] = name .. " = "
  val(root, "")
  out[#out+1] = "\n"
  return table.concat(out)
end''')
mission_src = serialize("mission", lua.eval("mission"))

with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
    zout.writestr("mission", mission_src)
    for item in zin.infolist():
        if item.filename != "mission":
            zout.writestr(item, zin.read(item.filename))
print("wrote", out)
