"""Backwards-compatibility facade for src.rendering."""

from src.rendering.half_sheet import format_half_sheet_2up  # noqa: F401
from src.rendering.markdown_to_html import (  # noqa: F401
    _convert_markdown_blocks_and_inlines,
    _convert_md_table_to_html,
    format_booklet_for_web,
)
from src.rendering.styles import COMMON_CSS, HALF_SHEET_CSS  # noqa: F401
