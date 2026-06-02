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
- Blocks are counted locally.
- Selling starts after `1800` locally-counted blocks.
- Selling flow: select compass, right-click, click the money bag with the dollar sign under the blue campfire, close the menu, then return to shears.
- Sponge-like yellow blocks are treated as priority targets.
- Silverfish-like gray targets trigger sword combat at `10 CPS` for a short burst.

## Requirements

- Python `3.11` or newer. Python 3.11 is a good target for this bot.
- Windows 11 for real keyboard/mouse automation.

## Install

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run safely first

The default config uses `safety.dry_run: true`, which logs every action without clicking or pressing real keys.

```powershell
python -m minecraft_desktop_bot.main --autostart
```

When dry-run output looks correct, set this in `config.yaml`:

```yaml
safety:
  dry_run: false
```

Then launch Minecraft, join the allowed server, stand in the mine, and run the bot.

## Hotkeys

- `F6`: start;
- `F7`: pause/resume;
- `F8`: stop;
- `F12`: emergency stop.

`Ctrl+C` in the terminal also stops the process.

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
