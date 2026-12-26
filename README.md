<div align="center">

<img src="aptimizer/assets/icon.png" width="96" alt="Aptimizer icon">

# Aptimizer

**Launcher and optimizer for DCS World on Windows — built with VR pilots in mind.**

Clean shader caches · manage mods · back up your controls · swap DLSS · find what eats your FPS

![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6)
![Python](https://img.shields.io/badge/python-3.12%2B-3776AB)
![UI](https://img.shields.io/badge/UI-PySide6-41CD52)
![Languages](https://img.shields.io/badge/languages-EN%20%7C%20RU%20%7C%20UK-orange)

[**Download the latest release**](https://github.com/mercooler666/Aptimizer/releases/latest)

<img src="docs/home.png" alt="Aptimizer home screen">

</div>

## Features

### 🧹 Cleanup
- Clears DCS shader caches (`fxo`, `metashaders2`) and NVIDIA / DirectX shader caches.
- Sends screenshots and replays to the Recycle Bin instead of deleting them.

### 🧩 Mods
- Shows what is installed in `Saved Games` and in the game folder, with sizes.
- OVGME-style mod manager: enabling copies the files and backs up the originals, disabling rolls them back.
- Disable a mod you dropped into `Saved Games\DCS\Mods` by hand: it moves to mod storage and can be switched back on from the library.
- Tick several mods to enable or disable them in one go.

### 📱 My mods
- **iPhone Duo (Fold)** for the F-15C and the MiG-29A Fulcrum (FF): a page with pictures and features for each.
  - A foldable phone in a glass style: moving map with DCS charts and 1–640 km zoom, a Pilots app that finds every player and bot and shows them on the map, mission Weather, fuel, airfields, photos, games.
  - The rear camera does not work yet. Some pictures on the page are preview renders, not game screenshots.
- Install, update and remove straight from the [mod's GitHub releases](https://github.com/mercooler666/iPhone-Duo-Fold-for-DCS). The page shows the date and time of the release.

<img src="docs/mods.png" alt="iPhone Duo page">

- **Christmas lights** for the F-15C and C-130J from [ChristmasLights-for-DCS](https://github.com/mercooler666/ChristmasLights-for-DCS), built from your own game files.

### ✈️ Hangar
- **Controls** — export and import key bindings as one archive, with automatic backups.
- **Graphics presets** — save, compare and switch graphics / VR settings. Only the `graphics`, `VR` and `views` sections of `options.lua` are touched.
- **DLSS / FSR / XeSS** — swap DLL versions, restore the originals, choose the NVIDIA DLSS render preset.
- **Game mode** — close background programs and launch DCS with high priority.

### 🩺 Diagnostics
- **Troubleshooter** — reads `dcs.log`, `options.lua` and PC checks to point out FPS, game and VR problems.
- **System** — VR software, active OpenXR runtime, Windows gaming settings and hardware.
- **AI analysis** — optional tuning advice from Google Gemini, any OpenAI-compatible API (OpenRouter, Groq, Ollama, LM Studio…) or your own console agent.

<div align="center">
<img src="docs/hangar.png" width="49%" alt="Hangar">
<img src="docs/ai.png" width="49%" alt="AI analysis">
</div>

## Updates
The button in the bottom right corner shows the current version. When a newer release is published, it turns into **Update** with the release date and time: Aptimizer downloads it, checks the SHA-256, replaces the program files and restarts. Your backups stay in place.

## Getting started

### Ready-made build
1. Download the zip from [Releases](https://github.com/mercooler666/Aptimizer/releases/latest).
2. Unpack it to any folder you can write to.
3. Run `Aptimizer.exe`.

The executable is not code-signed, so Windows SmartScreen may warn you on first launch.

### From source
```bat
git clone https://github.com/mercooler666/Aptimizer.git
cd Aptimizer
pip install -r requirements.txt
python -m aptimizer
```

### Build the executable
```bat
build.bat
```

## Privacy and safety
- AI analysis is off until you start it. You can preview the report, and nothing is sent without your confirmation.
- User name, PC name, IP addresses, e-mails and MAC addresses are removed from the report.
- API keys are encrypted with Windows DPAPI and readable only by your Windows account.
- Aptimizer changes files in your DCS folders when you use mods, presets, control import or DLL swapping. Keep your own backup of anything you cannot afford to lose.

## Disclaimer
Unofficial community tool. Not affiliated with or endorsed by Eagle Dynamics, NVIDIA or Meta. DCS World is a trademark of its owner.
