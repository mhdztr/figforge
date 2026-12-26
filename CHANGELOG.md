# Changelog

All notable changes to **figforge** are documented here. Each entry tracks one Figma Desktop client release; the app itself remains Figma Desktop, with Figma's name, icon and interface unchanged.

## [126.13.7] - 2026-12-26

New upstream Figma Desktop client (issue #4) paired with Linux memory, startup, and repository cleanup optimizations.

| Component | Version |
| --- | --- |
| Figma Desktop | `126.13.7` |
| Electron | `45.8.0` |
| Chromium | `156.0.8078.149` |

| Artifact | Size | SHA-256 |
| --- | --- | --- |
| `figma-desktop-126.13.7-amd64.AppImage` | 114 MiB | `0e2958b0de33bd0e28d6ca7cad0c683411afc16bdd2e93f6b46bb4fc297a93b1` |
| `figma-desktop_126.13.7_amd64.deb` | 92 MiB | `914e51b7f74a75babc8cc4a9562765b9c68f7ce74a45a066040786d36933737f` |
| `figma-desktop-126.13.7-1.x86_64.rpm` | 96 MiB | `f3f0f99014e40970d7eae1615f662398c1d76fb27ba4eebc9de67b1194ebb40f` |

### Added

- Launcher Linux low-memory profile (`FIGMA_LOW_MEMORY=auto|1|0`, `FIGMA_RENDERER_LIMIT=<N>`): caps renderer processes (4 lightweight, 2 aggressive below 8 GiB total or 2.5 GiB available RAM), caps disk/media caches, passes `--js-flags=--optimize-for-size`, and merges all disabled background Chromium features into a single `--disable-features=...` argument.
- `scripts/tests/no-emdash.test.js` ensures tracked files stay free of em dashes.
- `scripts/tests/native-stub.test.js` verifies parity with all Figma `126.13.7` native binding and `desktop_rust` methods plus utility-process safety.

### Changed

- Deferred speculative viewer tab preloading and background New Tab creation until requested (`FIGMA_PRELOAD_TABS=1` restores eager preloading).
- Deferred hidden tray feed webview navigation unless `FIGMA_TRAY_FEED=1` or `FIGMA_DEBUG=1`; tray icon, right-click menu, dark/light icon theme, and window restore continue to work normally.
- Tuned background tab discarding defaults for Linux from 48 hours to 10 minutes of inactivity (checked every 1 minute when 2 or more tabs exist).
- Font utility worker (`bindings_worker.js`) auto-exits after 30 seconds of inactivity and respawns on demand.
- `scripts/font-enum/` caches parsed font faces by `mtime` with a 2-second coalescing window, caches serialized JSON payloads for default scans, reduces the `fc-list` buffer ceiling from 32 MiB to 8 MiB, and reuses fixed-size header scratch buffers.
- `scripts/figma-native-stub.js` skips Electron imports and HTTP server binding in the utility process, eliminates loopback self-polling when the built-in helper owns port `44950`, checks the warm cache before rescanning on `/figma/font-file`, and unrefs its local HTTP server.
- `.deb` and `.rpm` launchers now use `exec` in normal runs (eliminating an idle parent `bash` process) and mirror `AppRun` behavior when `FIGMA_DEBUG=1`.
- `frame-fix-wrapper.js` gates verbose logs behind `FIGMA_DEBUG=1`; `launcher-common.sh` caps `launcher.log` at 1 MiB.
- Build prunes dead Windows `.node`/`.dll`/`.exe` files from `app.asar.unpacked`, removes runtime-unused lockfiles, and drops Electron dev files (`electron.d.ts`, `install.js`, `README.md`, `default_app.asar`).
- `make check` / `make lint` / `make test` / `make smoke` provide a single local verification entry point; `make checksums` regenerates `SHA256SUMS` in a stable order.
- Build icon processing detects ImageMagick once and accepts either `magick` (ImageMagick 7) or `convert` (v6 compat) without duplicating dependency logic.
- Rebased `TRACKED_VERSION`, patch fixtures, and tests to `126.13.7` (retaining `main-js-126.12.7.txt` for legacy tray regression tests).

### Fixed

- `version-watch.yml` now refreshes the title of an existing open `version-drift` issue alongside its body.
- `scripts/appimage-toolchain.sh` is now executable like the other scripts in `scripts/`.
- `setup_electron_env` now unsets inherited `ELECTRON_RUN_AS_NODE` and `ELECTRON_OZONE_PLATFORM_HINT` so launching from IDE terminals does not start Electron in Node mode.
- Native Linux `handleCommandLineArgs` is guarded to skip `.asar` paths so `app.asar` is no longer passed to `file_import` on startup.
- Removed all em dashes across the repository and GitHub metadata.

### Verified

| Check | Result |
| --- | --- |
| Automated suite | 104 tests: 102 pass, 0 fail, 2 skipped (native `dpkg-deb`/`rpmbuild` absent on host) |
| `bash -n` + `shellcheck -x` | Pass (Docker `koalaman/shellcheck:stable`) |
| AppImage runtime smoke | Pass (`appimage-smoke.sh`) |
| AppImage build | Pass: `126.13.7`, Electron `45.8.0`, 100 extracted / 6 skipped, 7/7 memory patches, `.asar` guard, 30s worker idle exit |
| `.deb` build + install/purge | Pass in fresh `debian:bookworm-slim`; no Windows `.node`/`.dll`/`.exe` or dev files |
| `.rpm` build + install/remove | Pass in fresh `fedora:41`; no Windows `.node`/`.dll`/`.exe` or dev files |
| Live XWayland launch (from `ELECTRON_RUN_AS_NODE=1` shell) | Pass: env unset worked, no `file_import` error, 3 renderers; `bindings_worker.js` exited at ~30s, dropping summed RSS from 1032.8 MiB (10 procs) to 907.5 MiB (9 procs) |
| `SHA256SUMS` | Verified: all three artifacts `OK` |
| GitHub em-dash audit | 0 em dashes remaining across repo, releases, issues, PRs, and discussions |

## [126.12.8-r1] - 2026-12-10

Build-only revision of `126.12.8`; no change to the Figma client, Electron or Chromium. Rebuilt from the published `Figma-126.12.8-full.nupkg` (`sha256:cd70beba…`) because the live installer had already moved to `126.13.5`.

| Artifact | SHA-256 |
| --- | --- |
| AppImage | `33359d10e73c58720781e4426fb8c72d0039e57865c7e464aec407eb9a072af9` |
| deb | `9ee9577d050b93cb9ab9c372f76aa7ff3d72751cbc17de196e8fa743768edd1a` |
| rpm | `0a821c38c831ce1f51be0891edde609f5093d50b2524c1061b5d81100f2a5c42` |

### Added

- Launcher preflight detects a split between the loaded NVIDIA kernel module and the installed userspace GL library, and starts in software rendering with a logged warning until a reboot loads matching versions. `FIGMA_IGNORE_DRIVER_MISMATCH=1` keeps hardware rendering when explicitly requested.
- Launcher logs a memory pressure warning, including whether swap is configured, when less than 1.5 GiB is available. Chromium marks renderers with `oom_score_adj=300`, so an OOM kill previously looked like an application crash.

### Fixed

- Software rendering now passes `--enable-unsafe-swiftshader`. Chromium 126 and later otherwise refuses to fall back to SwiftShader for WebGL, so software mode could start with WebGL unavailable.

### Test matrix

| Check | Result |
| --- | --- |
| Full suite | 92 tests: 90 pass, 0 fail, 2 skipped |
| Launcher suite | 17 tests pass, including driver-mismatch and memory-pressure cases |
| `bash -n` + `shellcheck -x` | Pass |
| AppImage delta | `app.asar` and the Electron binary byte-identical to `v126.12.8`; only `launcher-common.sh` and the AppStream build date changed |
| deb | Installed and removed in a fresh `debian:bookworm-slim`; launcher byte-identical to the repo |
| rpm | Installed and removed in a fresh `fedora:41`; only the standard shebang rewrite differs |
| AppImage runtime smoke | Pass |

## [126.12.8] - 2026-11-30

New upstream Figma Desktop client, detected by the daily version watch on 2026-11-26 (issue #3). The installer-embedded nupkg `Figma-126.12.8-full.nupkg` is authoritative; `RELEASES` still reported `126.11.11` and was ignored as designed.

| Component | Version |
| --- | --- |
| Figma Desktop | `126.12.8` |
| Electron | `44.11.5` |
| Chromium | `152.0.7977.169` |

### Changed

- Rebased `TRACKED_VERSION`, version-pinned fixtures, tests and docs to `126.12.8`. The `126.12.7` fixtures are retained only for the legacy tray-shape regression test.
- Added a durable Contributors section to the README so maintainer credit is visible even when GitHub's lazy sidebar widget does not render.

### Verified

- 85 Node tests (83 pass, 2 skipped), 15 Python tests, `bash -n` and `shellcheck` clean.
- Clean AppImage build from the real `FigmaSetup.exe`: all patch sentinels matched (99 files extracted, 6 skipped); native frames, Linux menu, modern tray, tray-window CSS and upstream argv detection all applied.

## [126.12.7-r2] - 2026-11-23

Build-only revision of `126.12.7`; no change to the Figma client, Electron or Chromium. Artifact checksums were verified from the published release.

| Artifact | SHA-256 |
| --- | --- |
| AppImage | `c9c8bc6f9ecb40d34a22b1ce7b8a139b7ebc722290cb5b500110eb3dfbadf7b2` |
| deb | `6a1417f8940b25b51ec8ed15d52bf4cbeb4b591c9f020a91d9fe5bc9eaf53406` |
| rpm | `09ed48ef9ec1cc95f411dad0572faa62c683f1148ebfd0ee67de169cd9c281bc` |

### Fixed

- **Desktop-entry upgrade path**: entries generated by figforge before `r1` carried no `X-Figforge-AppImage=` marker, so the new launcher treated them as user-managed and left them pointing at the previous AppImage. Such entries are now recognised by their unchanged `Comment`/`StartupWMClass` signature, migrated once to the current path, and given the marker. Custom `Exec` flags are still preserved; genuinely user-owned entries remain untouched.
- Removed the inherited upstream Telegram/OpenClaw workflow, which failed on every issue and discussion event because figforge has neither the secrets nor the self-hosted runner it requires.

### Test matrix

| Check | Result |
| --- | --- |
| Desktop-entry suite | 5 tests pass, including the new legacy-migration case |
| `bash -n` + `shellcheck -x` | Pass |
| Full suite | 84 tests: 82 pass, 0 fail, 2 skipped |
| NVIDIA PRIME offload | Pass: Figma console reports WebGL 2 via ANGLE on RTX 3050 (driver 620.73.04); a document loaded successfully |
| Human verification | Pass: maintainer confirmed the remaining Phase 4 items (Wayland visuals, fonts, drag-and-drop, pinch zoom, eyedropper/font preview, sign-in/logout) in a desktop session; no blocking issues remain |

## [126.12.7-r1] - 2026-11-23

Rebuild of the `126.12.7` client with two Phase 4 fixes. The Figma client, Electron and Chromium versions are unchanged from [126.12.7]; only the figforge build/launcher code differs. Artifact checksums were verified from the published release.

| Artifact | SHA-256 |
| --- | --- |
| AppImage | `b47868013d3723e274e464ecf245f88e87c5b58f9cfa98e13aee0fb1906a8c5f` |
| deb | `c247428ae8b7410a508d42e5c7d69c8e7e90443ddf93c2523f47d6cf8c7a8073` |
| rpm | `36856301503d79e6db4fdc76bb9398b756632585b2184dc138ea91be82f9cf0e` |

### Fixed

- **B9 / upstream #32**: the AppImage no longer rewrites `~/.local/share/applications/figma-desktop-appimage.desktop` on every launch. The generated entry now carries an `X-Figforge-AppImage=` marker; user-edited `Exec` flags (e.g. `--enable-features=Vulkan,WebGPU`) survive restarts and are preserved when the AppImage path changes. A file without our marker is treated as user-managed and left alone.
- **B5 / upstream #36**: the tray icon follows the system light/dark theme on Linux. Figma gated both `isSystemDarkMode()` and the `nativeTheme` update listener behind `process.platform === "win32"`; the build now drops that gate while keeping the existing Linux stub implementation.

### Test matrix

| Check | Result |
| --- | --- |
| Full suite | 83 tests: 81 pass, 0 fail, 2 skipped (deb/rpm host tools absent) |
| New fixture tests | `desktop-integration.test.js` (4), `tray-icon-theme.test.js` (4): regexes are read directly from `build.sh`, so pattern drift fails CI |
| `bash -n` + `shellcheck -x` | Pass |
| Clean AppImage build (`--clean yes`) | Pass: both patches verified inside the extracted `app.asar` and `AppRun` |

## [126.12.7] - 2026-11-23

First tracked release of the maintained fork. The `RELEASES` manifest still advertised `126.11.11`, so the build used the installer-embedded NuGet package as the version authority (see [MAINTENANCE.md](MAINTENANCE.md)).

### Client versions

| Component | Version |
| --- | --- |
| Figma Desktop | `126.12.7` |
| Electron | `44.11.3` (auto-detected from `Figma.exe`) |
| Chromium | `152.0.7977.169` |
| `@electron/asar` (build pin) | `4.2.0` |

### Added

- Continuous-development documentation: [ROADMAP.md](ROADMAP.md), [MAINTENANCE.md](MAINTENANCE.md), [ATTRIBUTION.md](ATTRIBUTION.md).
- Fail-loud patch sentinels for the native-frame, title-bar, Linux menu and `shell.html` injection targets.
- `scripts/tests/patch-sentinels.test.js`: 7 regression tests that guard the guards.
- Linux argv handling is now detected upstream; the legacy patch is skipped automatically when Figma ships native support.
- Tray context-menu patch now accepts both the legacy null-check and the modern `this.electronTray?.popUpContextMenu(...)` shape.

### Fixed

- Bare `"` characters inside bash `node -e "..."` blocks were stripped by the shell, so the tray-window and selector regexes never matched. Embedded quotes are now escaped.
- The tray-window, argv and tray-context patch blocks warned and continued on no-match. They now call `process.exit(1)` and the build propagates failure with `|| exit 1`.
- `patch_app_asar` failure now aborts the build instead of producing a silently broken client.

### Test matrix

| Check | Result |
| --- | --- |
| Clean AppImage build (`--clean yes`) | Pass: `figma-desktop-126.12.7-amd64.AppImage`, 115 MB |
| AppImage SHA-256 | `c4c9e4e37f514186fe26d4887b1790089344c79bd5d93cc8394e756bfbd22d91` |
| deb SHA-256 | `f2fb4afbcea69d040e66bf28b9e6799d75542f0f0412ae789b557b3f8a2e4dfe` |
| rpm SHA-256 | `4fcc87a6a52316ac0c5f018427023d650bfe1312e82e51324dff72eab6a3b27e` |
| Automated suite | 69 tests: 67 pass, 0 fail, 2 skipped (deb/rpm packaging tools absent on this host) |
| `bash -n` on all shell scripts | Pass |
| `shellcheck -x` on build/version/launcher scripts | Pass |
| AppImage runtime smoke | Pass |
| X11 launch | Pass (partial): native-framed `Untitled - Figma` window, non-blank render, 4 renderers, empty stderr |
| Native Wayland launch | Pass (partial): `--ozone-platform=wayland`, 4 renderers, empty stderr |
| `.deb` build + install/purge | Pass: built in `debian:bookworm-slim`, installed and purged in a fresh container |
| `.rpm` build + install/remove | Pass: built in `fedora:41`, installed and removed in a fresh container |
| `SHA256SUMS` | Verified: all three artifacts `OK` |

### Known issues

- Interactive sign-in/logout, fonts, `figma://`, MCP, tray menu and drag-and-drop need a human session; not covered by automated checks.
- Wayland visual regressions #29 (tab bar) and #34 (app-view blanking) were not visually confirmed: no working screenshot portal in the test context.
- Issue #23 (canvas corruption on Fedora 44 / Mesa 26) expected to be resolved by Chromium 152, not yet verified.
- Users on builds older than June 2026 should upgrade before Figma's **15 December** support cutoff. This release tracks the current client; the December notice shown by older builds is a real server-side version gate, so it is deliberately not hidden by a UI patch.

[126.13.7]: https://github.com/mhdztr/figforge/releases/tag/v126.13.7
[126.12.8]: https://github.com/mhdztr/figforge/releases/tag/v126.12.8
[126.12.7-r2]: https://github.com/mhdztr/figforge/releases/tag/v126.12.7-r2
[126.12.7-r1]: https://github.com/mhdztr/figforge/releases/tag/v126.12.7-r1
[126.12.7]: https://github.com/mhdztr/figforge/releases/tag/v126.12.7
