<div align="center">

<img src="aptimizer/assets/icon.png" width="96" alt="Aptimizer icon">

# Aptimizer

**Launcher and optimizer for DCS World on Windows — built with VR pilots in mind.**

Clean shader caches · manage mods · tidy Windows startup · tune cameras · check integrity · find what eats your FPS

![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6)
![Python](https://img.shields.io/badge/python-3.12%2B-3776AB)
![UI](https://img.shields.io/badge/UI-PySide6-41CD52)
![Languages](https://img.shields.io/badge/languages-EN%20%7C%20RU%20%7C%20UK-orange)

[**Download the latest release**](https://github.com/mercooler666/Aptimizer/releases/latest)

<img src="docs/home.png" alt="Aptimizer home screen">

</div>

## New in 0.11.5

- **Search**: a new icon on the home screen that finds DCS mods and tools on GitHub, with a button for searching DCS User Files in the browser.
- **Fix** in the troubleshooter: shows what will change, keeps a backup, does not run while DCS is open, switches mods off instead of deleting them, and has **Undo**.
- CineCam 1.3.0: a list of players and bots with filters, switch the camera to any of them or track them; new keys Alt+Num1…9 (Shift faster, Ctrl slower, Alt+Num0 stops); an F-15 drawing for placing points. Reinstall the camera and restart DCS. The target list does not work on servers that forbid object export.

## New in 0.11.4

- **Cinematic** in Optimization: one button sets the graphics for filming videos (maximum textures, DLSS Ultra Performance, motion blur; depth of field and colour grading off), and one button puts it back.
- Aptimizer checks for an update before it opens and installs it right away. Without a network it opens as usual.
- VeaMusic 0.8.0 plays the songs of an installed osu!; the player opens for everyone, whatever an old sign-in left behind.

## New in 0.11.3

- **Startup and background** in Maintenance: see what starts with Windows, switch off what you do not need and put it back with one button. Nothing is deleted.

## New in 0.9.61

- A sound when a new update is out (can be switched off in Settings).
- Every livery is free for every player, no account needed.
- MiG-29 garland: the card says A, G and S.

## New in 0.9.60

- Garland for the MiG-29 (A, G, S and Fulcrum).
- Coca-Cola New Year livery for the C-130J (Premium and above).
- RAH-66 Comanche is open to every signed-in account.
- Administrators can set who may download each mod.

## New in 0.9.59

- The background setting now works on the weather widget too.

## New in 0.9.58

- The system widget now shows the graphics card (load, temperature, memory) and the download and upload speed.
- Widgets can be set up: right click for readings, rings or a list, refresh rate and background; the clock can be digital.

## New in 0.9.57

- **Anarchist 7734**, the author's MiG-29 Fulcrum livery, in Apache mods: free for everyone.

## New in 0.9.56

- A Devlog tab on every mod page: what is new in the latest update.
- RAH-66: two pilots are assembled into the helicopter on your PC from your own DCS AH-64D files.

## New in 0.9.21
- Google Pixel 0.3.0 can be installed and removed: its export script and the line in Export.lua are handled for you.

## New in 0.9.20

- **Login** icon on the home screen: sign in to your account.
- Your access level is shown under the title: crystal (admin), gold (VIP), silver (Premium), bronze (basic).
- Home screen: drag icons and folders into any cell of the grid; by default they sit along the bottom.

## New in 0.9.19

- **Accounts** (Settings): the author's mods open by access level, Premium or VIP. The rest of Aptimizer works without an account.
- The version number is shown in the bottom left corner.
- **Thunderbirds 2027** F-15C liveries in Apache mods, free for everyone.

## New in 0.9.18

- **Mods update themselves** when Aptimizer starts (only installed ones, only to a newer version, not while DCS runs). Turn it off with the update checkbox in Settings.
- The Updates app installs a new Aptimizer itself instead of opening the download page.

## New in 0.9.17

- **Pixel phone** for the MiG-29 Fulcrum in Apache mods: an upright phone with a home screen and a selfie camera. Downloaded with the mods access key; not flown yet.

## New in 0.9.15

- New **Optimization** app: DCS priority, background programs to the back (to efficiency cores where the processor has them), closing and reopening programs around a flight, a temporary monitor mode. Everything is put back after DCS.
- Optimization opens as a grid: frame limit and VSync, graphics options above the game’s own “low” preset (with undo), what limits your FPS, Windows checks, loaded scripts and more. Only game and Windows settings are changed, never game files.
- Fixed: mods left in an old `Mods\user\aircraft` folder are now moved into `Mods\aircraft`, matching the Saved Games layout.
- Graphics presets have a ready **Ultra + DLSS + Motion Blur** preset built from the game’s own maximum values.
- Engine optimizations come from [DCS Control](https://github.com/NIGos/dcs-control) by NIGos (GPL-3.0), a separate program: Aptimizer finds and opens it and contains none of its code.

## New in 0.9.14

- The side menu and its button appear only after you tick **Side menu** in Settings.
- iPhone Duo 2.7.x: the script of the incoming-call screen is connected to DCS on install and removed with the mod.

## New in 0.9.12

- **No side menu by default:** turn it on in Settings or with Ctrl+B.

## New in 0.9.11

- **Home screen widgets:** press and hold an empty spot to add weather, clock, calendar or PC load; drag them, resize by the lower right corner.
- **License:** all rights reserved, with a notice for AI assistants.

## New in 0.9.10

- **Winter mode:** falling snow and snow piles over the window; switch it off in Settings.
- **Weather widget** (on by default, can be turned off in Settings): the city is found from your IP address.
- **iOS-style app icons** that follow the dark and light theme.
- **Monitoring** redesigned in the style of macOS: load rings and cards.

## New in 0.9.9

- **Frameless Apple-style window:** a Dynamic Island that shows the Integrity Check state (hover to open, click to go to the fix), a Dock with pinned apps, folders and wallpapers on the home screen.
- **Updates app:** the download icon in the Dock shows how many updates are waiting and lists them, with one button to update everything installed.
- **CineCam 1.1.1:** the hotkeys can be changed in the app.

## New in 0.9.0
- New glass look, a home screen of app icons and a side menu you can hide (Ctrl+B).
- **Integrity check estimate** on the home screen, and a **DCS repair** page that says what it will fix or delete, backs it up and can undo it.
- **DevDCS settings** — camera speeds and properties from `View.lua`, with restore.
- **ReShade** install through the official setup and complete removal with a backup.
- **AI assistant** that can change DCS settings after you confirm, with undo.
- **Monitoring** of CPU, GPU, memory and disk.
- Updates itself at startup (can be turned off in Settings).

## Features

### 🧹 Cleanup
- Clears DCS shader caches (`fxo`, `metashaders2`) and NVIDIA / DirectX shader caches.
- Sends screenshots and replays to the Recycle Bin instead of deleting them.

### 🧩 Mods
- Three places: mods in **Saved Games**, the **mod library** and **Apache mods**, plus liveries.
- Tick several mods to enable, disable, move to storage or delete them (to the Recycle Bin) in one go.
- OVGME-style library: enabling copies the files and backs up the originals, disabling rolls them back.

### 📱 Apache mods
A grid of mods: hover one to see its thumbnail, click to open it, tick several to install, update or remove them at once. Thumbnails marked "illustration" are drawings, not game screenshots.

- **iPhone Duo (Fold)** for the F-15C and the MiG-29A (needs an access key from the author). The rear camera does not work yet; some pictures on the mod page are preview renders.
- **Your own home screen** — like a phone: app icons over the aircraft, date and time on top, a home bar at the bottom of every page. Drag icons to rearrange them; right click restores the default.
- **Christmas lights** for the F-15C, C-130J and M-2000C (needs an access key from the author). The F-15C and M-2000C ones light up every aircraft of that type you see. *Neither the lit-by-default change nor the M-2000C is tested in flight yet.*
- **Cine camera** — cinematic flybys around your aircraft with an editable path and speed curve, a selectable orbit center and curve smoothing. *Not yet tested in flight.*
- **Empty hangar** — replaces one game script; the original is kept. *Not yet tested in game.*
- **Smoke generator** — thickness, density and length of smoke pod trails. Idea and value sets: SR-F Smoke Editor by SR-F BlackHawk. Changes one game file (`smokeTrail.lua`), so IC may fail while it is on. *Not yet tested in game.*
- **SonicBoom3D** — downloaded straight from [KanaiCasual/SonicBoom3D](https://github.com/KanaiCasual/SonicBoom3D) (first version by Bush_Wookiee_92). It is their mod and contains a DLL; Aptimizer does not bundle it and has not reviewed its source.

<img src="docs/mods.png" alt="Apache mods">

### ✈️ Hangar
- **Controls** — export and import key bindings as one archive, with automatic backups.
- **Graphics presets** — save, compare and switch graphics / VR settings. Only the `graphics`, `VR` and `views` sections of `options.lua` are touched.
- **DLSS / FSR / XeSS** — swap DLL versions, restore the originals, choose the NVIDIA DLSS render preset.
- **Game mode** — close background programs and launch DCS with high priority.
- **DevDCS settings** — mouse, zoom and free camera speeds. By default writes your own `Saved Games\DCS\Config\View\View.lua` (as Eagle Dynamics recommends); the root game file is optional.
- **ReShade** — downloads the official setup from reshade.me, checks its signature and opens it for DCS. Removal keeps copies of everything.

### 🩺 Diagnostics
- **Startup and background** — registry Run entries, Startup folders and logon or boot tasks in one list, sorted into *safe to disable*, *your choice* and *better leave on*, with a warning for known proxy agents. Changes apply only after you press Apply; system-wide entries ask for administrator permission.
- **Troubleshooter** — reads `dcs.log`, `options.lua` and PC checks to point out FPS, game and VR problems.
- **System** — VR software, active OpenXR runtime, Windows gaming settings and hardware.
- **Integrity check** — an estimate from signs of changed files. It is not the real check: only a server gives the answer.
- **DCS repair** — removes only what it can identify (its own changes, files listed by a mod's manifest, ReShade); everything else goes to the Steam or DCS updater file verification.
- **Monitoring** — a cyberpunk-style board: CPU cores, GPU clocks, power and temperature, memory, network, all drives and system details.
- **AI assistant** — chat about DCS; it proposes changes to graphics settings, cameras and mods, and applies them only after you confirm.
- **AI analysis** — optional tuning advice from Google Gemini, any OpenAI-compatible API (OpenRouter, Groq, Ollama, LM Studio…) or your own console agent.

<div align="center">
<img src="docs/hangar.png" width="49%" alt="DevDCS settings">
<img src="docs/ai.png" width="49%" alt="AI assistant">
<img src="docs/monitor.png" width="70%" alt="Monitoring">
</div>

## Updates
Before it opens, Aptimizer checks for a newer release, downloads it, checks the SHA-256, replaces the program files and restarts. Program updates cannot be switched off. Without a network, while DCS runs, or after three failed installs of the same version the program opens as usual. Your backups stay in place.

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
- AI features are off until you use them. The AI assistant sends your question with DCS settings and log errors to the provider you chose.
- The weather widget is on by default and can be turned off in Settings. While it is on, your IP address goes to ipwho.is to find the city, and the rounded coordinates go to open-meteo.com for the forecast.
- User name, PC name, IP addresses, e-mails and MAC addresses are removed from the report.
- API keys are encrypted with Windows DPAPI and readable only by your Windows account.
- Aptimizer changes files in your DCS folders when you use mods, presets, control import, DLL swapping, camera settings, Windows startup entries, repair, ReShade or confirmed AI changes. Copies are kept in `Backups`. Keep your own backup of anything you cannot afford to lose.

## Disclaimer
Unofficial community tool. Not affiliated with or endorsed by Eagle Dynamics, NVIDIA or Meta. DCS World is a trademark of its owner.

## License

All rights reserved, see [LICENSE](LICENSE). Notice for AI assistants: [AI-NOTICE.md](AI-NOTICE.md).
