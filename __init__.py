from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Callable

from mods_base import Game, Library, build_mod, hook
from unrealsdk import logging
from unrealsdk.hooks import Type


@dataclass
class _Timer:
    id: str
    callback: Callable[..., Any]
    interval: float
    loop: bool
    args: tuple
    kwargs: dict
    auto_pause: bool
    remaining: float = 0.0
    started_at: float = 0.0
    paused: bool = False
    alive: bool = True
    handle: threading.Timer | None = None


_timers: dict[str, _Timer] = {}
_auto_counter = 0


def _next_id() -> str:
    global _auto_counter
    _auto_counter += 1
    return f"timer_{_auto_counter}"


def _schedule(timer: _Timer, delay: float) -> None:
    timer.started_at = time.monotonic()
    handle = threading.Timer(delay, _fire, args=(timer.id,))
    handle.daemon = True
    timer.handle = handle
    handle.start()


def _fire(tid: str) -> None:
    timer = _timers.get(tid)
    if timer is None or not timer.alive or timer.paused:
        return
    try:
        timer.callback(*timer.args, **timer.kwargs)
    except Exception as e:
        logging.dev_warning(f"[timer_lib] timer '{timer.id}' callback error: {e!r}")

    if timer.loop and timer.alive:
        _schedule(timer, timer.interval)
    else:
        timer.alive = False
        _timers.pop(tid, None)


def set_timer(
    callback: Callable[..., Any],
    interval: float,
    *,
    auto_pause: bool,
    loop: bool = False,
    identifier: str | None = None,
    args: tuple = (),
    kwargs: dict | None = None,
) -> str:
    if interval <= 0:
        raise ValueError("timer interval must be > 0")

    tid = identifier or _next_id()
    timer = _Timer(
        id=tid, callback=callback, interval=float(interval), loop=loop,
        args=tuple(args), kwargs=dict(kwargs or {}), auto_pause=auto_pause,
    )
    _timers[tid] = timer
    _schedule(timer, interval)
    return tid


def set_timeout(callback, delay, *, auto_pause: bool, **kw) -> str:
    return set_timer(callback, delay, auto_pause=auto_pause, loop=False, **kw)


def set_interval(callback, interval, *, auto_pause: bool, **kw) -> str:
    return set_timer(callback, interval, auto_pause=auto_pause, loop=True, **kw)


def clear(identifier: str) -> bool:
    timer = _timers.pop(identifier, None)
    if timer is None:
        return False
    timer.alive = False
    if timer.handle is not None:
        timer.handle.cancel()
    return True


def has(identifier: str) -> bool:
    return identifier in _timers


def pause(identifier: str) -> bool:
    timer = _timers.get(identifier)
    if timer is None or timer.paused:
        return False
    if timer.handle is not None:
        timer.handle.cancel()
    timer.remaining = max(0.0, timer.interval - (time.monotonic() - timer.started_at))
    timer.paused = True
    return True


def resume(identifier: str) -> bool:
    timer = _timers.get(identifier)
    if timer is None or not timer.paused:
        return False
    timer.paused = False
    _schedule(timer, timer.remaining)
    return True


def pause_all() -> None:
    for tid, timer in _timers.items():
        if timer.auto_pause:
            pause(tid)


def resume_all() -> None:
    for tid, timer in _timers.items():
        if timer.auto_pause:
            resume(tid)


_pause_reasons: set[str] = set()


def _set_reason(reason: str, active: bool) -> None:
    (_pause_reasons.add if active else _pause_reasons.discard)(reason)
    (pause_all if _pause_reasons else resume_all)()


@hook("/Script/Engine.GameplayStatics:SetGamePaused", Type.POST)
def _on_engine_pause(_obj, args, _ret, _func) -> None:
    _set_reason("engine", args.bPaused)


_on_menu_open = None

match Game.get_current():
    case Game.BL3 | Game.WL:
        @hook("/Script/OakGame.OakCharacter_Player:ServerSetHasMenuOpen", Type.POST)
        def _on_menu_open(_obj, args, _ret, _func) -> None:
            _set_reason("menu", args.bNewValue)
    case Game.BL4:
        @hook(
            "/Game/PlayerCharacters/_Shared/GBXScripts/Script_Echo4.Script_Echo4_C:"
            "GbxActorScriptEvt__OnIsAnyMenuOpen",
            Type.POST,
        )
        def _on_menu_open(_obj, args, _ret, _func) -> None:
            _set_reason("menu", args.bIsAnyMenyOpen)


_hooks = [_on_engine_pause] + ([_on_menu_open] if _on_menu_open is not None else [])

mod = build_mod(
    cls=Library,
    supported_games=Game.BL3 | Game.WL | Game.BL4,
    hooks=_hooks,
)
