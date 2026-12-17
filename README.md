# Bunny's Native Trainer

**[Download the 0.1.7 preview (ZIP)](https://github.com/bunnypig/Bunnys-Native-Trainer/archive/refs/heads/feature/vehicle-spawner.zip)** · [Installation](#get-started-on-fedora-kde) · [Menu guide](#menu-guide) · [Stable 0.1.4](https://github.com/bunnypig/Bunnys-Native-Trainer/releases/tag/v0.1.4)

Bunny's Native Trainer is a personal-use menu for
[Linux-Native (nativ64)](https://git.gtahub.st/Panzanella/linux-native).
Open it with **RB + D-pad Left** or press **F10** and select the last page.

**New in 0.1.7** · Open **Player → Model Changer** and choose
**Restore Jason** or **Restore Lucy** to return to a default character.
[Restore Original](#return-to-a-default-character) is still available.
This preview includes the controller fix from 0.1.6.

To upgrade, close the runner and launcher, extract the preview to a new folder
and run `bash start.sh` there. Choose **Build & Install** once. Saved switches
and teleport bookmarks carry over. The model confirmation screen should
show **Model Changer 0.1.7**.

Open **Vehicle manager → [Vehicle Spawner](#vehicle-spawner)** to browse 234 vehicles
or **Player → [Model Changer](#model-changer)** to switch models.

The Python and Qt manager builds a patched runner locally and backs up the
original. You can keep using the normal launcher. No separate overlay, VISE
installation or preload library is required.

> **Back up your data before use.** Changes made during a session can persist.
> Restoring the original runner or resetting the trainer won't undo those changes.

## Compatibility

| Component | Requirement |
| --- | --- |
| Runner | An **extracted nativ64 binary release** with `run.sh` and `VERSION`. Includes source for 1.7.1 and 1.7.5. Later stable tags are checked automatically. AppImages are unsupported. |
| Local installation | Build **1.0.2.1** with its original configuration file. The manager verifies the executable's SHA-256 before building. |
| Manager | Linux, Python 3.11 or newer, PySide6, curl and GNU Patch. Automatic dependency installation is available on Fedora. |
| Build | Several GB of free space and internet access for the upstream toolchain, SDKs and dependencies. |

## After a nativ64 update

1. Close the launcher and runner. Install the new official binary release as usual.
2. Open this same trainer manager with `bash start.sh`. Select the updated folder
   and check **Detected release**. Leave the optional source archive blank.
3. Keep **Fetch and verify matching upstream source** enabled. Click **Build & Install**.
   The manager checks compatibility first. **Check source** runs those source checks
   separately if you want to check a release without compiling.

The manager runs on demand. You can reuse this download after compatible
updates. It keeps a separate original runner for each version, including
when you update in place. If you have an older modified runner and the
updater left it in place, extract the new official binary release into a
clean folder before building.

For a new stable version, the manager looks up the exact `vX.Y.Z` tag
on the [upstream repository](https://git.gtahub.st/Panzanella/linux-native).
It checks the source against that commit’s file list, content IDs and
executable flags. The first check needs internet access, even if you supply
a local archive. Later checks can use the verified copy in the cache.

If the tag is missing, wait for upstream to publish it. If the patch or a
required interface changes, the manager stops before replacing the runner.
Keep using the official release until a compatible patch is available.
A successful source check alone cannot guarantee runtime compatibility.

## Get started on Fedora KDE

1. Close the runner and launcher. Keep your backups and any previous VISE files.
2. [Download the trainer ZIP](https://github.com/bunnypig/Bunnys-Native-Trainer/archive/refs/heads/feature/vehicle-spawner.zip)
   and extract it. Open a terminal in the folder containing `start.sh`.
3. If needed, install the GUI and patch tool with `sudo dnf install python3-pyside6 patch curl`.
   Start the manager as your regular user with `bash start.sh`.
4. In the first field, select the extracted nativ64 folder containing `run.sh` and
   `VERSION`. In the second, select the folder containing the 1.0.2.1 executable
   and its `.config` file. Both fields can point to the same folder.
5. Choose **Check source** to verify the source and patch without touching your installation.
   You can leave the optional archive field blank.
6. Choose **Build & Install**. If the build check reports missing tools, use
   **Install Fedora dependencies**, review the package list and retry. Follow the same steps
   to upgrade from an earlier version.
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

On 1.7.5, **Start + View** still opens the regular settings menu. The
trainer shortcut takes you directly to the last page.

## Menu guide

Choose a category with **A** or **Enter**. Press **B** or **Escape** to
return to the previous level. At the main menu, Back closes the trainer.

| Category | Commands |
| --- | --- |
| Time and Weather | Change weather, pick a time, advance or freeze the clock, slow motion |
| Wanted | Add or remove a star, set a level, clear it or enable Never wanted |
| Vehicle manager | Vehicle Spawner, five original spawn shortcuts, repairs, protection, speed, cleaning, lights, doors and engine |
| Weapons | Infinite ammunition and refill current ammo |
| Player | Model Changer, health, god mode, cash, teleport, invisibility, stamina, fast running and no ragdoll |

Save Trainer Settings, Restore Defaults and Exit stay on the main menu.
Availability depends on the active session and the runner's build checks.

## Vehicle Spawner

1. Stand on foot in an open area with room for a vehicle about eight metres ahead.
2. Open **Vehicle manager → Vehicle Spawner**. Choose one of 18 categories,
   then select a vehicle. For a first test, try **Super → Progen Emerus**.
3. Check the name on the confirmation screen. Press **A** or **Enter** to
   request it, or **B** or **Escape** to cancel. Stay on foot while it loads.

Use Up and Down to browse. Left and Right jump 12 entries at a time.
The 234 entries follow the Linux VISE Stage 4.1 list. The five original
shortcuts in Vehicle manager work separately.

**Request accepted** means the runner took the request. Look ahead for the
vehicle before trying again. The trainer leaves existing vehicles alone and
keeps you on foot. It never saves a spawn as a startup action.

If the queue stays busy or loading times out, try another location or vehicle.
**Browse only** means the required build checks failed. For troubleshooting,
record the vehicle name and last message from the menu or look for
`Bunny Vehicle Spawner` in the runner log.

## Exit the current session

Save your progress first. From the first trainer row, press **Up** once to
reach the exit entry at the bottom. Select it, release the button, then
press **A** or **Enter** again to exit. Press **B** or **Escape** to cancel.
This sends nativ64 the same request as closing its window. It does not save
your session or close the launcher.

## Model Changer

The catalog includes **2,313 models** in eight categories and **22 Quick Picks**.
The six reserved entries in the source catalog are excluded. The restore
buttons use the actual characters in your session.

1. Back up your data, switch off active toggles and stand on foot in an open area.
2. Open **Player → Model Changer** with **A** or **Enter**.
3. Choose **Quick Picks** or a category. Use Up and Down to browse, or Left
   and Right to jump 12 entries. Select a model, then confirm with **A** or
   **Enter**. Use **B** or **Escape** to cancel.
4. Stay on foot while the model loads. Press **B** or **Escape** to return
   to the category list.

### Return to a default character

Stand on foot in free roam. Open **Player → Model Changer**. From
**Quick Picks**, press **Up** to reach the buttons at the bottom of the list.

| Button | From Quick Picks | What it does |
| --- | --- | --- |
| Restore Jason | Up three times | Return to Jason, including after using a female model. |
| Restore Lucy | Up twice | Return to Lucia, labelled Lucy in this menu. |
| Restore Original | Up once | Return to the character you controlled before the first model change. |

Select the button, then confirm with **A** or **Enter**. Wait for the
restoration message before saving, switching sessions or closing the runner.

When possible, the trainer restores your original character first. If you
chose the other character, the trainer then looks for them in the current
session. They must be loaded and ready to switch. You may arrive at their
location. If they're unavailable, you stay with the restored original.
Try again when the other character is nearby. If the original is gone, the
named buttons can still find a loaded character.

**Restore Defaults** resets the ten switches. It leaves the active model alone.
The trainer never writes model selections to your preset. If the menu says
**Browse only**, the required checks failed and switching is disabled.
If restoration fails, close without saving and return to your backup.

### If a model stalls

Look for **Model Changer 0.1.7** on the confirmation screen. If you see
an older version, close the runner and launcher,
open the new manager and run **Build & Install** again.

The trainer looks for a compatible script before it requests the model.
Keep the session running and stay on foot. Each of the following stages has
an 18-second limit.

| Message | What to do |
| --- | --- |
| Finding a script / Waiting for … | If the search times out, note the reason in parentheses. Try again after the session finishes loading. |
| Streaming … | If streaming times out, try a different entry under Quick Picks. |
| Preparing … | Wait for the creation task to finish. A cancelled task must finish before the next request can start. |

If the problem repeats, include the model name and the exact final message
in your report. The runner also prints each change of stage with the prefix
`Bunny Model Changer`.

## Save and reset presets

- **Save Trainer Settings** records all ten switches for the next launch.
  Changes stay temporary until you save them. One-time actions never repeat at startup.
- **Restore Defaults** turns all switches off and saves that state. It preserves
  bookmarks and launcher settings. If the write fails, the switches still turn off
  for the current session, but the previous preset may load next time.

From the first row, press **Up** twice to highlight **Restore Defaults** or three times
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
| `nativ64-run.bunny-original-X.Y.Z` beside `nativ64-run` | Original runner for that release |
| `~/.local/share/bunnys-native-trainer/backups/` | Launcher configuration backups |
| `~/.local/share/bunnys-native-trainer/logs/` | Operation logs |
| `~/.cache/bunnys-native-trainer/` | Verified sources, build cache and failed build directories |

The manager follows `XDG_DATA_HOME` and `XDG_CACHE_HOME` when set. It tests the
new runner's startup before replacing the installed runner.

## Source and verification

[The common patch](patches/trainer.patch) contains the trainer and its tests.
The manager selects the [native controller integration](patches/controller.patch)
for 1.7.5 and newer versions or the [original controller integration](patches/controller-1.7.1.patch)
for 1.7.1. Both patches must apply with zero fuzz. The manager reads the
launcher switch definitions from the matching source.

[The GUI](manager.py) calls [the installer backend](manager_backend.py).
For the two [bundled releases](source/), the manager verifies every source
file with the matching SHA-256 manifest. The same checks apply to an optional
local source archive. A later release uses the upstream Git tree as described
above. Building runs upstream code as your regular user and may fetch SDKs
and toolchains.

To check the bundled sources and run the manager tests offline, use the
following commands from the trainer folder.

```bash
python3 manager_backend.py source-check --offline --source-version 1.7.1
python3 manager_backend.py source-check --offline --source-version 1.7.5
python3 tests/test_manager.py
```

To check another release, use `python3 manager_backend.py source-check --install-dir /path/to/Linux-Native`.
Restoration uses only the local release record and original backup.

The maintainer confirmed installation and model switching in 0.1.4 on
nativ64 1.7.5, a successful Comet spawn in 0.1.5 and working controller
input in 0.1.6. Live testing of the named restore buttons is pending.
See [test results and reproduction steps](TEST-RESULTS.txt)
for automated checks, known failures and the limits of testing.

## Credits and license

This independent project builds on [Panzanella's Linux-Native](https://git.gtahub.st/Panzanella/linux-native)
and its contributors' work. The trainer additions are licensed under the
[GNU General Public License, version 3 or later](LICENSE). Handler identifiers,
the model switching logic, the vehicle catalog and the vehicle request format
come from letilav0's VISE project under the
[MIT license](licenses/VISE-MIT.txt). VISE's model catalog derives from
ACDevkit/Kerosene's `data/peds.txt` under the [MIT license](licenses/Kerosene-MIT.txt).

Both Linux-Native source archives retain their original notices and
component licenses. See `linux-native/LICENSES.md` inside each archive for details.
This repository excludes compiled runners and third-party runtime SDKs.
Review the separate SDK terms before redistributing any linked binary.
