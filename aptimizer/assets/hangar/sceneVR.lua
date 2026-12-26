-- Aptimizer: empty VR main menu (no hangar, no aircraft). The original file is kept in Aptimizer's Backups.
package.path = package.path ..';./Scripts/DemoScenes/?.lua;'
local sceneEnvironment = require("demosceneEnvironment")

scene = {}

function loadScene(scenePtr)
	sceneAPI = sceneEnvironment.getInterface(scenePtr)
	sceneAPI:setUpdateFunc('sceneVRUpdate')
	sceneAPI:setSun(math.rad(-90), math.rad(0))        -- sun below the horizon: a dark room

	scene.cam = sceneAPI:addCamera(3, 1.8, 3)
	scene.cam:setFarClip(1000.0)
	scene.cam:setFov(90)
	scene.cam.transform:lookAtPoint(-10.0, 1.8, 0)
	scene.cam:setActive()
end

function sceneVRUpdate(t, dt)
end
