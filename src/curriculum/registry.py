"""
Decorator-based Strategy Registry linking strategy codes to their metadata,
layout height profiles, and renderer functions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class StrategySpec:
    code: str
    category: str
    standard: str
    height_units: Tuple[float, float]  # (standard_units, scaffolded_units)
    handler: Callable[..., Any]


_REGISTRY: Dict[str, StrategySpec] = {}


def register_strategy(
    code: str,
    category: str,
    standard: str = "CCSS RH.6-8.2",
    height_units: Tuple[float, float] = (10.0, 11.5),
):
    """Decorator registering a curriculum strategy renderer under its canonical code."""
    def _decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        _REGISTRY[code] = StrategySpec(
            code=code,
            category=category,
            standard=standard,
            height_units=height_units,
            handler=fn,
        )
        return fn
    return _decorator


def get_strategy_spec(code: str) -> Optional[StrategySpec]:
    return _REGISTRY.get(code)


def get_strategy_handler(code: str) -> Optional[Callable[..., Any]]:
    spec = _REGISTRY.get(code)
    return spec.handler if spec else None


def get_all_registered_codes() -> List[str]:
    return sorted(_REGISTRY.keys())


def validate_strategy_registry() -> List[str]:
    """Verifies every tile in ALL_STRATEGY_TILES has a registered handler and Spanish translation."""
    from src.i18n import SPANISH_STRATEGY_NAMES
    from src.strategy_thumbnails import ALL_STRATEGY_TILES

    errors: List[str] = []
    for tile in ALL_STRATEGY_TILES:
        code = tile["code"]
        name = tile["name"]
        if code not in _REGISTRY:
            errors.append(f"Missing registered strategy handler for tile '{code}'.")
        if name not in SPANISH_STRATEGY_NAMES:
            errors.append(f"Missing Spanish translation in SPANISH_STRATEGY_NAMES for '{name}' ({code}).")
    return errors
