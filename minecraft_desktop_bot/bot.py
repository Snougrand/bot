from __future__ import annotations

import enum
import importlib
import importlib.util
import signal
import time
from dataclasses import dataclass, field

from rich.console import Console

from .config import BotConfig
from .input_control import InputController
from .screen import ScreenCapture
from .vision import Vision


class BotState(str, enum.Enum):
    IDLE = "idle"
    FARMING = "farming"
    SPONGE_PRIORITY = "sponge_priority"
    COMBAT = "combat"
    SELLING = "selling"
    PAUSED = "paused"
    STOPPED = "stopped"


@dataclass
class RuntimeStats:
    blocks_farmed: int = 0
    current_row_block: int = 0
    current_row: int = 0
    moving_right: bool = True
    started_at: float = field(default_factory=time.monotonic)
    last_combat_at: float = 0.0
    lane_started_at: float = field(default_factory=time.monotonic)
    camera_sweep_direction: int = 1
    active_strafe_key: str | None = None


@dataclass
class MinecraftDesktopBot:
    config: BotConfig
    console: Console = field(default_factory=Console)
    state: BotState = BotState.IDLE
    stats: RuntimeStats = field(default_factory=RuntimeStats)

    def __post_init__(self) -> None:
        self.input = InputController(self.config.safety.dry_run, self.console)
        self.screen = ScreenCapture(self.config.safety.dry_run)
        self.vision = Vision()
        self._running = False
        self._paused = False
        signal.signal(signal.SIGINT, self._handle_sigint)

    def _handle_sigint(self, *_args: object) -> None:
        self.console.log("[red]SIGINT received, stopping bot[/red]")
        self.stop()

    def install_hotkeys(self) -> None:
        if importlib.util.find_spec("keyboard") is None:
            self.console.log("[yellow]keyboard package is unavailable; hotkeys disabled[/yellow]")
            return
        keyboard = importlib.import_module("keyboard")

        controls = self.config.controls
        keyboard.add_hotkey(controls.start_hotkey, self.start)
        keyboard.add_hotkey(controls.pause_hotkey, self.toggle_pause)
        keyboard.add_hotkey(controls.stop_hotkey, self.stop)
        keyboard.add_hotkey(controls.emergency_stop_hotkey, self.emergency_stop)
        self.console.log(
            "Hotkeys: "
            f"start={controls.start_hotkey}, pause={controls.pause_hotkey}, "
            f"stop={controls.stop_hotkey}, emergency={controls.emergency_stop_hotkey}"
        )

    def start(self) -> None:
        if self._running:
            self.console.log("Bot is already running")
            return
        self._running = True
        self._paused = False
        self.state = BotState.FARMING
        self.stats.started_at = time.monotonic()
        self.console.log("[green]Bot started[/green]")

    def toggle_pause(self) -> None:
        self._paused = not self._paused
        if self._paused:
            self.input.release_all()
            self.stats.active_strafe_key = None
        self.state = BotState.PAUSED if self._paused else BotState.FARMING
        self.console.log(f"Pause toggled: {self._paused}")

    def stop(self) -> None:
        self.input.release_all()
        self.stats.active_strafe_key = None
        self._running = False
        self.state = BotState.STOPPED
        self.console.log("[red]Bot stopped[/red]")

    def emergency_stop(self) -> None:
        self.input.release_all()
        self.stats.active_strafe_key = None
        self._running = False
        self.state = BotState.STOPPED
        self.console.log("[bold red]EMERGENCY STOP[/bold red]")

    def run_forever(self, autostart: bool = False) -> None:
        self.install_hotkeys()
        self.console.print("[bold]Minecraft Desktop Bot MVP[/bold]")
        self.console.print(f"Dry run: [yellow]{self.config.safety.dry_run}[/yellow]")
        if self.config.safety.dry_run:
            self.console.print(
                "[yellow]DRY-RUN is enabled: the bot will only print actions and will not touch Minecraft.[/yellow]"
            )
            self.console.print("Use [bold]--live --autostart[/bold] or set safety.dry_run=false for real input.")
        elif autostart:
            self.console.print("[bold red]LIVE input starts in 3 seconds.[/bold red] Focus Minecraft now.")
            time.sleep(3)
        if not autostart:
            self.console.print("Waiting for start hotkey. Use --autostart if hotkeys do not work in CMD/PowerShell.")
        if autostart:
            self.start()
        try:
            while self.state != BotState.STOPPED:
                if not self._running or self._paused:
                    time.sleep(0.1)
                    continue
                self.tick()
        finally:
            self.input.release_all()

    def tick(self) -> None:
        if self._exceeded_session_limit():
            self.console.log("[yellow]Session limit reached; pausing bot[/yellow]")
            self.toggle_pause()
            return

        if self.config.sell.enabled and self.stats.blocks_farmed >= self.config.sell.threshold_blocks:
            self.sell_blocks()
            return

        if self._should_enter_combat():
            self.fight_silverfish()
            return

        if self._should_prioritize_sponge():
            self.mine_sponge()
            return

        if self.config.farm.movement_pattern == "continuous_sweep":
            self.mine_continuous_sweep()
            return

        self.mine_next_block()

    def _exceeded_session_limit(self) -> bool:
        elapsed_minutes = (time.monotonic() - self.stats.started_at) / 60
        return elapsed_minutes >= self.config.safety.max_continuous_farm_minutes

    def _should_prioritize_sponge(self) -> bool:
        if not self.config.sponge.enabled or not self.config.sponge.priority:
            return False
        frame = self.screen.grab(self.config.sponge.scan_region)
        detection = self.vision.detect_sponge(frame, self.config.sponge)
        if detection.found:
            self.console.log(f"[yellow]Sponge-like yellow block detected, area={detection.area}[/yellow]")
        return detection.found

    def _should_enter_combat(self) -> bool:
        if not self.config.combat.enabled:
            return False
        now = time.monotonic()
        if now - self.stats.last_combat_at < self.config.combat.cooldown_seconds:
            return False
        frame = self.screen.grab(self.config.combat.scan_region)
        detection = self.vision.detect_silverfish_like_gray(frame, self.config.combat)
        if detection.found:
            self.console.log(f"[cyan]Silverfish-like gray target detected, area={detection.area}[/cyan]")
        return detection.found

    def mine_next_block(self) -> None:
        self.state = BotState.FARMING
        self.input.press_slot(self.config.farm.tool_slot)
        before = self.screen.grab()
        self.input.hold_mouse("left", self.config.farm.block_break_ms)
        after = self.screen.grab()
        changed = self.vision.mean_abs_difference(before, after)
        if self.config.farm.count_mode == "timed" or changed >= self.config.farm.visual_change_threshold:
            self.stats.blocks_farmed += 1
        self.console.log(
            f"Farm tick: blocks={self.stats.blocks_farmed}/{self.config.sell.threshold_blocks}, "
            f"visual_change={changed:.2f}"
        )
        self._advance_snake_pattern()

    def mine_continuous_sweep(self) -> None:
        self.state = BotState.FARMING
        farm = self.config.farm
        now = time.monotonic()
        lane_elapsed_ms = (now - self.stats.lane_started_at) * 1000
        if lane_elapsed_ms >= farm.lane_duration_ms:
            self._switch_continuous_lane()

        strafe_key = "d" if self.stats.moving_right else "a"
        if self.stats.active_strafe_key != strafe_key:
            if self.stats.active_strafe_key is not None:
                self.input.key_up(self.stats.active_strafe_key)
            self.input.key_down(strafe_key)
            self.stats.active_strafe_key = strafe_key

        self.input.press_slot(farm.tool_slot)
        self.input.mouse_down("left")
        self._sweep_camera_while_mining()
        self.stats.blocks_farmed += farm.continuous_blocks_per_tick
        self.console.log(
            f"Continuous sweep: blocks≈{self.stats.blocks_farmed}/{self.config.sell.threshold_blocks}, "
            f"strafe={strafe_key}, camera_dir={self.stats.camera_sweep_direction}"
        )

    def _sweep_camera_while_mining(self) -> None:
        farm = self.config.farm
        steps = max(farm.camera_sweep_steps, 1)
        total_dx = farm.camera_sweep_pixels * self.stats.camera_sweep_direction
        dx_per_step = int(total_dx / steps)
        sleep_per_step = farm.sweep_tick_ms / 1000 / steps
        for step in range(steps):
            dy = 0
            if farm.pitch_jitter_pixels:
                dy = farm.pitch_jitter_pixels if step % 2 == 0 else -farm.pitch_jitter_pixels
            self.input.move_relative(dx_per_step, dy)
            time.sleep(sleep_per_step)
        self.stats.camera_sweep_direction *= -1

    def _switch_continuous_lane(self) -> None:
        if self.stats.active_strafe_key is not None:
            self.input.key_up(self.stats.active_strafe_key)
            self.stats.active_strafe_key = None
        self.input.mouse_up("left")
        self.input.hold("w", self.config.farm.forward_step_ms)
        self.stats.moving_right = not self.stats.moving_right
        self.stats.current_row += 1
        self.stats.lane_started_at = time.monotonic()
        if self.stats.current_row >= self.config.farm.rows_per_layer:
            self.stats.current_row = 0
            self.console.log("Continuous layer sweep completed; starting another pass")

    def mine_sponge(self) -> None:
        self.input.release_all()
        self.stats.active_strafe_key = None
        self.state = BotState.SPONGE_PRIORITY
        self.input.press_slot(self.config.sponge.tool_slot)
        self.input.hold_mouse("left", max(self.config.farm.block_break_ms, 550))
        self.stats.blocks_farmed += 1
        self.stats.lane_started_at = time.monotonic()
        self.console.log(f"Sponge priority mined; blocks={self.stats.blocks_farmed}")

    def fight_silverfish(self) -> None:
        self.input.release_all()
        self.stats.active_strafe_key = None
        self.state = BotState.COMBAT
        self.stats.last_combat_at = time.monotonic()
        self.input.press_slot(self.config.combat.weapon_slot)
        self.console.log(f"Attacking {self.config.combat.mob} at {self.config.combat.cps} CPS")
        self.input.left_clicks_for(self.config.combat.max_attack_seconds, self.config.combat.cps)
        self.input.press_slot(self.config.farm.tool_slot)
        self.stats.lane_started_at = time.monotonic()
        self.state = BotState.FARMING

    def sell_blocks(self) -> None:
        self.input.release_all()
        self.stats.active_strafe_key = None
        self.state = BotState.SELLING
        sell = self.config.sell
        self.console.log("[green]Selling blocks through compass money bag entry[/green]")
        self.input.press_slot(sell.compass_slot)
        time.sleep(0.1)
        self.input.click("right")
        time.sleep(sell.open_delay_ms / 1000)
        self.input.click_at(sell.money_bag_click.x, sell.money_bag_click.y, "left")
        time.sleep(sell.after_click_delay_ms / 1000)
        if sell.close_menu_after:
            self.input.press("esc")
        self.stats.blocks_farmed = 0
        self.input.press_slot(self.config.farm.tool_slot)
        self.stats.lane_started_at = time.monotonic()
        self.state = BotState.FARMING
        self.console.log("Sell cycle finished; local block counter reset")

    def _advance_snake_pattern(self) -> None:
        self.stats.current_row_block += 1
        if self.stats.current_row_block < self.config.farm.row_blocks:
            self.input.hold("d" if self.stats.moving_right else "a", self.config.farm.strafe_step_ms)
            return

        self.stats.current_row_block = 0
        self.stats.current_row += 1
        self.input.hold("w", self.config.farm.forward_step_ms)
        self.stats.moving_right = not self.stats.moving_right
        if self.stats.current_row >= self.config.farm.rows_per_layer:
            self.stats.current_row = 0
            self.console.log("Layer sweep completed; continuing same pattern")
