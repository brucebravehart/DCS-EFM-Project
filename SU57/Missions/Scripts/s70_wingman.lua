-- Orders for an S-70 Okhotnik flying with a player (roadmap AV-20): radio menu (\), F10 Other, "S-70 Okhotnik".
-- In your own mission: place an S-70 on the player's side, then add a trigger "MISSION START" with the action "DO SCRIPT FILE" and
-- this file. It uses only DCS's public mission scripting functions. The S-70 is unarmed: it looks, reports and marks the map.
local TYPE, SPEED, HEIGHT, REPORT_EVERY = "S-70", 230, 7000, 15         -- m/s, m, s
local SCOUT = { 30000, 60000 }                                          -- distances of the "scout ahead" orders (m)
local mark_id = 57000
local pilots = {}                                                       -- [player group id] = { group, calls, known, marks }

local function alive(u) return u and u:isExist() and u:getLife() > 1 end
local function heading(u) local p = u:getPosition().x; return math.atan2(p.z, p.x) end
local function dist(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) end

local function leader(gid)
	local g = pilots[gid] and pilots[gid].group
	if not (g and g:isExist()) then return nil end
	for _, u in ipairs(g:getUnits()) do if alive(u) and u:getPlayerName() then return u end end
end

-- the nearest S-70 of the pilot's side
local function drone(u)
	local best, far
	for _, g in ipairs(coalition.getGroups(u:getCoalition(), Group.Category.AIRPLANE)) do
		local d = g:isExist() and g:getUnit(1)
		if d and alive(d) and d:getTypeName() == TYPE then
			local r = dist(d:getPoint(), u:getPoint())
			if not far or r < far then best, far = d, r end
		end
	end
	return best
end

local function say(gid, text, secs) trigger.action.outTextForGroup(gid, "S-70: " .. text, secs or 12) end

local function setup(d)
	local c = d:getGroup():getController()
	c:setOption(AI.Option.Air.id.ROE, AI.Option.Air.val.ROE.WEAPON_HOLD)
	c:setOption(AI.Option.Air.id.REACTION_ON_THREAT, AI.Option.Air.val.REACTION_ON_THREAT.EVADE_FIRE)
	c:setCommand({ id = "EPLRS", params = { value = true, groupId = d:getGroup():getID() } })
end

local function order(gid, make)
	local u = leader(gid)
	if not u then return end
	local d = drone(u)
	if not d then say(gid, "no contact with the aircraft."); return end
	local task, text = make(u, d)
	if task then setup(d); d:getGroup():getController():setTask(task) end
	say(gid, text)
end

local function orbit(p, height) return { id = "Orbit", params = { pattern = "Circle", point = { x = p.x, y = p.z }, speed = SPEED * 0.8, altitude = height or HEIGHT } } end

local function join(gid)
	order(gid, function(u) return { id = "Follow", params = { groupId = u:getGroup():getID(), pos = { x = -300, y = 50, z = 300 }, lastWptIndexFlag = false } },
		"joining on your right. My top speed is about 1000 km/h." end)
end

local function scout(gid, range)
	order(gid, function(u)
		local h, p = heading(u), u:getPoint()
		return orbit({ x = p.x + range * math.cos(h), z = p.z + range * math.sin(h) }), string.format("scouting %d km ahead of you.", range / 1000)
	end)
end

local function hold(gid) order(gid, function(_, d) local p = d:getPoint(); return orbit(p, math.max(p.y, 1500)), "holding here." end) end

-- a map marker whose text is "S70" sends it anywhere (F10 map, "Mark label")
local function to_marker(gid)
	order(gid, function(u)
		local last
		for _, m in pairs(world.getMarkPanels() or {}) do
			local t = string.upper(m.text or "")
			if (t:match("^%s*S%-?70%s*$")) and (not m.coalition or m.coalition == -1 or m.coalition == u:getCoalition()) and (not last or m.idx > last.idx) then last = m end
		end
		if not last then return nil, 'no marker found. Put a mark label with the text "S70" on the F10 map.' end
		return orbit(last.pos), "flying to your marker."
	end)
end

local function home(gid)
	order(gid, function(u, d)
		local best, far
		for _, b in ipairs(coalition.getAirbases(u:getCoalition())) do
			if b:getDesc().category == Airbase.Category.AIRDROME then
				local r = dist(b:getPoint(), d:getPoint())
				if not far or r < far then best, far = b, r end
			end
		end
		if not best then return nil, "no friendly airfield." end
		local p, q = d:getPoint(), best:getPoint()
		return { id = "Mission", params = { airborne = true, route = { points = {
			{ type = "Turning Point", action = "Turning Point", x = p.x, y = p.z, alt = math.max(p.y, 2000), alt_type = "BARO", speed = SPEED, speed_locked = true, task = { id = "ComboTask", params = { tasks = {} } } },
			{ type = "Land", action = "Landing", x = q.x, y = q.z, alt = q.y, alt_type = "BARO", speed = 75, speed_locked = true, airdromeId = best:getID(), task = { id = "ComboTask", params = { tasks = {} } } },
		} } } }, "returning to " .. best:getName() .. "."
	end)
