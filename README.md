<h1 align="center">
  <img src="assets/figma-icon.svg" alt="Figma" width="38" valign="middle" />
  figforge
</h1>

<p align="center">
  <b>Actively maintained fork of Figma Desktop for Linux</b><br/>
  Maintained by <a href="https://github.com/mhdztr">mhdztr</a>. Continuation of the archived <a href="https://github.com/IliyaBrook/figma-linux">IliyaBrook/figma-linux</a>.<br/>
  Packages the real Electron-based <b>Figma Desktop</b> client with Linux fixes and low-memory defaults.
</p>

<p align="center">
  <a href="https://github.com/mhdztr/figforge/releases/latest"><img src="https://img.shields.io/github/v/release/mhdztr/figforge?style=for-the-badge&label=Release&color=blue" alt="Release" /></a>
  <a href="https://github.com/mhdztr/figforge/releases/tag/v126.13.7"><img src="https://img.shields.io/badge/Figma%20Desktop-126.13.7-1abc9c?style=for-the-badge" alt="Figma Desktop 126.13.7" /></a>
  <img src="https://img.shields.io/badge/Platform-Linux%20x86__64-orange?style=for-the-badge&logo=linux&logoColor=white" alt="Platform" />
  <img src="https://img.shields.io/badge/Display-X11%20%7C%20Wayland-green?style=for-the-badge" alt="Display Server" />
  <img src="https://img.shields.io/badge/Package-AppImage%20%7C%20deb%20%7C%20rpm-purple?style=for-the-badge" alt="Packages" />
</p>

