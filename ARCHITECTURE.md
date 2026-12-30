# Architecture

PaperFlow is one app bundle with two running programs, both written in Blood (`src/`):

- **PaperFlow.app** (`pf.app.main`): the settings window. It reads the library, edits settings, drives Steam Workshop downloads and sends commands to the service. It never plays a wallpaper.
- **PaperFlowService.app** (`pf.service.main`), nested at `Contents/Library/LoginItems/`: owns playback, the lock screen, rotation timers, the menu bar item, the Unix socket and `state.json`.

```mermaid
flowchart LR
    subgraph APP["PaperFlow.app"]
        VIEW["view · moves · model<br/>window and actions"]
        WORK["errands · valve<br/>network, SteamCMD, files"]
        LINE["line<br/>talks to the service"]
        VIEW --> WORK
        VIEW --> LINE
    end
    subgraph SERVICE["PaperFlowService.app"]
        DOOR["door<br/>socket"] --> BOSS["boss<br/>what plays where, rotation, power rules"]
        MENU["menu<br/>menu bar"] --> BOSS
        BOSS --> VIDEO["video<br/>AVPlayer"]
        BOSS --> LOCK["lock · film<br/>lock screen"]
        BOSS -->|messages| PLAYER["scene.player<br/>render thread"]
    end
    LINE -->|Unix socket| DOOR
    BOSS --> STATE[("state.json")]
    STATE -.->|read on launch| VIEW
```

## Source layout

| Folder | What is in it |
|---|---|
| `src/core` | The saved state and its file, shared by both programs |
| `src/scene` | The scene renderer: packages (`vfs`), textures (`tex`), `scene.json` (`scene`), shaders (`preprocess`, `translate`, `program`), the frame (`engine`), `particles`, `puppet`, `text`, `sound`, SceneScript (`script`, `prelude`, `live`), the audio tap (`ears`) and the render thread (`player`) |
| `src/gpu` | Metal: pipelines, textures, render passes and our own shaders |
| `src/mac` | The macOS calls both programs need |
| `src/service` | The background service |
| `src/app` | The settings window, Workshop search and SteamCMD |
| `src/tools.blood` | Developer tools: render a scene to a picture, measure it, print a translated shader |

The window toolkit (`ui`) and the pseudo-terminal (`pty`) are packages that come with Blood. They contain a little Objective-C and C of their own; this repository has none.

## The socket

- Path: `~/Library/Application Support/LiveWallpaper/service.sock`, or `/tmp/lw-<uid>/service.sock` when that is too long for a socket address. Permissions are `0600`.
- Each message is a 4-byte big-endian length followed by JSON. The window sends commands; the service pushes its status to every connected window.
- Only one service runs: a second one exits when a live one answers.
- NSXPC was not used because launchd would not start the ad-hoc-signed nested service (`spawn failed, EX_CONFIG`).

## Files

| File | Written by | Purpose |
|---|---|---|
| `state.json` | service | Library, selections, playlists, scene options and power settings |
| `agent.json` | service | What to resume, and how to put the lock screen back |
| `Library/{id}/lock-{W}x{H}.mov` and `.json` | service | A scene's lock-screen loop for one screen size, and when it is out of date |
| `Library/{id}/project.json` | Workshop import | The scene's own description, read by both programs |

## Scenes

The render thread owns the Metal device and the scene; the service only sends it messages. It sleeps unless the scene is playing, visible and moving. The frame rate is the smallest of the scene's setting, the cap and the battery rule. While the screen is locked nothing is drawn and sounds stop.

For the lock screen a scene is recorded once, off screen, as a 10 second HEVC loop at 30 fps, and that video takes the place of an Apple Aerial. On macOS 15 a still picture is used.

## Network

Every request (Steam's Web API, preview pictures, the update check, the SteamCMD download) goes through macOS's own `/usr/bin/curl` over HTTPS, because Blood's TLS package is not audited yet. A Steam API key is handed to curl on its standard input, never on the command line. curl does not follow the proxy set in System Settings.

SteamCMD runs in a pseudo-terminal. The password and Steam Guard code are written only while echo is off, are never stored, and are cut from anything shown.

## Limits

- Scene support is partial: unsupported shaders, 3D models and lights are reported as warnings.
- All displays show the same scene.
- The app is signed ad hoc and not notarized.

## Licensing

MIT, see `LICENSE`. [docs/RENDERER-NOTES.md](docs/RENDERER-NOTES.md) records which outside projects informed which parts of the renderer.
