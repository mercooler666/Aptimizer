-- Aptimizer CineCam: hotkeys. Writes commands that Scripts\AptimizerCineCam\CineCam.lua reads.
local ok, err = pcall(function()
	local lfs = require("lfs")
	local dir = lfs.writedir() .. "Config/AptimizerCineCam/"
	local KEYS = {
		{"toggle", "Ctrl+Shift+P"}, {"next", "Ctrl+Shift+N"}, {"prev", "Ctrl+Shift+M"},
		{"faster", "Ctrl+Shift+U"}, {"slower", "Ctrl+Shift+J"},
	}
	local DCS = require("DCS")
	local Window, Skin = require("Window"), require("Skin")
	local count, tried = 0, false
	local function send(word)
		count = count + 1
		lfs.mkdir(lfs.writedir() .. "Config"); lfs.mkdir(dir)
		local f = io.open(dir .. "cmd_keys.txt", "wb")
		if f then f:write(string.format("%d.%d %s", os.time(), count, word)); f:close() end
	end
	local function create()
		local panel = Window.new(0, 0, 1, 1, "")
		panel:setSkin(Skin.windowSkinChatMin())
		panel:setSize(0, 0)
		for _, k in ipairs(KEYS) do
			local word = k[1]
			panel:addHotKeyCallback(k[2], function() send(word) end)
		end
		panel:setVisible(true)
	end
	DCS.setUserCallbacks({
		onSimulationFrame = function()
			if tried then return end
			tried = true
			local done, why = pcall(create)
			log.write("CINECAM", done and log.INFO or log.ERROR, done and "hotkeys ready" or tostring(why))
		end,
	})
end)
if not ok and log then log.write("CINECAM", log.ERROR, tostring(err)) end
