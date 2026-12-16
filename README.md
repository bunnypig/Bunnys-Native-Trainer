# Bunny's Native Trainer 0.1.1 — development preview

Standalone extension of nativ64's own Cheats page (F10), pinned to **nativ64 1.7.1**, for single-player use with the reviewed game executable 1.0.2.1. No VISE core, Luau, LD_PRELOAD or second renderer is required. The source modifications compile into nativ64-run. The normal launcher still launches it.

## Start on Fedora KDE

1. Install the official **extracted nativ64 1.7.1 binary release** into your existing folder. Do not remove the earlier VISE trainer files or the backup of your game saves.
2. Close the game and nativ64 launcher. Extract this project anywhere, e.g. Downloads. Open `start.sh` as an executable, or run `bash start.sh` from this folder. If Qt is missing: `sudo dnf install python3-pyside6` (first-time GUI dependency).
3. Choose the extracted nativ64 folder (containing `run.sh` and `VERSION`, normally `~/Games/Linux-Native`) and the game folder containing `MicrosoftGame.config`. They may be the same if the game files are stored there.
4. Optionally select your own original 1.7.1 source archive. Otherwise the manager tries the upstream tag archive and uses the included reviewed snapshot if the request fails or the files do not match. “Check source” checks all 1,312 source files and the patch without building or changing your installation.
5. Click **Build & Install**. If the upstream `build.sh check` reports missing tools, use **Install Fedora dependencies** and approve the package installation, then retry. The actual build runs as your normal user. SDKs, tools and Rust dependencies are fetched by the upstream build script; even bundled source is not a fully offline build. Allow enough disk space for the source, compiler outputs, caches and backups.
6. Launch the normal nativ64 launcher. By default the manager enables its existing Cheats switch and removes the old VISE runner override/preload from the launcher's Extra variables, preserving other options and backing up the files. If loading another profile disables Cheats, turn it on again under Sound and game. Do not load an old preset containing a NATIV64_RUN override.

## 0.1.1 changes

- Renames the visible Bookmarks entry and subpage heading to **Teleport**. The internal key and `cheats-bookmarks.ini` filename are unchanged, so saved locations are retained.
- Unlimited stamina now ports the original VISE prevention technique: config flag 540, full stamina, zero depletion and increased recharge on every elected script tick. Disabling restores the sampled flag and default 1.0 depletion/recharge rates (not mission-specific multipliers). The additional handlers are verified before the option is available. Stale handles are discarded on world changes; disable toggles before switching missions/characters.
- **Save Trainer Settings** at the bottom of the Cheats page saves all ten ongoing on/off switches (both god modes and all eight added toggles). Saved values are loaded automatically when the trainer starts; they are applied through the existing verified script tick once the player is ready. Turning a switch on or off does not automatically save it. Only explicitly saved toggles are restored; weather selections, clock edits, spawning, cash, teleports, repairs, and other one-time actions are not replayed.
- **Restore Defaults** at the bottom of the page turns all ten switches off and writes an all-off preset. A write failure is reported; the in-game switches are still turned off. This does not undo one-time changes, modify the game's save files, or change nativ64 graphics/audio settings. It leaves all saved teleport locations intact. Both actions are available with A or Enter; pressing Up at the top of the list wraps to Restore Defaults.
- The preset is separate from the launcher and bookmark files: `~/.local/state/nativ64-launcher/bunny-trainer-settings.ini`. Writes use a temporary file and atomic rename, with strict decoding and an all-off fallback on malformed files. If you wish to disable the saved toggles manually while the game is closed, delete just this preset file.
- Existing 0.1.0 installations can be upgraded with Build & Install; there is no need to restore first or reinstall nativ64.

## Controls

- RB + D-pad Left opens the built-in Bunny Trainer page directly; repeat the chord to close the menu.
- D-pad navigates; hold a direction for repeat. A selects; B returns/closes.
- F10 and keyboard navigation remain available, including the other built-in settings pages.
- The title input is held while the host menu is displayed, and the controller must return to neutral after closing it. The opening chord may briefly reach the game before the window's next poll; this is a preview and the integrated capture must be tested in game.

