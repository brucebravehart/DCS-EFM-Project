# DCS map files: what we know

Status 2026-12-27, DCS 2.9.34. Basis: ED's emailed permission to modify the map files and make an own map.
Limits we keep: the encrypted `terrain.cfg.lua.pak.crypt` is not decrypted, `edterrain4.dll` is not unpacked,
no ED data is shipped. The EULA (3.1(c)) restricts disclosing such findings: ask ED before publishing this file.

## Common header (all seen files)
| Offset | Type | Meaning |
|---|---|---|
| 0 | u32 | 2 (container version) |
| 4 | u32 | 48 (0x30) |
| 8 | u64 | offset where the bulk data starts (file size if there is none) |
| 16 | 16 bytes | zero |
| 32 | u32 + text | class name, e.g. `landscape5::Surface5File` |
| after | u32 | class version: Surface5File 5, SurfaceTile 2, Scene5File 9, lReferenceFile 6, lSuperficialFile 6, navGraph5File 10 |

## Files
`.surface5` ground mesh in squares and detail levels; `.tile` materials; `.scn5` placed objects; `.ref` 3D models;
`.sup4`/`.sup5` overlays; `.ng5` navigation graph; `.rn4`/`.rn5` taxiways and roads; `.routes` routes; `.sd5` surface details.

## Tested
`tools/terrain/edterrain.py` calls ED's exported load and save functions outside DCS.
- Loaded and re-saved byte for byte: `MarianaIslands.surface5` (3.9 GB), `Shrubs.ref`, `MarianaIslands.sd5`.
- Creates empty `.surface5`, `.sd5` and `.ref` files.

## Loading in DCS
The Mission Editor (`me_map_window.lua`, `initTerrain`) passes `START_PARAMS.opt_testmap` to `Terrain.Init`
instead of the installed map's config when it is set. How it is set from outside is not known.

`dcs.log` shows the order: `load terrain from <map>\terrain.cfg.lua`, then `SECURITYCONTROL Loaded ...pak.crypt`,
then `EDTERRAIN4 Open terrain cfg "<map>\terrain.cfg.lua"`. A plain file at that path may therefore work.
`Terrain.Init` and `InitLight` crash in the standalone `luae.exe`, so this needs a test in DCS: see `TestMap/README.md`.

Settings the Mission Editor reads: `id`, `Airdromes`, `SW_bound` and `NE_bound` (km, {x, 0, z}), `defaultcamera` (km),
`defaultBullseye` (m), `defaultDateTime`, `SummerTimeDelta`, `standDescriptionVersion`, `seaEnabled`.

### Tests in DCS
1. 2026-12-27: installed in `Saved Games\DCS\Mods\terrains`. DCS ran the plain `terrain.cfg.lua` while loading
   modules, so user maps are scanned and an unencrypted config is read. The map was not in the editor's list.
   Missing settings it asked for: `a`, `b`, `k0`, `long0`, `feasting`, `fnorthing`, `dcs_origin_x`, `dcs_origin_y`,
   `LatitudeCenter`, `LongitudeCenter`, `WinterTimeDelta`, `utmzone`. All added in 0.0.2, with `update_id`.
2. 2026-12-27, 0.0.2: config runs, nothing more is asked for, still not listed, no reason logged. The list
   (`theatres`) is filled by native code. 0.0.3 completes the declaration and adds `TestMap/Hooks/su57_map_check.lua`,
   which logs how DCS classified each map. If DCS only lists authorised maps, stop there and ask ED.
3. 2026-12-27, 0.0.3: the map is missing from DCS's `plugins` table altogether (stock maps are there with
   `applied=true`, unowned ones with `state=sale`), and no rejection is logged. There was never proof that
   `entry.lua` ran, only `terrain.cfg.lua`. 0.0.4 tests two places in one start: A in `Mods\terrains` with a marker
   DCS logs itself, B in `Mods\tech`.
4. 2026-12-27, 0.0.4: A (`Mods\terrains`): `terrain.cfg.lua` runs, `entry.lua` never does (no marker and no error),
   so a map there is never registered. B (`Mods\tech`): **inconclusive**, `entry.lua` stopped on our own bug
   (`pcall` does not exist in that Lua state) and DCS logged `SKIPPED ... not supported`. The bug is fixed in the
   project copy, but B was not tested again.

**Stopped here on 2026-12-27.** The test files were removed from Saved Games. To resume: test B again, or ask ED
how a test terrain is registered.

## Open
1. What else must be there before DCS lists and opens the map? (deciding question)
2. Filling a `Surface5File` with our own ground mesh, collision and materials.
3. Airfield, parking, radio and navigation data.
