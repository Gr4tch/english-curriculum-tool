"""Typed domain contracts and enums for the curriculum generation engine."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, TypedDict


class FooterMode(str, Enum):
    POINTS_100 = "points_100"
    POINTS_10 = "points_10"
    STAMP_BOX = "stamp_box"
    GB_POINTS_STAMP = "gb_01_points_stamp"
    GB_BLANK_SCORE = "gb_02_blank_score"
    NONE = "none"

    @classmethod
    def normalize(cls, raw: Optional[str]) -> str:
        val = (raw or "gb_01_points_stamp").strip().lower()
        if val in ("none", ""):
            return "none"
        return val


class SubheadingData(TypedDict, total=False):
    name: str
    gist: str
    cause: str
    effect: str
    say_something_q: str
    cloze_stmt: str
    citation: str


class SectionKnowledge(TypedDict, total=False):
    printed_main_idea: str
    exemplar_central_idea: str
    scaffolded_central_idea_stem: str
    word_bank: List[str]
    subheadings: List[SubheadingData]
    perspectives: Any
    reading_check_a: str
    skill_q2_a: str
    word_meaning_q3_a: str
    critical_viewing_a: str
    inference: Dict[str, Any]


class StrategyRenderContext(TypedDict, total=False):
    section_meta: Dict[str, Any]
    kb: SectionKnowledge
    markdown_text: str
    strategy_category: str
    strategy_code: str
    is_scaffolded: bool
    lang: str
    selected_paragraphs: Optional[List[int]]
    cloze_density: str
    compact: bool


class StrategyRenderResult(TypedDict, total=False):
    student_standard_md: str
    student_scaffolded_md: str
    exemplar_md: str
    section_code: str
    strategy_code: str
    warnings: List[str]


class BlockSpec(TypedDict, total=False):
    section_meta: Dict[str, Any]
    strategy_type: str
    strategy_code: str
    is_scaffolded: bool
    raw_passage_md: str
    cloze_density: str
    selected_paragraphs: Optional[List[int]]


class PageSpec(TypedDict, total=False):
    page_mode: str
    spread_id: str
    spread_side: str
    major_section: str
    blocks: List[BlockSpec]
