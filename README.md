# Minecraft Desktop Bot MVP

MVP desktop automation bot for Minecraft Java on Windows 11. It controls an already-open Minecraft client by using screen capture plus keyboard/mouse input, so it is meant for single-player worlds, private servers, or public servers where automation is explicitly allowed.

## Current server setup encoded in `config.yaml`

- Minecraft Java `1.21.11`.
- Fullscreen resolution: `1920x1080`.
- Hotbar:
  - slot `1`: sword;
  - slot `2`: compass;
  - slot `3`: shears;
  - future slots are reserved for pickaxe, axe, and shovel.
- The bot farms with shears for now.
- Default farming mode is `continuous_sweep`: it keeps LMB held, strafes across a lane, and moves the camera left/right while mining instead of breaking one block and then making one tiny step.
- Blocks are counted locally.
- Selling starts after `1800` locally-counted blocks.
- Selling flow: select compass, right-click, click the money bag with the dollar sign under the blue campfire, close the menu, then return to shears.
- Sponge-like yellow blocks are treated as priority targets.
- Silverfish-like gray targets trigger sword combat at `10 CPS` for a short burst.

## Requirements

- Python `3.11` or newer. Python 3.11 is a good target for this bot.
- Windows 11 for real keyboard/mouse automation.

## Important: why it may only print in CMD

By default `config.yaml` contains:

```yaml
safety:
  dry_run: true
```

That means the bot is in safe test mode: it **only writes actions to CMD and does not press anything in Minecraft**. To control Minecraft for real, either use `--live` or set `dry_run: false` in `config.yaml`.

Also, if you run the bot without `--autostart`, it waits for the `F6` start hotkey. If global hotkeys do not work on your Windows setup, run it with `--autostart`.

## Easiest Windows install, no `Activate.ps1`

If `.\.venv\Scripts\Activate.ps1` does not run, do not use activation at all. In CMD, from the project folder, run:

```cmd
setup_windows.bat
```

This script creates `.venv` and installs requirements by calling `.venv\Scripts\python.exe` directly.

## Easiest Windows live run

1. Open Minecraft and join the allowed server.
2. Stand in the mine and make sure slots are correct: `1` sword, `2` compass, `3` shears.
3. Double-click:

```cmd
run_live_windows.bat
```

Or run manually:

```cmd
.venv\Scripts\python.exe -m minecraft_desktop_bot.main --live --autostart
```

The live command waits 3 seconds before starting, so click/focus Minecraft during that countdown.

## Safe dry-run test

Dry-run is useful only to check that the program starts and logs actions:

```cmd
.venv\Scripts\python.exe -m minecraft_desktop_bot.main --dry-run --autostart
```

In dry-run mode Minecraft will not move. That is expected.

## PowerShell activation fix, if you still want PowerShell

PowerShell can block `.\.venv\Scripts\Activate.ps1` because of execution policy. Use one of these options:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Or skip activation and run directly:

```powershell
.\.venv\Scripts\python.exe -m minecraft_desktop_bot.main --live --autostart
```

## Hotkeys

- `F6`: start;
- `F7`: pause/resume;
- `F8`: stop;
- `F12`: emergency stop.

`Ctrl+C` in the terminal also stops the process. If hotkeys do not work, use `--autostart` and stop with `Ctrl+C` or move the mouse to a screen corner to trigger PyAutoGUI failsafe.

## Farming behavior

The fast mode is configured in `config.yaml`:

```yaml
farm:
  movement_pattern: "continuous_sweep"
  sweep_tick_ms: 2200
  lane_duration_ms: 12000
  camera_sweep_pixels: 520
  camera_sweep_steps: 18
  pitch_jitter_pixels: 35
  continuous_blocks_per_tick: 6
```

In this mode the bot holds the mining button and the current strafe key, sweeps the camera across nearby blocks, then after `lane_duration_ms` steps forward and mines the next lane in the opposite direction. Increase `camera_sweep_pixels` if the head does not turn enough, increase `lane_duration_ms` for longer rows, and increase `continuous_blocks_per_tick` only if the local counter is too slow compared with real mined blocks.

The older one-block-at-a-time behavior is still available by setting `movement_pattern: "snake"`, but it is much slower.

## Calibration notes

The money bag click target is configured for the provided `1920x1080` fullscreen screenshot:

```yaml
sell:
  money_bag_click:
    x: 960
    y: 478
```

If Minecraft GUI scale changes, recalibrate this point to the center of the dollar money bag in the compass menu.

The sponge and silverfish detectors are intentionally conservative MVP color detectors. Tune the HSV ranges and scan regions in `config.yaml` using screenshots from the actual mine if detection is too weak or too noisy.

## Limitations

- This is an MVP, not a pathfinding mod.
- Fullscreen capture can vary by GPU/driver. If capture fails, try borderless/windowed fullscreen or swap the capture backend in future iterations.
- The local block counter can drift if blocks do not break in the expected time. The `timed_visual_change` mode reduces drift by checking for screen changes.
- The silverfish detector is heuristic and may need tuning with real screenshots.