end

local function radar(gid, on)
	order(gid, function(_, d)
		local o = AI.Option.Air
		d:getGroup():getController():setOption(o.id.RADAR_USING, on and o.val.RADAR_USING.FOR_CONTINUOUS_SEARCH or o.val.RADAR_USING.NEVER)
		return nil, on and "radar on." or "radar off, cameras only."
	end)
end

-- what the S-70 sees now: list of { id, name, x, z, y, air }
local function contacts(d)
	local out, seen = {}, {}
	for _, c in pairs(d:getGroup():getController():getDetectedTargets() or {}) do
		local o = c.object
		if o and o:isExist() and Object.getCategory(o) == Object.Category.UNIT and o:getCoalition() ~= d:getCoalition() and o:getCoalition() ~= 0 and not seen[o:getID()] then
			seen[o:getID()] = true
			local p, cat = o:getPoint(), o:getDesc().category
			out[#out + 1] = { id = o:getID(), name = c.type and o:getTypeName() or "unknown", x = p.x, y = p.y, z = p.z,
				air = cat == Unit.Category.AIRPLANE or cat == Unit.Category.HELICOPTER }
		end
	end
	return out
end

local function line(c, from)
	local b = math.deg(math.atan2(c.z - from.z, c.x - from.x)) % 360
	return string.format("%s  %03d deg  %d km%s", c.name, math.floor(b + 0.5) % 360, math.floor(dist(c, from) / 1000 + 0.5), c.air and string.format("  %d m", math.floor(c.y / 100 + 0.5) * 100) or "  ground")
end

local function clear_marks(gid)
	for _, id in ipairs(pilots[gid].marks) do trigger.action.removeMark(id) end
	pilots[gid].marks = {}
end

local function report(gid)
	local u = leader(gid)
	local d = u and drone(u)
	if not d then if u then say(gid, "no contact with the aircraft.") end return end
	local list, from = contacts(d), u:getPoint()
	table.sort(list, function(a, b) return dist(a, from) < dist(b, from) end)
	clear_marks(gid)
	if #list == 0 then say(gid, "no contacts."); return end
	local t = { #list .. " contacts, from your position:" }
	for i, c in ipairs(list) do
		pilots[gid].known[c.id] = true
		if i <= 10 then
			t[#t + 1] = line(c, from); mark_id = mark_id + 1
			trigger.action.markToGroup(mark_id, "S-70: " .. c.name, { x = c.x, y = c.y, z = c.z }, gid, true)
			pilots[gid].marks[#pilots[gid].marks + 1] = mark_id
		end
	end
	say(gid, table.concat(t, "\n"), 30)
end

local function calls(gid, on) pilots[gid].calls = on; say(gid, on and "I will call new contacts." or "I will report only when asked.") end

local function menu(g)
	local gid = g:getID(); pilots[gid] = { group = g, calls = true, known = {}, marks = {} }
	local M = missionCommands; local root = M.addSubMenuForGroup(gid, "S-70 Okhotnik")
	M.addCommandForGroup(gid, "Join me", root, join, gid)
	for _, r in ipairs(SCOUT) do M.addCommandForGroup(gid, string.format("Scout %d km ahead", r / 1000), root, function() scout(gid, r) end) end
	M.addCommandForGroup(gid, "Hold here", root, hold, gid)
	M.addCommandForGroup(gid, 'Go to my map marker "S70"', root, to_marker, gid)
	M.addCommandForGroup(gid, "Report contacts", root, report, gid)
	M.addCommandForGroup(gid, "Return to base", root, home, gid)
	local more = M.addSubMenuForGroup(gid, "Settings", root)
	M.addCommandForGroup(gid, "Radar on", more, function() radar(gid, true) end)
	M.addCommandForGroup(gid, "Radar off", more, function() radar(gid, false) end)
	M.addCommandForGroup(gid, "Call new contacts", more, function() calls(gid, true) end)
	M.addCommandForGroup(gid, "Report only when asked", more, function() calls(gid, false) end)
end

-- every few seconds: a menu for each new pilot who has an S-70 on their side, and new contacts
local function watch(_, now)
	for _, side in ipairs({ coalition.side.RED, coalition.side.BLUE }) do
		for _, u in ipairs(coalition.getPlayers(side)) do
			local g = alive(u) and u:getGroup()
			if g and drone(u) then
				local gid = g:getID()
				if not pilots[gid] then menu(g) end
				pilots[gid].group = g
				local p = pilots[gid]
				if p.calls then
					local new, from = {}, u:getPoint()
					for _, c in ipairs(contacts(drone(u))) do if not p.known[c.id] then p.known[c.id] = true; new[#new + 1] = line(c, from) end end
					if #new > 0 then
						local n = #new
						for i = n, 7, -1 do new[i] = nil end
						if n > 6 then new[7] = "and " .. (n - 6) .. " more" end
						say(gid, "new contact:\n" .. table.concat(new, "\n"), 15)
					end
				end
			end
		end
	end
	return now + REPORT_EVERY
end
timer.scheduleFunction(watch, nil, timer.getTime() + 2)
