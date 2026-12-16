# Bunny's Native Trainer

**0.1.1 · Development preview · Single-player only**

Bunny's Native Trainer adds 22 entries to the **F10 → Cheats** page in
[Panzanella's Linux-Native (nativ64)](https://git.gtahub.st/Panzanella/linux-native).
Open the trainer directly with **RB + D-pad Left**, save your favorite switches,
and keep using the normal launcher.

The included Python and Qt manager builds a patched runner locally and backs up
the original. You don't need a separate overlay, a VISE installation or a preload library.

> **Back up your saves before playing.** The installer leaves game files and saves
> alone, but the game can save changes made while playing, including money.
> Switch off active toggles before changing characters or missions.

## Compatibility

| Component | Requirement |
| --- | --- |
| Runner | The **extracted 1.7.1 binary release** from [Linux-Native](https://git.gtahub.st/Panzanella/linux-native). AppImages and other versions are unsupported. |
| Game | Your own files for build **1.0.2.1**, including `MicrosoftGame.config`. The manager checks the executable's SHA-256 before building. |
| Manager | Linux, Python 3.11 or newer, PySide6 and GNU Patch. Automatic dependency installation is available on Fedora. |
| Build | Several GB of free space and internet access for the upstream toolchain, SDKs and dependencies. |

## Get started on Fedora KDE

1. Close the game and launcher. Keep your save backup and any previous VISE files.
2. [Download the trainer ZIP](https://github.com/bunnypig/Bunnys-Native-Trainer/archive/refs/heads/main.zip)
   and extract it. Open a terminal in the folder containing `start.sh`.
3. If needed, install the GUI and patch tool with `sudo dnf install python3-pyside6 patch`.
   Start the manager as your regular user with `bash start.sh`.
4. Select the extracted nativ64 folder containing `run.sh` and `VERSION`, then the game folder
   containing `MicrosoftGame.config`. These can be the same directory.
5. Choose **Check source** to verify the source and patch without touching your installation.
   You can leave the optional archive field blank.
6. Choose **Build & Install**. If the build check reports missing tools, use
   **Install Fedora dependencies**, review the package list and retry. Upgrading from
   0.1.0 uses the same steps.
7. Launch nativ64 as usual. If a launcher profile hides the trainer, enable
   **Settings → Sound and game → Cheats** and check for an old `NATIV64_RUN` override.

By default, the manager enables Cheats and removes old runner and VISE overrides
from the launcher's Extra variables. It backs up launcher settings before applying
changes. Review the checkboxes before installing if you use a custom runner.

## Controls

| Action | Controller | Keyboard |
| --- | --- | --- |
| Open or close | RB + D-pad Left | F10, then navigate to the Cheats page |
| Move or adjust | D-pad | Arrow keys |
| Select | A | Enter |
| Go back | B | Escape |

Release the controller buttons after closing the menu. The opening shortcut may
briefly reach the game before the next input poll. In-game input capture still needs testing.

## Trainer features

The built-in health, god modes, cash, vehicle spawning, clock, weather and
saved-position actions remain available. The trainer adds the following controls.

| Group | Added entries |
| --- | --- |
| Player | Invisibility, infinite ammunition, unlimited stamina, fast running, no ragdoll, refill current ammo |
| Wanted level | Clear wanted level, never wanted, set level 1, 3 or 6 |
| Time | Freeze clock, slow motion |
| Vehicle | Speed boost, clean vehicle, headlights on or off, close doors, engine on or off |
| Preferences | Save Trainer Settings, Restore Defaults |

The patch checks the game build and the identifiers of the additional handlers.
An action can be unavailable if its checks fail.

### Changes in 0.1.1

- **Teleport** replaces the Bookmarks label. Your locations stay in `cheats-bookmarks.ini`.
- **Unlimited stamina** now maintains stamina on each eligible script tick. Turning it
  off restores the sampled flag and default depletion and recharge rates. Missions
  with custom rates may need to set those rates again.
- **Save Trainer Settings** records all ten switches, including both god modes.
  They load on the next launch. Switches are saved only when you choose this option.
  One-time actions such as teleports, cash changes and repairs are never replayed.
- **Restore Defaults** turns all switches off and saves that state. It preserves
  teleport locations and launcher settings. If saving fails, the current switches
  still turn off, but the previous preset may load next time.

Press **Up** from the first row to reach Restore Defaults, then **Up** again to save.
To clear a saved preset manually, close the game and remove only
`~/.local/state/nativ64-launcher/bunny-trainer-settings.ini`.

## Restore the original runner

Close the game and launcher, select the same nativ64 folder and choose **Restore original**.
The manager checks the backup and installed runner against its recorded hashes.
It keeps your current launcher settings. To resume an older VISE setup, restore
its runner override separately from your settings backup.

| File or directory | Purpose |
| --- | --- |
| `nativ64-run.bunny-original-1.7.1` beside `nativ64-run` | Original runner backup |
| `~/.local/share/bunnys-native-trainer/backups/` | Launcher configuration backups |
| `~/.local/share/bunnys-native-trainer/logs/` | Operation logs |
| `~/.cache/bunnys-native-trainer/` | Build cache and failed build directories |

The manager follows `XDG_DATA_HOME` and `XDG_CACHE_HOME` when set. It checks the
new runner's startup without a game before replacing the installed runner.

## Source and verification

[The patch](patches/nativ64-1.7.1.patch) contains the Rust and C++ changes.
[The GUI](manager.py) calls [the installer backend](manager_backend.py).
The manager checks all 1,312 source files against the
[SHA-256 manifest](source/manifest-1.7.1.json) before applying the patch with zero fuzz.
It can use a local archive, the [upstream tag archive](https://git.gtahub.st/Panzanella/linux-native/archive/v1.7.1.tar.gz)
or the identical [bundled copy](source/linux-native-v1.7.1.tar.gz). Keep the bundled
archive in place. The manager also reads the launcher's switch definitions from it.

Run these checks as a regular user from the project directory. Neither requires game files.

```bash
python3 manager_backend.py source-check --offline
python3 tests/test_manager.py
```

See [test results and reproduction steps](TEST-RESULTS.txt) for the controller
and Rust tests, including the limits of testing without the game. The full
Vulkan runner build and gameplay in 0.1.1 still need verification.

## Credits and license

This independent project builds on [Panzanella's Linux-Native](https://git.gtahub.st/Panzanella/linux-native)
and its contributors' work. The trainer additions are licensed under the
[GNU General Public License, version 3 or later](LICENSE). Handler identifiers
come from letilav0's VISE native map under the [MIT license](licenses/VISE-MIT.txt).

The unmodified Linux-Native source archive retains its original notices and
component licenses. See `linux-native/LICENSES.md` inside the archive for details.
Game files, compiled runners and third-party runtime SDKs are excluded. Review
the separate SDK terms before redistributing any linked binary.
