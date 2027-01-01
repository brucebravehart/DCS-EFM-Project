-- tr(text): the text in the player's language, from SU57/l10n/<language>/LC_MESSAGES/messages.mo. DCS's own cockpit scripts
-- translate through the same module (i_18n); without it, or without a translation, the English text comes back.
local ok, i18n = pcall(require, "i_18n")
local translate = ok and type(i18n) == "table" and i18n.translate or nil
function tr(text)
	if translate then
		local done, out = pcall(translate, text)
		if done and type(out) == "string" and out ~= "" then return out end
	end
	return text
end
