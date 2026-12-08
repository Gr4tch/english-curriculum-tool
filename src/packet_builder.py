"""
Backwards-compatibility facade for src.curriculum.
All domain logic now lives in src/curriculum/ and src/data/.
"""

from src.curriculum.assembler import (  # noqa: F401
    build_custom_modular_packet,
    build_multi_section_strategy_handout,
    build_standalone_strategy_handout,
    generate_section_packet,
)
from src.curriculum.loader import (  # noqa: F401
    NON_BLUE_SUBHEADINGS_REGEX,
    _build_default_inference_for_section,
    _clean_word_truncate,
    _get_clean_vocab_definition,
    _normalize_inline_text,
    _table_cell_safe,
    build_dynamic_section_knowledge,
    get_section_knowledge,
    load_ch5_knowledge_base,
)
from src.curriculum.packing import (  # noqa: F401
    DEFAULT_SPREAD_STRATEGY_ROTATION,
    LEFT_PAGE_HEADER_OVERHEAD_UNITS,
    MAX_BLOCKS_PER_PAGE,
    PACKED_PAGE_BUDGET_UNITS,
    auto_pack_major_section_spread,
    build_compact_subsection_block,
    build_major_section_spread_pages,
    build_packed_page_content,
    estimate_page_fill_pct,
    estimate_subsection_block_units,
    get_major_section_key,
    get_page_blocks,
    group_sections_by_major,
    merge_tray_pages,
    render_front_cover_page,
    reorder_tray_pages,
    split_block_to_standalone_page,
)
from src.curriculum.registry import (  # noqa: F401
    get_all_registered_codes,
    get_strategy_handler,
    get_strategy_spec,
    validate_strategy_registry,
)
from src.curriculum.strategies.cloze import (  # noqa: F401
    build_whole_section_cloze_content,
    get_section_comprehension_questions,
)
from src.curriculum.strategies.vocab_assessment import (  # noqa: F401
    build_chapter_review_and_assessment,
)

CHAPTER_5_KNOWLEDGE_BASE = load_ch5_knowledge_base()
