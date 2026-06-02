from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Protocol

from rich.console import Console


class MouseKeyboardBackend(Protocol):
    def press(self, key: str) -> None: ...
    def key_down(self, key: str) -> None: ...
    def key_up(self, key: str) -> None: ...
    def click(self, x: int | None = None, y: int | None = None, button: str = "left") -> None: ...
    def mouse_down(self, button: str = "left") -> None: ...
    def mouse_up(self, button: str = "left") -> None: ...
    def move_to(self, x: int, y: int) -> None: ...


@dataclass
class PyAutoGuiBackend:
    def __post_init__(self) -> None:
        import pyautogui

        pyautogui.FAILSAFE = True
        self._pg = pyautogui

    def press(self, key: str) -> None:
        self._pg.press(key)

    def key_down(self, key: str) -> None:
        self._pg.keyDown(key)

    def key_up(self, key: str) -> None:
        self._pg.keyUp(key)

    def click(self, x: int | None = None, y: int | None = None, button: str = "left") -> None:
        self._pg.click(x=x, y=y, button=button)

    def mouse_down(self, button: str = "left") -> None:
        self._pg.mouseDown(button=button)

    def mouse_up(self, button: str = "left") -> None:
        self._pg.mouseUp(button=button)

    def move_to(self, x: int, y: int) -> None:
        self._pg.moveTo(x, y)


@dataclass
class InputController:
    dry_run: bool
    console: Console
    backend: MouseKeyboardBackend | None = None

    def __post_init__(self) -> None:
        if self.backend is None and not self.dry_run:
            self.backend = PyAutoGuiBackend()

    def _log_or_run(self, message: str, action: callable) -> None:
        if self.dry_run:
            self.console.log(f"[yellow]DRY-RUN[/yellow] {message}")
            return
        action()

    def press_slot(self, slot: int) -> None:
        self.press(str(slot))

    def press(self, key: str) -> None:
        self._log_or_run(f"press {key}", lambda: self.backend.press(key))  # type: ignore[union-attr]

    def hold(self, key: str, duration_ms: int) -> None:
        def action() -> None:
            assert self.backend is not None
            self.backend.key_down(key)
            time.sleep(duration_ms / 1000)
            self.backend.key_up(key)

        self._log_or_run(f"hold {key} for {duration_ms}ms", action)
        if self.dry_run:
            time.sleep(duration_ms / 1000)

    def hold_mouse(self, button: str, duration_ms: int) -> None:
        def action() -> None:
            assert self.backend is not None
            self.backend.mouse_down(button)
            time.sleep(duration_ms / 1000)
            self.backend.mouse_up(button)

        self._log_or_run(f"hold mouse {button} for {duration_ms}ms", action)
        if self.dry_run:
            time.sleep(duration_ms / 1000)

    def click(self, button: str = "left") -> None:
        self._log_or_run(f"{button} click", lambda: self.backend.click(button=button))  # type: ignore[union-attr]

    def click_at(self, x: int, y: int, button: str = "left") -> None:
        def action() -> None:
            assert self.backend is not None
            self.backend.move_to(x, y)
            self.backend.click(x=x, y=y, button=button)

        self._log_or_run(f"{button} click at ({x}, {y})", action)

    def left_clicks_for(self, seconds: float, cps: int) -> None:
        interval = 1 / cps
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.click("left")
            time.sleep(interval)