> [!IMPORTANT]
> **Figma ends server support for desktop versions six months after release.** If Figma displays an expiration warning, upgrade to the latest figforge release (`v126.13.7`). This is a server-side version gate, not a Linux client bug. See [ROADMAP.md](ROADMAP.md#1-why-this-project-exists).

figforge extracts the official Figma Desktop Windows installer, patches it for Linux compatibility and a lighter RAM footprint, and packages it as an **AppImage**, **.deb**, or **.rpm**. You get the real desktop client with Figma's name, icon, interface, system tray icon, `figma://` URL handling, MCP server support, native window frames, local fonts, and offline file opening.

## Documentation

- [CHANGELOG.md](CHANGELOG.md): per-release notes, test matrix, checksums, and known issues.
- [ROADMAP.md](ROADMAP.md): strategy, risk register, and the continuous-release model.
- [MAINTENANCE.md](MAINTENANCE.md): per-version runbook covering version watch, patch sentinels, build, test, and release.
- [ATTRIBUTION.md](ATTRIBUTION.md): upstream credit and license continuity.

## Why This Exists

| Feature | figforge | Browser wrappers |
| --- | --- | --- |
| Full Electron desktop client | Yes | No |
| System tray icon + theme following | Yes | No |
| `figma://` URL protocol handler | Yes | No |
| MCP server (`127.0.0.1:3845/mcp`) | Yes | No |
| Native `.fig` file opening | Yes | No |
| Dark mode detection & i18n (7 locales) | Yes | Varies |
| Auto desktop integration | Yes | Manual |
| Allow Duplicate Tabs toggle | Yes | No |
| Built-in local font helper | Yes (no separate agent) | No |
| Linux low-memory defaults | Yes | No |

## Installation

### Option 1: Download a Prebuilt Package

Download the latest AppImage, `.deb`, or `.rpm` from [Releases](https://github.com/mhdztr/figforge/releases). The current tracked build is **Figma Desktop 126.13.7** ([v126.13.7](https://github.com/mhdztr/figforge/releases/tag/v126.13.7), Electron `45.8.0`, Chromium `156.0.8078.149`).

```bash
# AppImage
chmod +x figma-desktop-*.AppImage
./figma-desktop-*.AppImage

# Debian / Ubuntu
sudo apt install ./figma-desktop_*.deb

# Fedora / RHEL
sudo dnf install ./figma-desktop-*.rpm
```

On first launch, the AppImage creates `~/.local/share/applications/figma-desktop-appimage.desktop`, installs the Figma icon, and registers `figma://` links. An `X-Figforge-AppImage=` marker ensures subsequent launches never overwrite custom `Exec` flags.

### Option 2: Build from Source

Prerequisites:

- **Node.js 22.12+** (installed locally into `build/` if missing or older)
- **7z** (`p7zip-full` on Debian/Ubuntu, `7zip` on Fedora)
- **ImageMagick** (`magick` or `convert`)
- **wget** and **curl**

AppImage packaging uses SHA-256-verified `appimagetool` `1.9.1` and Type-2 runtime `20251108`, without requiring FUSE at build time. Normal AppImage launch uses bundled static FUSE support with system `fusermount3` (or `fusermount`). If FUSE is unavailable, launch with `APPIMAGE_EXTRACT_AND_RUN=1 ./figma-desktop-*.AppImage`.

```bash
git clone https://github.com/mhdztr/figforge.git
cd figforge

./build.sh                            # Default AppImage build
./build.sh --build deb                # Debian/Ubuntu package
./build.sh --build rpm                # Fedora/RHEL package
./build.sh --exe /path/FigmaSetup.exe # Build from a local installer
./build.sh --clean no                 # Keep intermediate build files
```

### Makefile Shortcuts

```bash
make build       # Build AppImage (default)
make build-deb   # Build .deb
make build-rpm   # Build .rpm
make run         # Run built AppImage
make run-debug   # Run with FIGMA_DEBUG=1
make check       # Run lint + unit tests
make smoke       # Run AppImage runtime smoke test
make checksums   # Regenerate SHA256SUMS in stable order
make url         # Inspect RELEASES and installer versions
make clean       # Remove build artifacts
```

`build.sh` always treats the version inside the downloaded `FigmaSetup.exe` nupkg as authoritative, even when `RELEASES` lags behind. Inspect a local installer offline with `./figma-version-tool.sh --exe /path/to/FigmaSetup.exe --json`.

## Lightweight Linux & Memory Controls

figforge applies targeted Linux memory optimizations at both build time and launch time:

- **Fewer idle renderers**: skips speculative viewer tab preloading and creates the New Tab page lazily on demand.
- **Deferred tray feed**: keeps the tray icon, right-click menu, theme tracking, and window restore active without loading the hidden `files/feed` webview.
- **Faster tab discarding**: unpinned inactive design tabs discard after 10 minutes instead of 48 hours (checked every minute when 2 or more tabs are open).
- **Lighter font helper**: caches parsed font faces by `mtime`, avoids loopback self-polling, serves `/figma/font-file` from the warm cache, caps the `fc-list` buffer at 8 MiB, and exits the idle font utility worker after 30 seconds.
- **Low-memory Chromium profile**: caps renderer processes (`4` lightweight, `2` aggressive below 8 GiB total or 2.5 GiB available RAM), caps disk/media caches, passes `--js-flags=--optimize-for-size`, and disables unused background features (`SpareRendererForSitePerProcess`, `BackForwardCache`, `Translate`, `OptimizationHints`, `MediaRouter`, and autofill server calls).
- **Leaner packages**: strips dead Windows `.node`/`.dll`/`.exe` binaries, lockfiles, and Electron dev files, replaces the launcher wrapper with `exec` on `.deb`/`.rpm`, gates verbose wrapper logs behind `FIGMA_DEBUG=1`, and caps `launcher.log` at 1 MiB.

### Environment Variables

| Variable | Values / Default | Purpose |
| --- | --- | --- |
| `FIGMA_LOW_MEMORY` | `auto` (default), `1`, `0` | Select automatic low-memory scaling, force aggressive mode, or disable low-memory Chromium flags |
| `FIGMA_RENDERER_LIMIT` | positive integer | Override `--renderer-process-limit` |
| `FIGMA_PRELOAD_TABS` | unset (default), `1` | Re-enable speculative viewer and New Tab preloading |
| `FIGMA_TRAY_FEED` | unset (default), `1` | Load the hidden tray feed notification webview |
| `FIGMA_RENDERER` | `auto` (default), `hardware`, `software` | Force hardware defaults or SwiftShader software OpenGL ES |
| `FIGMA_USE_WAYLAND` | unset (default), `1` | Force native Wayland when `DISPLAY` is also present |
| `FIGMA_USE_X11` | unset (default), `1` | Force XWayland when both Wayland and X11 are available |
| `FIGMA_IGNORE_DRIVER_MISMATCH` | `0` (default), `1` | Keep hardware rendering even if NVIDIA userspace and kernel module differ |
| `FIGMA_FONT_AGENT_URL` | `http://127.0.0.1:44950/figma/font-files` | Override external font agent endpoint |
| `FIGMA_FONT_AGENT_DISABLED` | unset (default), `1` | Disable external font agent lookup |
| `FIGMA_BUILTIN_FONT_AGENT_DISABLED` | unset (default), `1` | Disable built-in localhost font helper |
| `FIGMA_DEBUG` | `0` (default), `1` | Print verbose logs to stdout and open tray notification DevTools |

## Local Fonts, MCP Server & Extra Features

- **Local fonts**: Built-in pure JS scanner (`scripts/font-enum/`) serves system and user fonts through Figma's desktop font APIs and a localhost helper compatible with [neetly/figma-agent-linux](https://github.com/neetly/figma-agent-linux) on `127.0.0.1:44950`. If an external agent already listens on that port, figforge leaves it alone and queries it in the background.
- **MCP server**: Exposed while Figma Desktop is running at `http://127.0.0.1:3845/mcp` for MCP-compatible editors and tools.
- **Allow Duplicate Tabs**: Right-click the system tray icon and toggle **Allow Duplicate Tabs** to open the same file in multiple tabs simultaneously.

## Display Server Support

| Environment | Default behavior |
| --- | --- |
| **X11** | Runs natively; falls back to SwiftShader if GLX is confirmed missing |
| **Wayland** | Uses XWayland when `DISPLAY` is set for compatibility |
| **Wayland (native)** | Enabled automatically when `DISPLAY` is absent, or with `FIGMA_USE_WAYLAND=1` |

Software mode passes `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader` so WebGL stays available on Chromium 126+.

## Architecture

```text
figforge/
  build.sh                       # Main download, patch, and package orchestrator
  Makefile                       # Build, run, verify, and checksum shortcuts
  figma-version-tool.sh          # Compare RELEASES vs FigmaSetup.exe versions
  scripts/
    frame-fix-wrapper.js         # BrowserWindow patch for native frames and UA
    figma-native-stub.js         # JS stubs for Windows/macOS native addons
    font-enum/                   # Pure JS TTF/OTF/TTC scanner with mtime cache
    launcher-common.sh           # Shared display, renderer, memory, and stability logic
    check-version-drift.sh       # Upstream drift check used by CI
    release-checksums.sh         # Deterministic SHA256SUMS generator
    appimage-toolchain.sh        # SHA-256-verified appimagetool + runtime fetcher
    build-appimage.sh            # AppImage packaging
    build-deb-package.sh         # Debian packaging
    build-rpm-package.sh         # RPM packaging
  .github/workflows/
    version-watch.yml            # Daily upstream version drift check
    release-matrix.yml           # AppImage, deb, and rpm release builds
    font-enum-tests.yml          # Font parser and cache unit tests
    installer-update-tests.yml   # Build, patch, launcher, and smoke tests
```

## Troubleshooting

Startup logs are written to `~/.cache/figma-desktop-linux/launcher.log` (capped at 1 MiB). Run with `FIGMA_DEBUG=1` or `make run-debug` to mirror logs to stdout. Press `Alt` to toggle the hidden menu bar, `Ctrl+Alt+I` for active-tab DevTools, or `Shift+Ctrl+Alt+I` for shell DevTools.

### Crashes right after an NVIDIA driver update

Upgrading NVIDIA userspace packages without rebooting leaves the loaded kernel module on an older version, causing Electron to abort with `SIGBUS`. Confirm with:

```bash
cat /proc/driver/nvidia/version
nvidia-smi --query-gpu=driver_version --format=csv,noheader
journalctl -k -b -1 | grep 'API mismatch'
```

figforge detects this mismatch and starts in software mode until you reboot. Override with `FIGMA_IGNORE_DRIVER_MISMATCH=1`. On hybrid laptops, turn off **Prefer high performance GPU** in Figma settings if crashes persist.

### Closing under memory pressure

If `journalctl -k | grep -i 'out of memory'` shows `Killed process ... (electron)`, the kernel OOM killer reclaimed a renderer (`oom_score_adj=300`). figforge logs a `Memory pressure warning` when under 1.5 GiB is available and reports whether swap is configured. Adding zram (`zram-generator` on Arch/Fedora, `zram-tools` on Debian/Ubuntu) helps absorb spikes.

## Known Limitations

- **No auto-updates**: Squirrel updates are Windows-only; upgrade by installing or rebuilding a newer release.
- **No eyedropper tool**: Native screen capture (`bindings.node`) is stubbed on Linux.
- **x86_64 only**: Figma's Windows installer is x86_64-only.
- **No font preview endpoint**: Fonts load normally, but `/figma/font-preview` returns 404.

## Contributors

- **[@mhdztr](https://github.com/mhdztr)**: maintainer of figforge since 2026-11-23.
- **Upstream contributors**: [IliyaBrook](https://github.com/IliyaBrook) and the original contributors built the project this fork continues; their history is preserved.

See the [Contributors graph](https://github.com/mhdztr/figforge/graphs/contributors) for the full history.

## License

This project provides build tooling only. Figma Desktop is proprietary software owned by Figma, Inc. By using this project you agree to [Figma's Terms of Service](https://www.figma.com/tos/). The original license notice from [IliyaBrook/figma-linux](https://github.com/IliyaBrook/figma-linux) remains in force; see [ATTRIBUTION.md](ATTRIBUTION.md).
