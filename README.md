# Bunny's Native Trainer

**0.1.1 · Development preview · For personal use**

Bunny's Native Trainer adds 22 menu entries to [Linux-Native (nativ64)](https://git.gtahub.st/Panzanella/linux-native).
Open the trainer with **RB + D-pad Left** or use **F10** to browse the menu.
You can save ten switches as a preset and load them automatically at startup.

The Python and Qt manager builds a patched runner locally and backs up the
original. You can keep using the normal launcher. No separate overlay, VISE
installation or preload library is required.

> **Back up your data before use.** Changes made during a session can persist.
> Restoring the original runner or resetting the trainer won't undo those changes.

## Compatibility

| Component | Requirement |
| --- | --- |
| Runner | The **extracted nativ64 1.7.1 binary release**. AppImages and other versions are unsupported. |
| Local installation | Build **1.0.2.1** with its original configuration file. The manager verifies the executable's SHA-256 before building. |
| Manager | Linux, Python 3.11 or newer, PySide6 and GNU Patch. Automatic dependency installation is available on Fedora. |
| Build | Several GB of free space and internet access for the upstream toolchain, SDKs and dependencies. |

## Get started on Fedora KDE

1. Close the runner and launcher. Keep your backups and any previous VISE files.
2. [Download the trainer ZIP](https://github.com/bunnypig/Bunnys-Native-Trainer/archive/refs/heads/main.zip)
   and extract it. Open a terminal in the folder containing `start.sh`.
3. If needed, install the GUI and patch tool with `sudo dnf install python3-pyside6 patch`.
   Start the manager as your regular user with `bash start.sh`.
4. In the first field, select the extracted nativ64 folder containing `run.sh` and
   `VERSION`. In the second, select the folder containing the 1.0.2.1 executable
   and its `.config` file. Both fields can point to the same folder.
5. Choose **Check source** to verify the source and patch without touching your installation.
   You can leave the optional archive field blank.
6. Choose **Build & Install**. If the build check reports missing tools, use
   **Install Fedora dependencies**, review the package list and retry. Upgrading from
   0.1.0 uses the same steps.
7. Launch nativ64 as usual. If the trainer is missing, check that your launcher
   profile enables the menu and that no old `NATIV64_RUN` override is active.

By default, the manager enables the trainer page and removes old runner and VISE
overrides from the launcher's Extra variables. It backs up launcher settings
before applying changes. Review the checkboxes first if you use a custom runner.

## Controls

| Action | Controller | Keyboard |
| --- | --- | --- |
| Open the trainer | RB + D-pad Left | F10, then navigate to the last page |
| Move or adjust | D-pad | Arrow keys |
| Select | A | Enter |
| Go back | B | Escape |
| Close the menu | RB + D-pad Left | F10 |

Release the controller buttons after closing the menu. The opening shortcut may
also reach the active application before the next input poll.

## Save and reset presets

- **Save Trainer Settings** records all ten switches for the next launch.
  Changes stay temporary until you save them. One-time actions never repeat at startup.
- **Restore Defaults** turns all switches off and saves that state. It preserves
  bookmarks and launcher settings. If the write fails, the switches still turn off
  for the current session, but the previous preset may load next time.

From the first row, press **Up** once to highlight **Restore Defaults** or twice
to highlight **Save Trainer Settings**. Press **A** or **Enter** to confirm.

To clear the preset manually, close the runner and remove only
`~/.local/state/nativ64-launcher/bunny-trainer-settings.ini`.

## Restore the original runner

Close the runner and launcher, select the same nativ64 folder and choose **Restore original**.
The manager checks the backup and installed runner against its recorded hashes.
It keeps your current launcher settings. To resume an older VISE setup, restore
its runner override separately from your settings backup.

| File or directory | Purpose |
| --- | --- |
| `nativ64-run.bunny-original-1.7.1` beside `nativ64-run` | Original runner backup |
| `~/.local/share/bunnys-native-trainer/backups/` | Launcher configuration backups |
| `~/.local/share/bunnys-native-trainer/logs/` | Operation logs |
| `~/.cache/bunnys-native-trainer/` | Build cache and failed build directories |

The manager follows `XDG_DATA_HOME` and `XDG_CACHE_HOME` when set. It tests the
new runner's startup before replacing the installed runner.

## Source and verification

[The patch](patches/nativ64-1.7.1.patch) contains the Rust and C++ changes.
[The GUI](manager.py) calls [the installer backend](manager_backend.py).
The manager checks all 1,312 source files against the
[SHA-256 manifest](source/manifest-1.7.1.json) before applying the patch with zero fuzz.
It can use a local archive, the [upstream tag archive](https://git.gtahub.st/Panzanella/linux-native/archive/v1.7.1.tar.gz)
or the identical [bundled copy](source/linux-native-v1.7.1.tar.gz). Keep the bundled
archive in place. The manager also reads the launcher's switch definitions from it.

Run these checks as a regular user from the project directory. Both work offline.

```bash
python3 manager_backend.py source-check --offline
python3 tests/test_manager.py
```

See [test results and reproduction steps](TEST-RESULTS.txt) for the controller
and Rust tests. The full Vulkan runner build and live input capture still need
verification on a supported system.

## Credits and license

This independent project builds on [Panzanella's Linux-Native](https://git.gtahub.st/Panzanella/linux-native)
and its contributors' work. The trainer additions are licensed under the
[GNU General Public License, version 3 or later](LICENSE). Handler identifiers
come from letilav0's VISE native map under the [MIT license](licenses/VISE-MIT.txt).

The unmodified Linux-Native source archive retains its original notices and
component licenses. See `linux-native/LICENSES.md` inside the archive for details.
This repository excludes compiled runners and third-party runtime SDKs.
Review the separate SDK terms before redistributing any linked binary.
