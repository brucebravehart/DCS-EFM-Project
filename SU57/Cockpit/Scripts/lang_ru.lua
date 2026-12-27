-- Russian cockpit labels (Options > Special > Su-57 > Cockpit language). display_elements.lua builds every label
-- whose English text is listed here twice, Russian and English, shown by COCKPIT_LANG_EN (0 Russian, 1 English;
-- set by Systems/mfi_common.lua). Standard Russian aviation abbreviations (ППМ = steerpoint, СДУ = fly-by-wire
-- control system, СВС = air data system, ЛТЦ = flares, ДО = chaff, РЭП = jamming, УВТ = thrust vectoring).
-- Labels that mean different things in different places are written with tlabel() instead.
LANG_RU = {
	-- HUD / HMD
	["GEAR"] = "ШАССИ", ["ANGLE"] = "УГОЛ", ["LIMIT"] = "ПРЕДЕЛ", ["DIRECT"] = "ПРЯМ", ["LAUNCH"] = "ПУСК",
	["LOCKED ON"] = "ОБЛУЧ", ["R-77"] = "Р-77", ["R-73"] = "Р-73", ["R-77M"] = "Р-77М", ["R-74M2"] = "Р-74М2",
	["R-37M"] = "Р-37М", ["KH-58"] = "Х-58УШК", ["KH-31"] = "Х-31", ["KH-35"] = "Х-35", ["RBK-500"] = "РБК-500",
	["AP RTE"] = "АП МРШ", ["AP ILS"] = "АП ПОС", ["AUTO"] = "АВТ", ["ECM AUTO"] = "РЭП АВТ", ["GUN"] = "ПУШКА", ["A-G"] = "ВП",
	["ARM"] = "ГОТ", ["SAFE"] = "БЛОК", ["ILS"] = "ПОС", ["AP ATT"] = "АП СТАБ", ["AP ALT"] = "АП ВЫС",
	["AP LVL"] = "АП ГОР", ["SAFE GND"] = "ЗЕМЛЯ", ["ECM"] = "РЭП", ["BINGO"] = "ВОЗВР", ["ALTITUDE"] = "ВЫСОТА",
	["IR LOCK"] = "ЗАХВ ТГС", ["MISSILE"] = "РАКЕТА",
	-- MFI: engines / fuel
	["L"] = "ЛЕВ", ["R"] = "ПРАВ", ["N2 %"] = "ОБ %", ["EGT C"] = "Т ГАЗ", ["FF kg/h"] = "РАСХ кг/ч", ["AB"] = "ФОРС",
	["STATE"] = "РЕЖИМ", ["APU %"] = "ВСУ %", ["FUEL kg"] = "ТОПЛ кг", ["FWD"] = "ПЕР", ["CTR"] = "ЦЕНТР",
	["AFT"] = "ЗАД", ["WL"] = "КР Л", ["WR"] = "КР П", ["LOW FUEL"] = "МАЛО ТОПЛ",
	-- MFI: flight / FCS
	["IAS km/h"] = "Vпр км/ч", ["TAS km/h"] = "Vист км/ч", ["MACH"] = "М", ["ALT m"] = "H м", ["VVI m/s"] = "Vy м/с",
	["AOA deg"] = "АЛЬФА", ["BETA deg"] = "БЕТА", ["NZ g"] = "ny", ["AOA LIM"] = "АЛЬФА ДОП", ["FCS"] = "СДУ",
	["NORM"] = "НОРМ", ["OVERRIDE"] = "ОТКЛ ОГР", ["LIMITER"] = "ОГРАН", ["STALL"] = "СВАЛ", ["HYD FAIL"] = "ОТК ГИДР",
	["GEAR DOWN"] = "ШАССИ ВЫП", ["GEAR TRANS"] = "ШАССИ ПЕРЕХ", ["FLAP"] = "ЗАКР", ["TVC OFF"] = "УВТ ВЫКЛ",
	["TRIM P"] = "ТРИМ ТАНГ", ["TRIM R"] = "ТРИМ КРЕН", ["TRIM Y"] = "ТРИМ РЫСК",
	-- MFI: stores
	["AA"] = "ВВ", ["AG"] = "ВП", ["MAIN BAY"] = "ОСН ОТСЕК", ["SIDE BAYS"] = "БОК ОТСЕКИ",
	-- MFI: EW
	["CM OFF"] = "ЛТЦ ВЫКЛ", ["CM MAN"] = "ЛТЦ РУЧН", ["CM AUTO"] = "ЛТЦ АВТ", ["CH"] = "ДО", ["FL"] = "ЛТЦ",
	-- MFI: navigation
	["NO ROUTE"] = "НЕТ МАРШРУТА", ["STEERPOINT"] = "ППМ", ["OF"] = "ИЗ", ["BEARING"] = "ПЕЛЕНГ",
	["RANGE"] = "Д", ["TIME min"] = "ВРЕМЯ мин", ["TURN deg"] = "ДОВОРОТ",
	["STEER: TCHK KNOB / BINDINGS"] = "ППМ: РУЧКА ТЧК / КЛАВИШИ",
	-- MFI: cautions
	["NO CAUTIONS"] = "ОТКАЗОВ НЕТ", ["FIRE L"] = "ПОЖАР ЛЕВ", ["FIRE R"] = "ПОЖАР ПРАВ",
	["ENGINE L FAIL"] = "ОТКАЗ ДВИГ ЛЕВ", ["ENGINE R FAIL"] = "ОТКАЗ ДВИГ ПРАВ", ["FCS FAIL / DIRECT"] = "ОТКАЗ СДУ / ПРЯМ",
	["HYDRAULICS 1"] = "ГИДРОСИСТЕМА 1", ["HYDRAULICS 2"] = "ГИДРОСИСТЕМА 2", ["OXYGEN"] = "КИСЛОРОД", ["GENERATOR L"] = "ГЕНЕРАТОР ЛЕВ", ["GENERATOR R"] = "ГЕНЕРАТОР ПРАВ",
	["GEAR JAMMED"] = "ШАССИ ЗАКЛИН", ["AIR DATA"] = "СВС", ["BINGO FUEL"] = "ОСТАТОК ВОЗВР",
	["AUTOPILOT OFF"] = "АП ОТКЛ", ["ECM ON"] = "РЭП ВКЛ",
	-- MFI soft keys
	["ENG"] = "ДВИГ", ["FLT"] = "ПОЛЕТ", ["STRS"] = "ВООР", ["EW"] = "РЭБ", ["NAV"] = "НАВ", ["CAUT"] = "ОТК",
	["TAC"] = "ТАКТ", ["RDR"] = "РЛС",
	-- 0.7.0: probe, dump, crossfeed, INS, beacons, units
	["PROBE"] = "ШТАНГА", ["DUMP"] = "СЛИВ", ["CROSSFEED"] = "КОЛЬЦ", ["FIRE"] = "ПОЖАР", ["HYD"] = "ГИДРО",
	["RWR OFF"] = "СПО ВЫКЛ", ["INS ALIGN"] = "ВЫСТАВКА ИНС", ["INS READY"] = "ИНС ГОТОВ", ["BEACON"] = "МАЯК",
	["NO SIGNAL"] = "НЕТ СИГНАЛА", ["IAS kt"] = "Vпр уз", ["ALT ft"] = "H фт",
	-- bombs, clock
	["FAB-500"] = "ФАБ-500", ["FAB-250"] = "ФАБ-250", ["CLOCK"] = "ВРЕМЯ", ["STOPWATCH"] = "СЕКУНДОМЕР",
	-- MFI flight instruments
	["OFF"] = "ВЫКЛ", ["N2 L"] = "ОБ Л", ["N2 R"] = "ОБ П", ["TRIM"] = "ТРИМ",
}
