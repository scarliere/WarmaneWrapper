local frame = CreateFrame("Frame", "WarmaneLocksFrame", UIParent)
frame:SetSize(540, 300)
frame:SetPoint("CENTER")
frame:SetFrameStrata("DIALOG")
frame:SetBackdrop({bgFile="Interface\\DialogFrame\\UI-DialogBox-Background"})
frame:Hide()

local label = frame:CreateFontString(nil, "OVERLAY", "GameFontNormal")
label:SetPoint("TOP", 0, -12)
label:SetText("Raid resets  -  Ctrl+C to copy, Escape to close")
local box = CreateFrame("EditBox", nil, frame)
box:SetMultiLine(true)
box:SetAutoFocus(false)
box:SetFontObject(ChatFontNormal)
box:SetPoint("TOPLEFT", 16, -42)
box:SetPoint("BOTTOMRIGHT", -16, 16)
box:SetScript("OnEscapePressed", function() frame:Hide() end)
local pending = false
frame:SetScript("OnEvent", function(self)
    if not pending then return end
    pending = false
    self:UnregisterEvent("UPDATE_INSTANCE_INFO")
    local rows = {"WW1"}
    local now = time()
    for i = 1, GetNumSavedInstances() do
        local name, _, reset, difficulty, locked, _, _, raid, size, mode = GetSavedInstanceInfo(i)
        if locked and raid and reset and reset > 0 then
            rows[#rows+1] = table.concat({name, mode or tostring(difficulty), size or 0, now + reset}, "\t")
        end
    end
    self:Show()
    box:SetText(table.concat(rows, "\n"))
    box:SetFocus()
    box:HighlightText()
end)

SLASH_WARMANELOCKS1 = "/wwlocks"
SlashCmdList.WARMANELOCKS = function()
    pending = true
    frame:RegisterEvent("UPDATE_INSTANCE_INFO")
    RequestRaidInfo()
end
