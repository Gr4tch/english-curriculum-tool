"""Localization (i18n) and strategy registry parity tests."""

from src.i18n import (
    SPANISH_STRATEGY_NAMES,
    get_localized_essential_question,
    t,
)
from src.packet_builder import validate_strategy_registry


def test_strategy_registry_has_zero_errors():
    errors = validate_strategy_registry()
    assert errors == []


def test_di_algo_spelling_in_spanish_names():
    assert SPANISH_STRATEGY_NAMES.get("Say Something!") == "¡Di algo! (Reacción por subtítulo)"


def test_spanish_essential_question_for_ch5():
    eq = get_localized_essential_question(5, default_eq="Fallback EQ", lang="es")
    assert eq != "Fallback EQ"
    assert "¿" in eq


def test_t_never_leaks_raw_placeholder_on_missing_args():
    rendered = t("sidebar_chapter_badge", lang="en")
    assert "{ch}" not in rendered
    assert "{title}" not in rendered
