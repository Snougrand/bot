from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console

from .bot import MinecraftDesktopBot
from .config import load_config


@click.command()
@click.option("--config", "config_path", default="config.yaml", show_default=True, type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--autostart", is_flag=True, help="Start farming immediately instead of waiting for the start hotkey.")
def main(config_path: Path, autostart: bool) -> None:
    """Run the Minecraft desktop bot MVP."""
    console = Console()
    config = load_config(config_path)
    bot = MinecraftDesktopBot(config=config, console=console)
    bot.run_forever(autostart=autostart)


if __name__ == "__main__":
    main()
