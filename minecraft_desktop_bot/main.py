from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console

from .bot import MinecraftDesktopBot
from .config import BotConfig, load_config


def _with_dry_run(config: BotConfig, dry_run: bool | None) -> BotConfig:
    if dry_run is None:
        return config
    return config.model_copy(update={"safety": config.safety.model_copy(update={"dry_run": dry_run})})


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option(
    "--config",
    "config_path",
    default="config.yaml",
    show_default=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option("--autostart", is_flag=True, help="Start farming immediately instead of waiting for the start hotkey.")
@click.option("--live", "dry_run_override", flag_value=False, default=None, help="Send real keyboard/mouse input, ignoring safety.dry_run.")
@click.option("--dry-run", "dry_run_override", flag_value=True, help="Only print actions, ignoring safety.dry_run.")
def main(config_path: Path, autostart: bool, dry_run_override: bool | None) -> None:
    """Run the Minecraft desktop bot MVP."""
    console = Console()
    config = _with_dry_run(load_config(config_path), dry_run_override)
    bot = MinecraftDesktopBot(config=config, console=console)
    bot.run_forever(autostart=autostart)


if __name__ == "__main__":
    main()
