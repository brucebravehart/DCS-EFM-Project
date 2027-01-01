# Map load test

Question: does DCS list an own map, and does it accept a config that is not encrypted?
There is no terrain in it, so an error when you select the map is an expected and useful result.

## Install (DCS closed)
Copy the folder `Su57TestIsland` to `Saved Games\DCS\Mods\terrains\` (create `terrains`),
`Su57TestIslandB` to `Saved Games\DCS\Mods\tech\`,
and `Hooks\su57_map_check.lua` to `Saved Games\DCS\Scripts\Hooks\`.

## Test (about 5 minutes)
1. Start DCS. Does the main menu appear?
2. Mission Editor > New mission. Is "Su-57 Test Island" in the map list?
3. If it is, select it and confirm. An error, an empty map or a crash are all possible.
4. Close DCS **before starting it again** (a new start replaces the log) and keep:
   - `Saved Games\DCS\Logs\dcs.log`
   - `Saved Games\DCS\Logs\su57_map_keys.txt`, if it exists

## Remove
Delete `Saved Games\DCS\Mods\terrains\Su57TestIsland`, `Saved Games\DCS\Mods\tech\Su57TestIslandB` and `Saved Games\DCS\Scripts\Hooks\su57_map_check.lua`.

## Reading the log
| In dcs.log | Meaning |
|---|---|
| no `SU57MAP` line at all | DCS does not scan `Saved Games\DCS\Mods\terrains`, or does not log there |
| `entry.lua running`, map not in the list | declaration is read but not accepted |
| `Open terrain cfg`, then `plain terrain.cfg.lua is running` | an unencrypted config works |
| `asked for missing setting: ...` | what the next version must contain |