## First feature migration

Original nativ64 features remain, including health, god mode, vehicle god mode, cash, built-in spawn entries, clock/weather and saved-position/waypoint functions. The patch adds 22 rows: clear wanted level; never wanted; invisibility; infinite ammunition; unlimited stamina; fast running; no ragdoll; freeze clock; slow motion; wanted 1/3/6; vehicle speed boost; clean vehicle; lights on/off; close doors; engine on/off; refill current ammo; Save Trainer Settings; Restore Defaults. The 0.1.0 installation and GUI were reported working in-game; the stamina fix, save/reset controls, and other untested features still require verification. Each extra native is gated by the upstream full game-file SHA-256 check and an embedded-handler-ID check; unavailable entries are not called. Toggles follow the current player, use sampled or documented default restoration values, and may be explicitly saved between sessions. Test on a backed-up single-player save and disable the toggles before switching characters/missions. The original Stage 4.1 expanded vehicle catalog, custom theme palettes, super jump, weapon removal, predefined destinations and several other features are still pending. This uses the upstream UI, not the separate VISE layout.

## Safety and recovery

The installer requires a matching 1.7.1 extracted release and reviewed 1.0.2.1 game digest. It builds in the user cache, performs a no-game runner startup check, creates `nativ64-run.bunny-original-1.7.1` in the runner directory, and atomically replaces `nativ64-run` only after a successful compilation and smoke test. It refuses to overwrite an unexpected runner or invalid backup. No game files or saves are written. The launcher configuration changes are backed up in `~/.local/share/bunnys-native-trainer/backups/` (or XDG_DATA_HOME). Restore original returns the original runner without deleting other settings. If you want to go back to VISE Stage 4.1, restore its previous NATIV64_RUN wrapper from your backup; the manager does not delete VISE files.

Full logs are saved in `~/.local/share/bunnys-native-trainer/logs/`. A failed build retains its workspace under `~/.cache/bunnys-native-trainer/` (or XDG_CACHE_HOME) for inspection; successful builds remove the temporary workspace and retain the Cargo target cache. You can manually remove failed workspaces when nothing is building.

## Version policy and source

This version intentionally supports only 1.7.1. Future releases need a reviewed patch and exact source manifest before compilation. The standalone manager can use the same flow for future compatibility packages; automatic arbitrary-version patching is not implemented. The source downloader uses the official project's conventional tag archive URL; network access to that endpoint could not be verified in the development environment, so a verified 1.7.1 archive is bundled. Source is included for GPL compliance and offline inspection; the original copyright notices and licenses are retained. The separate additions are GPL-3.0-or-later; handler identifiers derive from VISE's MIT-licensed native map (notice in `licenses/VISE-MIT.txt`).

## Development and testing

- `patches/nativ64-1.7.1.patch`: native C++/Rust integration; strict patch check against the bundled source.
- `manager.py`, `manager_backend.py`: Qt GUI and installer backend.
- `python3 tests/test_manager.py`: nine automated tests; uses fake runner fixtures for installation/restore, and real 1.7.1 source for extraction and patch verification.
- `tests/controller.cpp`: compile with a C++20 compiler and `-I<patched-source>/vkx-native/abi`; tests controller combo, input edges, repeat and release.
- `trainer_prefs.rs` contains Rust tests for all 1,024 possible toggle presets, malformed files, atomic replacement and bookmark preservation. These tests are included but cannot be run here without Rust.
- Full native compilation, GUI rendering, integrated capture and gameplay execution have not been tested in the development environment (Rust/Vulkan/SDL3 and PySide6 unavailable).

Optional headless source check: `python3 manager_backend.py source-check --offline`. The GUI is recommended for normal installation. Never run the manager as root; only the explicitly approved Fedora package installation elevates privileges.
