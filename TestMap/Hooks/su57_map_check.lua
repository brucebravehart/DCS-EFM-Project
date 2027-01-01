-- Diagnostic for the map load test. Only reads and logs; changes nothing. Delete after the test.
local function say(s) log.write("SU57MAP", log.INFO, "CHECK " .. s) end

local function flat(t)
	local out = {}
	for k, v in pairs(t) do
		local ty = type(v)
		if ty == "string" or ty == "number" or ty == "boolean" then
			out[#out + 1] = tostring(k) .. "=" .. tostring(v):sub(1, 80):gsub("%s+", " ")
		else
			out[#out + 1] = tostring(k) .. "=<" .. ty .. ">"
		end
	end
	table.sort(out)
	return table.concat(out, "; ")
end

local ok, err = pcall(function()
	say("theatres is " .. type(_G.theatres) .. ", plugins is " .. type(_G.plugins))
	for i, t in pairs(_G.theatres or {}) do say("theatre " .. tostring(i) .. ": " .. flat(t)) end
	for _, p in pairs(_G.plugins or {}) do
		if type(p) == "table" and tostring(p.dirName):find("Saved Games", 1, true) then
			say("user plugin: id=" .. tostring(p.id) .. "; type=" .. tostring(p.type) .. "; state=" .. tostring(p.state)
				.. "; applied=" .. tostring(p.applied) .. "; dirName=" .. tostring(p.dirName))
		end
		if type(p) == "table" and tostring(p.id):find("Su57TestIsland", 1, true) then
			say("plugin: " .. flat(p))
		end
	end
end)
say(ok and "done" or "failed: " .. tostring(err))
