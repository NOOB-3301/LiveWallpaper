# PaperFlow: Wallpaper Engine wallpapers on your Mac

<img src="assets/logos/app-icon.svg" width="128" alt="PaperFlow app icon">

[![Build](https://github.com/NOOB-3301/LiveWallpaper/actions/workflows/build.yml/badge.svg)](https://github.com/NOOB-3301/LiveWallpaper/actions/workflows/build.yml)
[![Release](https://img.shields.io/github/v/release/NOOB-3301/LiveWallpaper)](../../releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![macOS 15+](https://img.shields.io/badge/macOS-15%2B-black)
![Apple silicon](https://img.shields.io/badge/Apple%20silicon-arm64-informational)
![Blood](https://img.shields.io/badge/written%20in-Blood-dc2626)

**Wallpaper Engine doesn't run on macOS. PaperFlow plays its scene and video wallpapers natively on your Mac, for free.**

[![PaperFlow trailer: blood runs through the name PaperFlow and a MacBook carved in white plaster, then version 8 in Blood is compared with version 7 in Rust](assets/trailer/paperflow-trailer.webp)](assets/trailer/paperflow-trailer.mp4)

<sub>[Watch it with sound](assets/trailer/paperflow-trailer.mp4) (25 s, 1080p60). The trailer is a [Blood program](assets/trailer/paperflow.blood) too, rendered with [Bloodshot](https://github.com/anomalyco/bloodshot). Where the numbers come from: [benchmark](docs/BENCHMARK.md).</sub>

PaperFlow is a free, open-source (MIT) live wallpaper app for Apple silicon. Download wallpapers from the **Steam Workshop** with your own Steam account, or drop in your own videos. Set them on the desktop and the lock screen (macOS 26+), and rotate through a playlist on a timer. Scenes are drawn by our own Metal renderer that sleeps when nothing is moving, so it stays light on battery.

[Website](https://paperflowmac.vercel.app/) · [Download](https://github.com/NOOB-3301/LiveWallpaper/releases/latest) · [Wallpaper Engine on Mac](https://paperflowmac.vercel.app/wallpaper-engine-on-mac) · [Live lock screen](https://paperflowmac.vercel.app/live-lock-screen) · [Video vs scene](https://paperflowmac.vercel.app/animated-wallpaper-vs-video) · [FAQ](#faq) · [Architecture](ARCHITECTURE.md)

If PaperFlow earns a place on your desktop, a ⭐ helps other Mac users find it.

![PaperFlow settings window: a video wallpaper selected, with Set as Desktop / Lock Screen, rotation and scene options](assets/screenshots/library-detail.png)

## Resource usage

Measured on an Apple silicon MacBook, macOS 26, with the background service on its own:

| | Processor (of one core) | Memory |
|---|---|---|
| A video wallpaper playing | about 0% | about 50 MB |
| A scene wallpaper playing, 30 fps (renderer only) | 7 to 21% | 150 to 480 MB |
| Settings window open, idle | about 0.1% | about 110 MB |

Playing the same eight scenes, version 8 takes over 20% less processor time than version 7, whose renderer was written in Rust. The app is 5.2 MB instead of 25.3 MB. Memory is about the same, and GPU time per frame is not lower. [Full results](docs/BENCHMARK.md).

## Features

- **Video wallpapers**: drop in MP4, MOV or M4V files; they play muted (or with sound) and loop on every display.
- **Wallpaper Engine scenes on a Mac**: a from-scratch renderer for `.pkg` scene packages: layers, effects, bloom, particles, puppet animation, text, parallax, SceneScript (JavaScriptCore) and audio-reactive properties.
- **Steam Workshop browser**: browse Trending wallpapers, search, or paste a Workshop link; download with Valve's official SteamCMD and your own account.
- **Desktop and lock screen**: set them separately or together. Live lock-screen video on macOS 26; on macOS 15 a still frame of the current video.
- **Rotation**: cycle a playlist or your whole library every N seconds (minimum 5), independently for desktop and lock screen.
- **Battery-friendly**: frame-rate cap, render scale, "pause on battery", "skip repeated frames", "update only when the scene changes", pause while the screen is locked or the desktop is covered.
- **Menu bar control**: start/stop, pause, next wallpaper, mute and quit from a background service that keeps running after Settings closes.
- **Native and small**: one language, [Blood](https://blood-lang.org), for the renderer, the background service and the settings window. Only macOS frameworks are linked. No Electron, no web view, no Homebrew libraries.

## Steam Setup

![Steam Setup: install SteamCMD, sign in to Steam, check Wallpaper Engine](assets/screenshots/steam-setup.png)

Three steps: install SteamCMD (about 3 MB, from Valve), sign in, check Wallpaper Engine. Your password and Steam Guard code go straight to SteamCMD through a terminal and are never stored.

## How the renderer works

Video wallpapers use `AVPlayer`. Wallpaper Engine scenes use our own renderer in [`src/scene/`](src/scene/), which draws into one `CAMetalLayer` per display inside the background service (no helper process).

### The render loop

The renderer owns one thread, the Metal device and the scene. The rest of the service only sends messages; calls never wait on drawing.

```
service ───────commands──▶ channel ──▶ render thread
 (play, pause, fps, scale,              │
  properties, pointer, …)               ├─ idle?  block on recv()          → 0 % CPU
                                        └─ drawing? recv_timeout(next tick)
                                              └─ frame(): update → encode → present
```

- **Draws only when needed.** A tick happens only if the scene is `playing`, `visible`, has at least one target, and is animated, changed, or the pointer is held. A still scene, a covered desktop or a paused wallpaper blocks on the channel and costs nothing.
- **Fixed cadence, no bursts.** Ticks are scheduled `1/fps` apart. After a stall (Space switch, busy window server) the schedule restarts from now instead of firing a burst of catch-up frames.
- **Steady motion.** When a frame is on time, the scene clock advances by exactly one period, so wake-up jitter never shows as uneven movement. Late frames use the real delta, capped at 250 ms.
- **No queue lag.** If two frames are still waiting to be presented, the next tick is skipped so the queue drains and the picture never trails the pointer.
- **One command buffer for all displays.** Every screen is encoded into one buffer per frame, with transient targets pooled and reused inside the frame.
- **Parallax with the scene's own delay.** The pointer is eased toward its position using the scene's configured delay rather than jumping.
- **Power rules in the service.** The effective frame rate is the smallest of the scene setting, the frame-rate cap and the battery FPS; render scale and pause-on-battery apply the same way. Only changed values reach the renderer. While the screen is locked, nothing is drawn and sounds stop.
- **Lock screen scenes.** A second off-screen renderer records a 10 s, 30 fps HEVC loop at the screen's size and caches it, so the lock screen plays a video instead of a live GPU scene.

### Shader pipeline: GLSL 1.20 to Metal

Wallpaper Engine shaders are HLSL-flavoured GLSL 1.20. They are translated at load time by our own translator, straight to Metal Shading Language.

```
WE shader (GLSL 1.20)
   │  src/scene/preprocess.blood
   │    inline #include, apply [COMBO] values and uniform JSON annotations
   ▼
   │  src/scene/translate.blood
   │    parse, type-check, apply HLSL's implicit conversions, lay out uniforms
   ▼
Metal Shading Language ──▶ Metal pipeline
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the process, IPC and bridge diagram.

## Install

1. Download `PaperFlow-<version>.dmg` from the [Releases](../../releases) page. Optional: check it with `shasum -a 256 -c PaperFlow-<version>.dmg.sha256` in the same folder.
2. Open the DMG and drag **PaperFlow** onto the **Applications** shortcut. If **Live Wallpaper** is still installed, delete `/Applications/LiveWallpaper.app` first — the two share a bundle identifier, so macOS can otherwise launch or update the wrong copy.
3. First launch. The app is signed ad hoc and **not notarized** (there is no paid Apple Developer account behind this project), so macOS blocks a downloaded copy the first time. Do one of these once:
   - Try to open it, then go to **System Settings > Privacy & Security**, scroll to the message about "PaperFlow", and press **Open Anyway**.
   - Or, in Terminal: `xattr -dr com.apple.quarantine /Applications/PaperFlow.app` (this also covers the nested service).
4. macOS may ask for access to your Desktop, Documents or Downloads folder, once for the Settings app and once for the background service (the service is what reads your videos and scenes). Every build is signed with a fresh ad-hoc identity, so expect these prompts again after an update, including the first launch after upgrading from Live Wallpaper.

## Usage

- Add videos by dropping them on the window or with Add Videos (⌘O). The first item is selected automatically.
- The column on the right shows the selected item and its settings; **Preview** opens a larger view.
- **Set as Desktop**, **Set as Lock Screen** or **Set as Both** assigns the selected item. Scenes can only be used on the Desktop; the lock screen needs a video.
- Rotation cycles through the playlist, or the library when no playlist is set, in list order. Set how often it switches (minimum 5 seconds). Rotation needs at least two wallpapers.
- **Same for both** (on by default) shares the selection and rotation settings between Desktop and Lock Screen. Turn it off to configure them separately.
- **Start Wallpaper** (⌘↩) starts the service if needed and begins playback. **Stop Wallpaper** ends playback and restores your original wallpapers.
- The service's menu bar item offers Open Settings, Start/Stop, Pause/Resume, Next Desktop Wallpaper, Next Lock Screen Wallpaper, Mute and Quit.
- Closing the Settings window quits Settings; the service keeps playing. Choosing Quit Wallpaper restores Apple's wallpapers and stops the service.

Everything the app installs stays in `~/Library/Application Support/LiveWallpaper/` and `~/Library/Caches/LiveWallpaperSteam/`. Those folders keep their pre-rename names on purpose, so upgrading from Live Wallpaper carries your library, playlists and settings across; remove the app and those folders to uninstall, and choose **Quit Wallpaper** in the menu bar first so Apple's original wallpapers are restored.

## Requirements

- macOS 15 or later on Apple silicon.
- Live lock-screen video on macOS 26 or later. On macOS 15 the lock screen uses a still frame of the current video instead.
- To build from source: macOS 26 with Xcode 26 or matching Command Line Tools, and [Blood](https://blood-lang.org) 0.0.27. No Homebrew libraries are needed.

Release builds are arm64.

## Build and run

```sh
./build.sh
open build/PaperFlow.app
```

`build.sh` checks and builds the two programs, assembles `build/PaperFlow.app` with `PaperFlowService.app` nested at `Contents/Library/LoginItems/`, signs both ad hoc and verifies the result. Run the app through the `.app` bundle: both programs need their `Info.plist`. The version is `VERSION` in `src/core/`.

`cd src && blood test` runs the tests.

`scripts/make-dmg.sh build/PaperFlow.app 8.0.0` packs the app into `dist/PaperFlow-8.0.0.dmg` with an Applications shortcut and a SHA-256 file. Pushing a tag such as `v8.0.0` runs the `release` workflow on a macOS 26 runner and attaches the DMG to a GitHub Release.

## Architecture

Two processes: **PaperFlow**, the settings window, which plays nothing, and the nested **PaperFlowService**, which owns playback, the lock screen, rotation timers, the Unix socket and `state.json`. The window sends commands to the service over the socket. Details: [ARCHITECTURE.md](ARCHITECTURE.md). The Swift and Rust version lives on the `main` branch.

## FAQ

**Does Wallpaper Engine work on Mac?** Not officially. PaperFlow is a native alternative that plays Wallpaper Engine *video* and *scene* wallpapers natively on macOS. Web and application wallpapers are not supported. See the [Wallpaper Engine on Mac guide](https://paperflowmac.vercel.app/wallpaper-engine-on-mac).

**Do I need Wallpaper Engine or Steam?** Local videos need neither. Workshop downloads use Valve's SteamCMD with your own Steam account, and the Steam Setup page walks you through it.

**Does it drain the battery?** Videos use `AVPlayer`. Scenes only render while something changes, and you can cap FPS, lower render scale or pause on battery.

**Can I use a live wallpaper on the lock screen?** Yes, with a video on macOS 26 or later. Scenes are baked into a short looping video first. On macOS 15 you get a still frame.

**Why does macOS warn about the app?** It is signed ad hoc, not notarized. See [Install](#install).

## Disclaimer

Not affiliated with Valve or Wallpaper Engine. Downloads use Valve's own SteamCMD with your own account, for personal use on your Mac. Workshop items belong to their creators; do not redistribute them.

## License

[MIT](LICENSE)
