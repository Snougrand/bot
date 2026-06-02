from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, PositiveInt, field_validator


class ResolutionConfig(BaseModel):
    width: PositiveInt = 1920
    height: PositiveInt = 1080


class MinecraftConfig(BaseModel):
    version: str = "Java 1.21.11"
    resolution: ResolutionConfig = Field(default_factory=ResolutionConfig)
    fullscreen: bool = True


class HotbarConfig(BaseModel):
    sword: int = Field(1, ge=1, le=9)
    compass: int = Field(2, ge=1, le=9)
    shears: int = Field(3, ge=1, le=9)
    pickaxe: int = Field(4, ge=1, le=9)
    axe: int = Field(5, ge=1, le=9)
    shovel: int = Field(6, ge=1, le=9)


class ControlsConfig(BaseModel):
    start_hotkey: str = "f6"
    pause_hotkey: str = "f7"
    stop_hotkey: str = "f8"
    emergency_stop_hotkey: str = "f12"


class SafetyConfig(BaseModel):
    dry_run: bool = True
    focus_minecraft_before_actions: bool = False
    pause_if_unknown_screen: bool = True
    max_continuous_farm_minutes: PositiveInt = 30


class FarmConfig(BaseModel):
    enabled: bool = True
    tool_slot: int = Field(3, ge=1, le=9)
    sell_after_blocks: PositiveInt = 1800
    block_break_ms: PositiveInt = 450
    movement_pattern: Literal["snake", "continuous_sweep"] = "continuous_sweep"
    row_blocks: PositiveInt = 16
    rows_per_layer: PositiveInt = 16
    forward_step_ms: PositiveInt = 700
    strafe_step_ms: PositiveInt = 260
    turn_degrees: PositiveInt = 180
    count_mode: Literal["timed", "timed_visual_change"] = "timed_visual_change"
    visual_change_threshold: float = Field(12.0, ge=0.0)
    sweep_tick_ms: PositiveInt = 2200
    lane_duration_ms: PositiveInt = 12000
    camera_sweep_pixels: PositiveInt = 520
    camera_sweep_steps: PositiveInt = 18
    pitch_jitter_pixels: int = Field(35, ge=0)
    continuous_blocks_per_tick: PositiveInt = 6


class RegionConfig(BaseModel):
    left: int = Field(..., ge=0)
    top: int = Field(..., ge=0)
    width: PositiveInt
    height: PositiveInt


class SpongeConfig(BaseModel):
    enabled: bool = True
    priority: bool = True
    tool_slot: int = Field(3, ge=1, le=9)
    color_hsv_min: tuple[int, int, int] = (20, 80, 80)
    color_hsv_max: tuple[int, int, int] = (45, 255, 255)
    min_area_px: PositiveInt = 350
    scan_region: RegionConfig

    @field_validator("color_hsv_min", "color_hsv_max", mode="before")
    @classmethod
    def _to_tuple(cls, value: object) -> tuple[int, int, int]:
        if isinstance(value, list):
            return tuple(value)  # type: ignore[return-value]
        return value  # type: ignore[return-value]


class CombatConfig(BaseModel):
    enabled: bool = True
    mob: str = "silverfish"
    weapon_slot: int = Field(1, ge=1, le=9)
    cps: PositiveInt = 10
    max_attack_seconds: float = Field(4.0, gt=0.0)
    cooldown_seconds: float = Field(1.0, ge=0.0)
    scan_region: RegionConfig
    gray_saturation_max: int = Field(85, ge=0, le=255)
    gray_value_min: int = Field(45, ge=0, le=255)
    min_area_px: PositiveInt = 120


class PointConfig(BaseModel):
    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)


class SellConfig(BaseModel):
    enabled: bool = True
    compass_slot: int = Field(2, ge=1, le=9)
    threshold_blocks: PositiveInt = 1800
    open_delay_ms: PositiveInt = 650
    after_click_delay_ms: PositiveInt = 500
    close_menu_after: bool = True
    click_mode: Literal["coordinate"] = "coordinate"
    money_bag_click: PointConfig


class BotConfig(BaseModel):
    minecraft: MinecraftConfig = Field(default_factory=MinecraftConfig)
    hotbar: HotbarConfig = Field(default_factory=HotbarConfig)
    controls: ControlsConfig = Field(default_factory=ControlsConfig)
    safety: SafetyConfig = Field(default_factory=SafetyConfig)
    farm: FarmConfig
    sponge: SpongeConfig
    combat: CombatConfig
    sell: SellConfig


def load_config(path: str | Path = "config.yaml") -> BotConfig:
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}
    return BotConfig.model_validate(raw)
