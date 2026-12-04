-- Default loadouts for the mission editor (scanned automatically from the mod's UnitPayloads folder,
-- like the stock aircraft). CLSIDs = stock R-77 / R-73 stand-ins from SU57.lua (SU57_STOCK).
-- Pylons: 1-3 / 10-12 wings, 4 / 9 side bays, 5-8 main bays. Task 11 = CAP (as in the stock F-15E A2A loadouts).
local unitPayloads = {
	["name"] = "Su-57",
	["payloads"] = {
		[1] = {
			["name"] = "Internal: R-77 *4, R-73 *2 (stealth)",
			["pylons"] = {
				[1] = { ["CLSID"] = "{FBC29BFE-3D24-4C64-B81D-941239D12249}", ["num"] = 4 },
				[2] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 5 },
				[3] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 6 },
				[4] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 7 },
				[5] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 8 },
				[6] = { ["CLSID"] = "{FBC29BFE-3D24-4C64-B81D-941239D12249}", ["num"] = 9 },
			},
			["tasks"] = { [1] = 11 },
		},
		[2] = {
			["name"] = "Air superiority: R-77 *8, R-73 *4",
			["pylons"] = {
				[1] = { ["CLSID"] = "{FBC29BFE-3D24-4C64-B81D-941239D12249}", ["num"] = 1 },
				[2] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 2 },
				[3] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 3 },
				[4] = { ["CLSID"] = "{FBC29BFE-3D24-4C64-B81D-941239D12249}", ["num"] = 4 },
				[5] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 5 },
				[6] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 6 },
				[7] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 7 },
				[8] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 8 },
				[9] = { ["CLSID"] = "{FBC29BFE-3D24-4C64-B81D-941239D12249}", ["num"] = 9 },
				[10] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 10 },
				[11] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 11 },
				[12] = { ["CLSID"] = "{FBC29BFE-3D24-4C64-B81D-941239D12249}", ["num"] = 12 },
			},
			["tasks"] = { [1] = 11 },
		},
		[3] = {
			["name"] = "Wings: R-77 *4, R-73 *2",
			["pylons"] = {
				[1] = { ["CLSID"] = "{FBC29BFE-3D24-4C64-B81D-941239D12249}", ["num"] = 1 },
				[2] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 2 },
				[3] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 3 },
				[4] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 10 },
				[5] = { ["CLSID"] = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", ["num"] = 11 },
				[6] = { ["CLSID"] = "{FBC29BFE-3D24-4C64-B81D-941239D12249}", ["num"] = 12 },
			},
			["tasks"] = { [1] = 11 },
		},
		[4] = {
			["name"] = "Clean",
			["pylons"] = {
			},
			["tasks"] = { [1] = 11 },
		},
	},
	["tasks"] = {},
	["unitType"] = "Su-57",
}
return unitPayloads
