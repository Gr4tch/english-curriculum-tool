"""
Worksheet Visual Preview & Exemplar Renderer
Renders crisp, professionally formatted HTML mockups of student worksheets,
authentic 8th-grade exemplars, and scaffolded support boxes.
"""

from typing import Dict, Any, Optional
import re
import textwrap


def _detect_strategy_category(strategy_code: str) -> str:
    if strategy_code.startswith("ci_"):
        return "central_idea"
    elif strategy_code.startswith("pmi_") or strategy_code.startswith("mode_"):
        return "anti_copycat"
    elif strategy_code.startswith("read_") or strategy_code.startswith("ro_"):
        return "reading_organizer"
    elif strategy_code.startswith("twr_"):
        return "twr"
    elif strategy_code.startswith("crit_"):
        return "critical_thinking"
    return "central_idea"


def _dedent_html(fn):
    """Ensures HTML preview strings have zero leading indentation to prevent Markdown code-block interpretation."""
    def wrapper(*args, **kwargs):
        res = fn(*args, **kwargs)
        if isinstance(res, str):
            # Strip all leading/trailing whitespace from every line so no line ever starts with >=4 spaces
            return "\n".join(line.strip() for line in res.splitlines() if line.strip())
        return res
    return wrapper


COMMON_CSS = """
<style>
.ws-container {
    background: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 8px;
    padding: 1.15rem 1.25rem;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: #1e293b;
    line-height: 1.5;
    box-shadow: 0 2px 4px rgba(15, 23, 42, 0.04);
    margin-bottom: 0.75rem;
}
.ws-exemplar-container {
    background: #f0fdf4;
    border: 1.5px solid #86efac;
    border-left: 5px solid #10b981;
    border-radius: 8px;
    padding: 1.15rem 1.25rem;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: #14532d;
    line-height: 1.5;
    box-shadow: 0 2px 4px rgba(16, 185, 129, 0.05);
    margin-bottom: 0.75rem;
}
.ws-scaffold-container {
    background: #eff6ff;
    border: 1.5px solid #bfdbfe;
    border-left: 5px solid #3b82f6;
    border-radius: 8px;
    padding: 0.95rem 1.15rem;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: #1e3a8a;
    line-height: 1.5;
    margin-top: 0.75rem;
}
.ws-title-badge {
    display: inline-block;
    font-size: 0.75rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 0.2rem 0.55rem;
    border-radius: 4px;
    margin-bottom: 0.5rem;
}
.ws-badge-blue { background: #dbeafe; color: #1e3a8a; border: 1px solid #bfdbfe; }
.ws-badge-green { background: #dcfce7; color: #15803d; border: 1px solid #bbf7d0; }
.ws-badge-amber { background: #fef3c7; color: #b45309; border: 1px solid #fde68a; }
.ws-badge-purple { background: #f3e8ff; color: #6b21a8; border: 1px solid #d8b4fe; }

.ws-callout {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #1e3a8a;
    border-radius: 6px;
    padding: 0.75rem 1rem;
    margin: 0.65rem 0;
}
.ws-table {
    width: 100%;
    border-collapse: collapse;
    table-layout: fixed;
    margin: 0.75rem 0;
    font-size: 0.86rem;
}
.ws-table th {
    background: #f1f5f9;
    border: 1px solid #cbd5e1;
    padding: 0.55rem 0.75rem;
    text-align: left;
    font-weight: 700;
    color: #0f172a;
    word-wrap: break-word;
    overflow-wrap: break-word;
}
.ws-table td {
    border: 1px solid #cbd5e1;
    padding: 0.6rem 0.75rem;
    vertical-align: top;
    color: #334155;
    word-wrap: break-word;
    overflow-wrap: break-word;
}
.ws-dotted-line {
    display: block;
    width: 100%;
    border-bottom: 1.5px dotted #94a3b8;
    height: 20px;
    margin: 3px 0 6px 0;
}
.ws-solid-line {
    display: block;
    width: 100%;
    border-bottom: 1.5px solid #64748b;
    height: 22px;
    margin: 4px 0 7px 0;
}
.ws-prompt-fill-row {
    display: flex;
    align-items: flex-end;
    gap: 6px;
    width: 100%;
    margin: 3px 0 6px 0;
}
.ws-prompt-fill-label {
    flex: 0 0 auto;
    line-height: 1.45;
}
.ws-fill-solid {
    flex: 1 1 auto;
    border-bottom: 1.5px solid #64748b;
    min-width: 80px;
    height: 18px;
}
.ws-fill-dotted {
    flex: 1 1 auto;
    border-bottom: 1.5px dotted #94a3b8;
    min-width: 80px;
    height: 18px;
}
.ws-checkbox {
    display: inline-block;
    width: 13px;
    height: 13px;
    border: 1.5px solid #475569;
    border-radius: 2px;
    margin-right: 6px;
    vertical-align: -2px;
    background: #ffffff;
}
.ws-inline-blank {
    display: inline-block;
    border-bottom: 1.5px solid #0f172a;
    min-width: 100px;
    width: 112px;
    margin: 0 4px;
    vertical-align: baseline;
}
.ws-inline-blank-sm {
    min-width: 120px;
    width: 132px;
}
.ws-inline-blank-md {
    min-width: 160px;
    width: 180px;
}
.ws-inline-blank-lg {
    min-width: 230px;
    width: 265px;
    max-width: 100%;
}
.ws-inline-blank-xl {
    min-width: 270px;
    width: 320px;
    max-width: 100%;
}
.ws-inline-dotted {
    display: inline-block;
    border-bottom: 1.5px dotted #94a3b8;
    min-width: 100px;
    width: 120px;
    margin: 0 3px;
    vertical-align: baseline;
}
.ws-student-answer {
    color: #15803d;
    font-weight: 600;
    background: #dcfce7;
    padding: 0.1rem 0.35rem;
    border-radius: 3px;
}

/* Packed Multi-Section 2-Page Spread Layouts */
.ws-packed-page {
    padding: 0.70rem 0.85rem !important;
    line-height: 1.36 !important;
    font-size: 0.83rem !important;
}
.ws-packed-page .ws-title-badge-wrapper {
    margin-bottom: 0.22rem !important;
}
.ws-packed-page .ws-title-badge {
    font-size: 0.72rem !important;
    padding: 0.15rem 0.48rem !important;
    margin-bottom: 0.15rem !important;
}
.ws-packed-page .ws-name-date-row {
    font-size: 0.76rem !important;
    margin-bottom: 0.40rem !important;
    padding-bottom: 0.22rem !important;
}
.ws-packed-blocks-stack {
    display: flex;
    flex-direction: column;
    gap: 0.50rem;
}
.ws-packed-block {
    background: #ffffff;
    border: 1.25px solid #cbd5e1;
    border-left: 4px solid #1e3a8a;
    border-radius: 6px;
    padding: 0.45rem 0.65rem;
    box-sizing: border-box;
    page-break-inside: avoid;
    break-inside: avoid;
}
.ws-packed-block-scaf {
    border-left-color: #d97706;
}
.ws-packed-block-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.5rem;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 0.22rem;
    margin-bottom: 0.35rem;
}
.ws-packed-block-title {
    font-size: 0.86rem;
    font-weight: 800;
    color: #0f172a;
}
.ws-packed-block-pages {
    font-size: 0.75rem;
    font-weight: 600;
    color: #475569;
    margin-left: 0.25rem;
}
.ws-packed-block-strat {
    font-size: 0.73rem;
    font-weight: 600;
    color: #475569;
    white-space: nowrap;
}
.ws-packed-page .ws-callout {
    padding: 0.38rem 0.60rem !important;
    margin: 0.30rem 0 !important;
    font-size: 0.79rem !important;
    line-height: 1.32 !important;
}
.ws-packed-page .ws-table {
    margin: 0.32rem 0 !important;
    font-size: 0.79rem !important;
}
.ws-packed-page .ws-table th {
    padding: 0.30rem 0.48rem !important;
    font-size: 0.76rem !important;
}
.ws-packed-page .ws-table td {
    padding: 0.34rem 0.48rem !important;
    font-size: 0.78rem !important;
    line-height: 1.32 !important;
}
.ws-packed-page .ws-solid-line {
    height: 18px !important;
    margin: 2px 0 4px 0 !important;
}
.ws-packed-page .ws-dotted-line {
    height: 17px !important;
    margin: 2px 0 4px 0 !important;
}
.ws-packed-page .ws-prompt-fill-row {
    margin: 2px 0 4px 0 !important;
}
.ws-packed-page .ws-inline-blank {
    min-width: 82px !important;
    width: 96px !important;
}
.ws-packed-page .ws-inline-blank-md {
    min-width: 118px !important;
    width: 136px !important;
}
.ws-packed-page .ws-inline-blank-lg {
    min-width: 165px !important;
    width: 195px !important;
}
.ws-packed-page .ws-grade-box-wrapper {
    margin: 0.45rem 0 0.05rem 0 !important;
}
.ws-packed-page .ws-grade-box {
    font-size: 0.78rem !important;
    padding: 0.22rem 0.65rem !important;
}

/* Extra-tight density when 3+ subsections share a single Letter page */
.ws-packed-3up {
    padding: 0.50rem 0.70rem !important;
    font-size: 0.76rem !important;
    line-height: 1.26 !important;
}
.ws-packed-3up .ws-packed-blocks-stack {
    gap: 0.34rem !important;
}
.ws-packed-3up .ws-packed-block {
    padding: 0.30rem 0.50rem !important;
}
.ws-packed-3up .ws-packed-block-header {
    padding-bottom: 0.14rem !important;
    margin-bottom: 0.22rem !important;
}
.ws-packed-3up .ws-packed-block-title {
    font-size: 0.80rem !important;
}
.ws-packed-3up .ws-packed-block-pages,
.ws-packed-3up .ws-packed-block-strat {
    font-size: 0.69rem !important;
}
.ws-packed-3up .ws-callout {
    padding: 0.24rem 0.45rem !important;
    margin: 0.18rem 0 !important;
    font-size: 0.73rem !important;
}
.ws-packed-3up .ws-table {
    margin: 0.20rem 0 !important;
    font-size: 0.73rem !important;
}
.ws-packed-3up .ws-table th {
    padding: 0.20rem 0.38rem !important;
    font-size: 0.70rem !important;
}
.ws-packed-3up .ws-table td {
    padding: 0.22rem 0.38rem !important;
    font-size: 0.72rem !important;
    line-height: 1.22 !important;
}
.ws-packed-3up .ws-solid-line {
    height: 15px !important;
    margin: 1px 0 3px 0 !important;
}
.ws-packed-3up .ws-dotted-line {
    height: 14px !important;
    margin: 1px 0 3px 0 !important;
}
.ws-packed-3up .ws-bullet-prompt {
    margin: 0.12rem 0 0.12rem 0.35rem !important;
    line-height: 1.24 !important;
}
.ws-packed-3up .ws-grade-box-wrapper {
    margin: 0.28rem 0 0 0 !important;
}

/* Compact cover page styling when a full chapter booklet has 9+ sections */
.ws-cover-compact {
    padding: 0.60rem 0.80rem !important;
    font-size: 0.77rem !important;
    line-height: 1.28 !important;
}
.ws-cover-compact .ws-table {
    margin: 0.30rem 0 !important;
    font-size: 0.72rem !important;
}
.ws-cover-compact .ws-table th {
    padding: 0.22rem 0.40rem !important;
    font-size: 0.71rem !important;
}
.ws-cover-compact .ws-table td {
    padding: 0.18rem 0.40rem !important;
    font-size: 0.71rem !important;
    line-height: 1.22 !important;
}
.ws-cover-compact .ws-solid-line {
    height: 14px !important;
    margin: 1px 0 2px 0 !important;
}
</style>
"""


@_dedent_html
def render_preview_handout(
    strategy_code: str,
    section_meta: Optional[Dict[str, Any]] = None,
    is_scaffolded: bool = False,
    raw_passage_md: str = "",
) -> str:
    """Renders a realistic, clean printed student worksheet format."""
    if section_meta is not None:
        from src.packet_builder import build_standalone_strategy_handout
        cat_name = _detect_strategy_category(strategy_code)
        handout = build_standalone_strategy_handout(
            section_meta=section_meta,
            strategy_category=cat_name,
            strategy_code=strategy_code,
            markdown_text=raw_passage_md,
            is_scaffolded=is_scaffolded,
        )
        md_text = handout["student_scaffolded_md" if is_scaffolded else "student_standard_md"]
        return format_booklet_for_web(md_text)

    # ── CENTRAL IDEA STRATEGIES (Generic Template Fallback) ──
    if strategy_code == "ci_01_subheading_gist":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">Model Strategy Template • Subheading Gists</div>
            <div style="font-weight: 700; color: #0f172a; margin-bottom: 0.4rem;">Part 1: Subheading Gist Checkpoints</div>
            
            <div style="margin-bottom: 0.75rem;">
                <div style="font-weight: 600; color: #1e3a8a; font-size: 0.88rem;">1. PROBLEMS ARISE (p. 178)</div>
                <div style="font-style: italic; color: #64748b; font-size: 0.82rem;">10-Word Subheading Gist:</div>
                <div class="ws-dotted-line"></div>
                <div class="ws-dotted-line"></div>
            </div>

            <div style="margin-bottom: 0.75rem;">
                <div style="font-weight: 600; color: #1e3a8a; font-size: 0.88rem;">2. SOLDIERS IN THE COLONIES (p. 178)</div>
                <div style="font-style: italic; color: #64748b; font-size: 0.82rem;">10-Word Subheading Gist:</div>
                <div class="ws-dotted-line"></div>
                <div class="ws-dotted-line"></div>
            </div>

            <div style="margin-bottom: 0.75rem;">
                <div style="font-weight: 600; color: #1e3a8a; font-size: 0.88rem;">3. A PROCLAMATION LINE (p. 179)</div>
                <div style="font-style: italic; color: #64748b; font-size: 0.82rem;">10-Word Subheading Gist:</div>
                <div class="ws-dotted-line"></div>
                <div class="ws-dotted-line"></div>
            </div>

            <div style="margin-top: 1rem; padding-top: 0.75rem; border-top: 1px dashed #cbd5e1;">
                <div style="font-weight: 700; color: #0f172a;">Part 2: Whole-Section Central Idea</div>
                <div style="font-style: italic; color: #64748b; font-size: 0.82rem; margin-bottom: 0.35rem;">
                    Combine your 3 gists into 1–2 complete sentences that state the author's overarching point:
                </div>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>
        </div>
        """

    elif strategy_code == "ci_02_box_and_bullets":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">Model Strategy Template • Box & Bullets</div>
            
            <div class="ws-callout" style="border-left: 5px solid #1e3a8a;">
                <div style="font-weight: 700; color: #1e3a8a; font-size: 0.88rem; margin-bottom: 0.25rem;">
                    CENTRAL IDEA BOX (Topic + Author's Overarching Claim)
                </div>
                <div style="font-style: italic; color: #64748b; font-size: 0.80rem; margin-bottom: 0.35rem;">
                    Write the main historical claim that explains the entire 2-page spread:
                </div>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>

            <div style="margin-top: 0.85rem;">
                <div style="font-weight: 700; color: #0f172a; font-size: 0.88rem; margin-bottom: 0.4rem;">
                    Supporting Bullets (Cite 3 specific details from the reading that prove your box):
                </div>
                <div style="margin-bottom: 0.5rem;">
                    <b>• Supporting Detail 1 (p. 180):</b>
                    <div class="ws-dotted-line"></div>
                </div>
                <div style="margin-bottom: 0.5rem;">
                    <b>• Supporting Detail 2 (p. 180):</b>
                    <div class="ws-dotted-line"></div>
                </div>
                <div style="margin-bottom: 0.5rem;">
                    <b>• Supporting Detail 3 (p. 181):</b>
                    <div class="ws-dotted-line"></div>
                </div>
            </div>
        </div>
        """

    elif strategy_code == "ci_03_what_so_what":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">Model Strategy Template • Historical 'What + So What?'</div>
            
            <table class="ws-table">
                <thead>
                    <tr>
                        <th style="width: 28%;">Subheading & Page</th>
                        <th style="width: 36%;">WHAT HAPPENED? (Key Fact)</th>
                        <th style="width: 36%;">SO WHAT? (Why did this matter?)</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><b>1. The Townshend Acts (p. 182)</b></td>
                        <td><div class="ws-dotted-line"></div><div class="ws-dotted-line"></div></td>
                        <td><div class="ws-dotted-line"></div><div class="ws-dotted-line"></div></td>
                    </tr>
                    <tr>
                        <td><b>2. Protests & Boycotts (p. 183)</b></td>
                        <td><div class="ws-dotted-line"></div><div class="ws-dotted-line"></div></td>
                        <td><div class="ws-dotted-line"></div><div class="ws-dotted-line"></div></td>
                    </tr>
                </tbody>
            </table>

            <div style="margin-top: 0.75rem;">
                <b>Central Idea Synthesis:</b> <span style="font-style: italic; color: #64748b;">How did these events shift the relationship between Britain and the colonies?</span>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>
        </div>
        """

    elif strategy_code == "ci_04_cer_paragraph":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">Model Strategy Template • Claim–Evidence–Reasoning Frame</div>
            
            <div class="ws-callout" style="background: #f1f5f9; border-left: 4px solid #0f172a;">
                <b>Focus Question:</b> Why was the Boston Massacre a critical catalyst for the American Revolution?
            </div>

            <div style="margin-bottom: 0.65rem;">
                <b>CLAIM:</b> <span style="font-style: italic; color: #64748b; font-size: 0.82rem;">(State the section's central idea in 1 complete sentence)</span>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>

            <div style="margin-bottom: 0.65rem;">
                <b>EVIDENCE:</b> <span style="font-style: italic; color: #64748b; font-size: 0.82rem;">(Cite 1 specific detail, quote, or event from page 184)</span>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>

            <div style="margin-bottom: 0.65rem;">
                <b>REASONING:</b> <span style="font-style: italic; color: #64748b; font-size: 0.82rem;">(Explain how this evidence proves why colonial attitudes shifted)</span>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>
        </div>
        """

    # ── ANTI-COPYCAT MODES ──
    elif strategy_code == "pmi_01_prove_it":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-amber">Anti-Copycat Mode A • Prove the Textbook's Main Idea</div>

            <div class="ws-callout" style="background: #f8fafc; border-left: 4px solid #1e3a8a;">
                <div style="font-size: 0.75rem; font-weight: 700; color: #1e3a8a; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.2rem;">
                    Textbook Printed Main Idea (p. 178)
                </div>
                <div style="font-style: italic; color: #1e293b; font-size: 0.92rem;">
                    "The British government made new laws that tightened control over the American colonies."
                </div>
            </div>

            <div style="color: #b45309; font-weight: 600; font-size: 0.85rem; margin: 0.65rem 0;">
                <b>Note: DO NOT copy the statement above!</b> Prove that it is true by finding 2 specific historical facts from the reading:
            </div>

            <div style="margin-bottom: 0.65rem;">
                <b>• Proof 1 (from Subheading 1: PROBLEMS ARISE, p. 178):</b>
                <div class="ws-dotted-line"></div>
                <div class="ws-dotted-line"></div>
            </div>

            <div style="margin-bottom: 0.65rem;">
                <b>• Proof 2 (from Subheading 2: SOLDIERS IN THE COLONIES, p. 178):</b>
                <div class="ws-dotted-line"></div>
                <div class="ws-dotted-line"></div>
            </div>
        </div>
        """

    elif strategy_code == "pmi_02_subheading_focus":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-amber">Anti-Copycat Mode B • Subheading Central Ideas</div>

            <div style="font-style: italic; color: #475569; font-size: 0.85rem; margin-bottom: 0.75rem;">
                <i>Notice: The textbook only gave 1 general sentence for the whole spread. Your job is to determine the unprinted Central Idea of each individual subsection:</i>
            </div>

            <div style="margin-bottom: 0.75rem;">
                <b>Subheading 1 Central Idea (PROBLEMS ARISE, p. 178):</b>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>

            <div style="margin-bottom: 0.75rem;">
                <b>Subheading 2 Central Idea (A PROCLAMATION LINE, p. 179):</b>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>

            <div style="margin-top: 0.75rem;">
                <b>Historical Connection:</b> <span style="font-style: italic; color: #64748b;">How did the events in Subheading 1 directly cause the conflict in Subheading 2?</span>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>
        </div>
        """

    elif strategy_code == "pmi_03_upgrade_it":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-amber">Anti-Copycat Mode C • Upgrade the Textbook's Main Idea</div>

            <div class="ws-callout" style="background: #fef2f2; border-left: 4px solid #ef4444;">
                <div style="font-size: 0.75rem; font-weight: 700; color: #991b1b; text-transform: uppercase; margin-bottom: 0.2rem;">
                    Textbook's Basic Main Idea (5th Grade Level)
                </div>
                <div style="font-style: italic; color: #7f1d1d; font-size: 0.92rem;">
                    "Colonists protested British taxes."
                </div>
            </div>

            <div style="font-weight: 700; color: #0f172a; font-size: 0.88rem; margin: 0.65rem 0;">
                UPGRADE CHALLENGE: Rewrite this basic sentence into a mature 8th-grade historical claim.
            </div>
            <div style="font-size: 0.82rem; color: #475569; margin-bottom: 0.5rem;">
                You must include: (1) The specific tax or law, (2) Who resisted, and (3) The specific method of resistance:
            </div>

            <div class="ws-solid-line"></div>
            <div class="ws-solid-line"></div>
        </div>
        """

    # ── ACTIVE READING ORGANIZERS ──
    elif strategy_code == "read_01_cause_effect":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">Text Structure: Historical Cause & Effect</div>
            
            <table class="ws-table">
                <thead>
                    <tr>
                        <th style="width: 50%;">HISTORICAL CAUSE<br><span style="font-weight:400; font-size:0.78rem;">What happened first?</span></th>
                        <th style="width: 50%;">HISTORICAL EFFECT<br><span style="font-weight:400; font-size:0.78rem;">What happened as a result?</span></th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><b>Cause 1:</b> Britain stationed 10,000 soldiers in the colonies and passed the Quartering Act (p. 178).</td>
                        <td><div class="ws-dotted-line"></div><div class="ws-dotted-line"></div></td>
                    </tr>
                    <tr>
                        <td><div class="ws-dotted-line"></div><div class="ws-dotted-line"></div></td>
                        <td><b>Effect 2:</b> Pontiac led Native American attacks on British frontier forts (p. 179).</td>
                    </tr>
                </tbody>
            </table>
        </div>
        """

    elif strategy_code == "read_04_sequence_timeline":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">Text Structure: Chronological Sequence Tracker</div>
            
            <table class="ws-table">
                <thead>
                    <tr>
                        <th style="width: 15%; text-align: center;">ORDER</th>
                        <th style="width: 35%;">HISTORICAL EVENT & PAGE</th>
                        <th style="width: 50%;">WHAT OCCURRED? (Brief Summary)</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td style="text-align: center; font-weight: 700;">STEP 1</td>
                        <td><b>1763: Treaty of Paris & Debt (p. 178)</b></td>
                        <td>Britain defeats France and gains Canada and land east of Mississippi River.</td>
                    </tr>
                    <tr>
                        <td style="text-align: center; font-weight: 700;">STEP 2</td>
                        <td><b>Spring 1763: Pontiac's War (p. 179)</b></td>
                        <td><div class="ws-dotted-line"></div><div class="ws-dotted-line"></div></td>
                    </tr>
                    <tr>
                        <td style="text-align: center; font-weight: 700;">STEP 3</td>
                        <td><b>Fall 1763: Proclamation of 1763 (p. 179)</b></td>
                        <td><div class="ws-dotted-line"></div><div class="ws-dotted-line"></div></td>
                    </tr>
                </tbody>
            </table>
        </div>
        """

    elif strategy_code == "read_05_compare_perspectives":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">Text Structure: Competing Perspectives Matrix</div>
            
            <table class="ws-table">
                <thead>
                    <tr>
                        <th style="width: 25%;">ISSUE / POLICY</th>
                        <th style="width: 37%;">BRITISH GOVERNMENT PERSPECTIVE</th>
                        <th style="width: 38%;">AMERICAN COLONISTS PERSPECTIVE</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><b>Stationing Troops in America (p. 178)</b></td>
                        <td>Believed troops were needed to protect frontiers and colonies should contribute to defense.</td>
                        <td><div class="ws-dotted-line"></div><div class="ws-dotted-line"></div></td>
                    </tr>
                    <tr>
                        <td><b>Proclamation of 1763 (p. 179)</b></td>
                        <td><div class="ws-dotted-line"></div><div class="ws-dotted-line"></div></td>
                        <td>Believed Britain had no right to trap them east of the mountains after they fought for the land.</td>
                    </tr>
                </tbody>
            </table>
        </div>
        """

    elif strategy_code == "read_02_say_something":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">'Say Something!' Subheading Check-Ins</div>
            
            <div style="margin-bottom: 0.85rem;">
                <b>1. PROBLEMS ARISE (p. 178)</b>
                <div style="font-style: italic; color: #64748b; font-size: 0.84rem;">
                    Stop & Jot: What was the most serious problem Great Britain faced after winning the French and Indian War?
                </div>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>

            <div style="margin-bottom: 0.85rem;">
                <b>2. SOLDIERS IN THE COLONIES (p. 178)</b>
                <div style="font-style: italic; color: #64748b; font-size: 0.84rem;">
                    Stop & Jot: Why did American colonists view the presence of British peacetime soldiers with suspicion?
                </div>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>
        </div>
        """

    elif strategy_code == "read_03_cloze_guided":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">Guided Cloze Notes by Subheading</div>

            <div class="ws-callout" style="background: #f1f5f9; padding: 0.5rem 0.75rem; margin-bottom: 0.75rem;">
                <b>Word Bank:</b> <i>Proclamation of 1763, debt, Quartering Act, Appalachian, 10,000</i>
            </div>

            <div style="margin-bottom: 0.75rem;">
                <b>1. PROBLEMS ARISE & SOLDIERS (p. 178):</b><br>
                Following the French and Indian War, Great Britain had huge war <span style="display:inline-block; border-bottom: 1.5px solid #0f172a; width: 100px;">&nbsp;</span>. 
                To maintain control, Parliament kept <span style="display:inline-block; border-bottom: 1.5px solid #0f172a; width: 80px;">&nbsp;</span> troops stationed in the colonies and passed the <span style="display:inline-block; border-bottom: 1.5px solid #0f172a; width: 140px;">&nbsp;</span>, requiring colonists to house them.
            </div>

            <div style="margin-bottom: 0.75rem;">
                <b>2. A PROCLAMATION LINE (p. 179):</b><br>
                To prevent further conflicts with Native Americans, King George issued the <span style="display:inline-block; border-bottom: 1.5px solid #0f172a; width: 160px;">&nbsp;</span>, forbidding settlers from moving west of the <span style="display:inline-block; border-bottom: 1.5px solid #0f172a; width: 110px;">&nbsp;</span> Mountains.
            </div>
        </div>
        """

    elif strategy_code == "read_06_whole_section_cloze":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-green">Whole-Section CLOZE Reading • Part 1 (2-Page Spread)</div>

            <div class="ws-callout" style="background: #f1f5f9; padding: 0.5rem 0.75rem; margin-bottom: 0.75rem;">
                <b>Word Bank (20 Terms - Scaffolded Edition):</b> <i>Alliances, Appalachian, Assembly, Barracks, British, Business, Covenant, Debt, Freedoms, French, George, Housing, Indian, Laws, Militias, Native, Parliament, Proclamation, Prosperous, Quartering</i>
            </div>

            <div style="font-weight: 700; color: #1e3a8a; margin-bottom: 0.35rem;">1. PROBLEMS ARISE (p. 178)</div>
            <div style="margin-bottom: 0.65rem; font-size: 0.88rem; line-height: 1.5;">
                <b>[¶1]</b> At the end of the French and Indian War, the British colonists in North America had plenty of reasons to be optimistic. The colonies' <span class="ws-inline-blank">&nbsp;</span>, or groups of local men who organized to protect their town, had proven themselves to be able fighters.
            </div>
            <div style="margin-bottom: 0.65rem; font-size: 0.88rem; line-height: 1.5;">
                <b>[¶2]</b> After decades of economic growth, the colonies were <span class="ws-inline-blank">&nbsp;</span>. Still, some felt dissatisfaction because freedom to govern was limited by King <span class="ws-inline-blank">&nbsp;</span> III and Parliament.
            </div>
            <div style="margin-bottom: 0.65rem; font-size: 0.88rem; line-height: 1.5;">
                <b>[¶4]</b> The king issued a law requiring colonists to stay east of the <span class="ws-inline-blank">&nbsp;</span> Mountains, called the <span class="ws-inline-blank">&nbsp;</span> of 1763.
            </div>
            <div style="font-size: 0.75rem; color: #64748b; font-style: italic; margin-top: 0.5rem; margin-bottom: 0.5rem;">[Continues on Page 2 with Subheading 2: SOLDIERS IN THE COLONIES (pp. 178–179)...]</div>
            <div style="font-weight: 700; color: #1e3a8a; margin-top: 0.65rem; margin-bottom: 0.35rem; font-size: 0.88rem;">Section Comprehension Questions (End of Page 2):</div>
            <div style="margin-bottom: 0.45rem; font-size: 0.84rem;">
                <b>1. What was the most serious problem Great Britain faced after winning the French and Indian War?</b>
                <div style="border-bottom: 1.5px solid #cbd5e1; height: 1.2rem; margin-top: 0.2rem;"></div>
            </div>
            <div style="margin-bottom: 0.45rem; font-size: 0.84rem;">
                <b>2. Why did American colonists view the presence of British peacetime soldiers with suspicion?</b>
                <div style="border-bottom: 1.5px solid #cbd5e1; height: 1.2rem; margin-top: 0.2rem;"></div>
            </div>
        </div>
        """

    elif strategy_code == "twr_because_but_so":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">The Writing Revolution • Sentence Expansion: Because, But, So</div>
            <div style="font-weight: 600; color: #1e3a8a; margin-bottom: 0.5rem;">
                <b>Core Historical Stem:</b> Great Britain passed new taxes on American colonists...
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>• ...because:</b>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>• ...but:</b>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>• ...so:</b>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>
        </div>
        """

    elif strategy_code == "twr_subordinating":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">The Writing Revolution • Subordinating Conjunctions</div>
            <div style="font-style: italic; color: #475569; font-size: 0.85rem; margin-bottom: 0.6rem;">
                Complete each historical sentence starter using evidence from the reading:
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>1. Although</b> Britain repealed the Stamp Act,
                <div class="ws-solid-line"></div>
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>2. Before</b> colonial merchants initiated boycotts,
                <div class="ws-solid-line"></div>
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>3. Even though</b> the Boston Massacre began as a riot,
                <div class="ws-solid-line"></div>
            </div>
        </div>
        """

    elif strategy_code == "twr_appositives":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">The Writing Revolution • Historical Appositive Frames</div>
            <div style="font-style: italic; color: #475569; font-size: 0.85rem; margin-bottom: 0.6rem;">
                Insert an appositive phrase between the commas to rename and define the historical figure or group:
            </div>
            <div style="margin-bottom: 0.75rem;">
                <b>1. King George III,</b> <span style="font-style: italic; color: #94a3b8;">[insert appositive phrase]</span>,
                <div class="ws-solid-line"></div>
            </div>
            <div style="margin-bottom: 0.75rem;">
                <b>2. The Sons of Liberty,</b> <span style="font-style: italic; color: #94a3b8;">[insert appositive phrase]</span>,
                <div class="ws-solid-line"></div>
            </div>
        </div>
        """

    elif strategy_code == "twr_kernel_expansion":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">The Writing Revolution • Kernel Sentence Expansion</div>
            <div class="ws-callout" style="background: #f8fafc; border-left: 4px solid #1e3a8a;">
                <b>Kernel Sentence:</b> Colonists protested.
            </div>
            <div style="margin-bottom: 0.45rem;">
                <b>• When?</b>
                <div class="ws-solid-line"></div>
            </div>
            <div style="margin-bottom: 0.45rem;">
                <b>• Where?</b>
                <div class="ws-solid-line"></div>
            </div>
            <div style="margin-bottom: 0.45rem;">
                <b>• Why?</b>
                <div class="ws-solid-line"></div>
            </div>
            <div style="margin-top: 0.75rem;">
                <b>Expanded 8th-Grade Historical Sentence:</b>
                <div class="ws-solid-line"></div>
                <div class="ws-solid-line"></div>
            </div>
        </div>
        """

    elif strategy_code == "twr_spo":
        return f"""
        {COMMON_CSS}
        <div class="ws-container">
            <div class="ws-title-badge ws-badge-blue">The Writing Revolution • Single-Paragraph Outline (SPO)</div>
            <div style="margin-bottom: 0.65rem;">
                <b>Topic Sentence (Central Idea):</b>
                <div class="ws-solid-line"></div>
            </div>
            <div style="margin-bottom: 0.45rem; padding-left: 1rem;">
                <b>1. Detail 1:</b>
                <div class="ws-dotted-line"></div>
            </div>
            <div style="margin-bottom: 0.45rem; padding-left: 1rem;">
                <b>2. Detail 2:</b>
                <div class="ws-dotted-line"></div>
            </div>
            <div style="margin-bottom: 0.45rem; padding-left: 1rem;">
                <b>3. Detail 3:</b>
                <div class="ws-dotted-line"></div>
            </div>
            <div style="margin-top: 0.65rem;">
                <b>Concluding Sentence (Clincher):</b>
                <div class="ws-solid-line"></div>
            </div>
        </div>
        """

    return f"""
    {COMMON_CSS}
    <div class="ws-container">
        <div class="ws-title-badge ws-badge-blue">Worksheet Layout</div>
        <div>Preview for template: <code>{strategy_code}</code></div>
    </div>
    """


@_dedent_html
def render_preview_exemplar(
    strategy_code: str,
    section_meta: Optional[Dict[str, Any]] = None,
    raw_passage_md: str = "",
) -> str:
    """Renders a realistic, clean completed 8th-grade student exemplar response."""
    if section_meta is not None:
        from src.packet_builder import build_standalone_strategy_handout
        cat_name = _detect_strategy_category(strategy_code)
        handout = build_standalone_strategy_handout(
            section_meta=section_meta,
            strategy_category=cat_name,
            strategy_code=strategy_code,
            markdown_text=raw_passage_md,
        )
        return format_booklet_for_web(handout["exemplar_md"])

    # ── Generic Model Exemplar Fallback (Chapter 5) ──
    if strategy_code == "ci_01_subheading_gist":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Chapter 5 (Road to Revolution)</div>
            
            <div style="font-weight: 700; color: #064e3b; margin-bottom: 0.4rem;">Part 1: Subheading Gist Checkpoints (Student Exemplar)</div>

            <div style="margin-bottom: 0.65rem;">
                <b>1. PROBLEMS ARISE (p. 178):</b><br>
                <span class="ws-student-answer">Britain gained vast North American territory but faced massive wartime debts after 1763.</span>
                <span style="font-size: 0.78rem; color: #16a34a; font-weight: 600;">(12 words)</span>
            </div>

            <div style="margin-bottom: 0.65rem;">
                <b>2. SOLDIERS IN THE COLONIES (p. 178):</b><br>
                <span class="ws-student-answer">Parliament passed Quartering Act forcing colonists to house British troops in towns.</span>
                <span style="font-size: 0.78rem; color: #16a34a; font-weight: 600;">(11 words)</span>
            </div>

            <div style="margin-bottom: 0.65rem;">
                <b>3. A PROCLAMATION LINE (p. 179):</b><br>
                <span class="ws-student-answer">King George banned western migration past Appalachians, angering land-hungry settlers.</span>
                <span style="font-size: 0.78rem; color: #16a34a; font-weight: 600;">(10 words)</span>
            </div>

            <div style="margin-top: 0.85rem; padding-top: 0.65rem; border-top: 1px dashed #86efac;">
                <div style="font-weight: 700; color: #064e3b; margin-bottom: 0.25rem;">Part 2: Whole-Section Central Idea (Student Exemplar)</div>
                <div class="ws-student-answer" style="display: block; padding: 0.5rem 0.65rem; font-size: 0.90rem; line-height: 1.45;">
                    After 1763, Great Britain tried to manage its expanded empire by restricting colonial westward settlement and quartering soldiers, which sparked widespread colonial anger over losing their traditional freedoms.
                </div>
            </div>
        </div>
        """

    elif strategy_code == "ci_02_box_and_bullets":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Chapter 5</div>

            <div class="ws-callout" style="background: #ecfdf5; border: 1.5px solid #a7f3d0; border-left: 5px solid #10b981;">
                <div style="font-weight: 700; color: #065f46; font-size: 0.88rem; margin-bottom: 0.25rem;">
                    CENTRAL IDEA BOX (Student Exemplar)
                </div>
                <div class="ws-student-answer" style="display: block; padding: 0.45rem 0.65rem; font-size: 0.90rem;">
                    The Stamp Act provoked fierce resistance across the colonies because colonists believed only their own elected colonial assemblies had the legal right to tax them.
                </div>
            </div>

            <div style="margin-top: 0.75rem;">
                <div style="font-weight: 700; color: #064e3b; margin-bottom: 0.4rem;">Supporting Bullets (Student Exemplar):</div>
                <div style="margin-bottom: 0.45rem;">
                    <b>• Supporting Detail 1 (p. 180):</b> <span class="ws-student-answer">Patrick Henry declared in the Virginia House of Burgesses that taxing colonists without consent was an act of tyranny.</span>
                </div>
                <div style="margin-bottom: 0.45rem;">
                    <b>• Supporting Detail 2 (p. 180):</b> <span class="ws-student-answer">Colonial merchants signed nonimportation agreements, boycotting British manufactured imports until Parliament repealed the tax.</span>
                </div>
                <div style="margin-bottom: 0.45rem;">
                    <b>• Supporting Detail 3 (p. 181):</b> <span class="ws-student-answer">The Sons of Liberty organized protests, burned effigies of royal stamp distributors in the streets, and forced officials to resign.</span>
                </div>
            </div>
        </div>
        """

    elif strategy_code == "ci_03_what_so_what":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • What + So What?</div>

            <table class="ws-table">
                <thead>
                    <tr>
                        <th style="width: 28%;">Subheading & Page</th>
                        <th style="width: 36%;">WHAT HAPPENED? (Student Fact)</th>
                        <th style="width: 36%;">SO WHAT? (Historical Significance)</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><b>1. The Townshend Acts (p. 182)</b></td>
                        <td><span class="ws-student-answer">Parliament placed duties on imported tea, glass, lead, paper, and paint.</span></td>
                        <td><span class="ws-student-answer">It showed Parliament still insisted on taxing colonists without consent, even after repealing the Stamp Act.</span></td>
                    </tr>
                    <tr>
                        <td><b>2. Protests & Boycotts (p. 183)</b></td>
                        <td><span class="ws-student-answer">Women formed the Daughters of Liberty and urged colonists to weave homespun fabric.</span></td>
                        <td><span class="ws-student-answer">It mobilized entire colonial communities and proved economic boycotts could hurt British merchants.</span></td>
                    </tr>
                </tbody>
            </table>

            <div style="margin-top: 0.75rem;">
                <b>Central Idea Synthesis (Student Exemplar):</b>
                <div class="ws-student-answer" style="display: block; padding: 0.5rem 0.65rem; margin-top: 0.35rem; font-size: 0.90rem;">
                    The Townshend Acts reignited colonial outrage and united everyday colonists, including women, to resist British taxation through economic boycotts and domestic manufacturing.
                </div>
            </div>
        </div>
        """

    elif strategy_code == "ci_04_cer_paragraph":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Claim–Evidence–Reasoning</div>

            <div style="margin-bottom: 0.65rem;">
                <b>CLAIM:</b><br>
                <span class="ws-student-answer">The Boston Massacre served as powerful anti-British propaganda that united colonial outrage against military occupation.</span>
            </div>

            <div style="margin-bottom: 0.65rem;">
                <b>EVIDENCE:</b><br>
                <span class="ws-student-answer">According to page 184, Paul Revere created an engraving titled "The Bloody Massacre" showing armed soldiers firing into an orderly crowd of unarmed citizens.</span>
            </div>

            <div style="margin-bottom: 0.65rem;">
                <b>REASONING:</b><br>
                <span class="ws-student-answer">Even though the clash began as a chaotic riot, the widely distributed image convinced colonists throughout North America that British troops were dangerous oppressors who would kill their own subjects.</span>
            </div>
        </div>
        """

    elif strategy_code == "pmi_02_subheading_focus":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Subheading Central Ideas</div>

            <div style="margin-bottom: 0.65rem;">
                <b>Subheading 1 Central Idea (PROBLEMS ARISE, p. 178):</b><br>
                <span class="ws-student-answer">Winning the French and Indian War gave Britain vast new western territory but left the empire with staggering debt that British leaders expected colonies to finance.</span>
            </div>

            <div style="margin-bottom: 0.65rem;">
                <b>Subheading 2 Central Idea (A PROCLAMATION LINE, p. 179):</b><br>
                <span class="ws-student-answer">To avoid expensive conflicts with Native American nations, Britain banned colonial settlement west of the Appalachians, enraging land speculators and colonists who fought for that land.</span>
            </div>

            <div style="margin-top: 0.75rem;">
                <b>Historical Connection (Student Exemplar):</b><br>
                <span class="ws-student-answer">Because Britain was deep in debt from the war, it could not afford new frontier wars, leading directly to the unpopular Proclamation Line.</span>
            </div>
        </div>
        """

    elif strategy_code == "read_01_cause_effect":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Cause & Effect Table</div>

            <table class="ws-table">
                <thead>
                    <tr>
                        <th style="width: 50%;">HISTORICAL CAUSE</th>
                        <th style="width: 50%;">HISTORICAL EFFECT</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><b>Cause 1:</b> Britain stationed 10,000 soldiers in the colonies and passed the Quartering Act (p. 178).</td>
                        <td><span class="ws-student-answer">Colonists, especially in New York, felt their rights were violated and assemblies refused to pay for soldiers' supplies.</span></td>
                    </tr>
                    <tr>
                        <td><span class="ws-student-answer">British settlers moved onto Native American lands west of the Appalachian Mountains without compensation (p. 179).</span></td>
                        <td><b>Effect 2:</b> Pontiac led Native American attacks on British frontier forts (p. 179).</td>
                    </tr>
                </tbody>
            </table>
        </div>
        """

    elif strategy_code == "read_02_say_something":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • 'Say Something!' Stop & Jot</div>

            <div style="margin-bottom: 0.75rem;">
                <b>1. PROBLEMS ARISE (p. 178) — Stop & Jot Response:</b><br>
                <span class="ws-student-answer">The most serious problem was that Britain was left with massive war debt of over 130 million pounds, while gaining a vast frontier that was expensive to defend.</span>
            </div>

            <div style="margin-bottom: 0.75rem;">
                <b>2. SOLDIERS IN THE COLONIES (p. 178) — Stop & Jot Response:</b><br>
                <span class="ws-student-answer">Colonists feared the soldiers were stationed in colonial cities not to protect them from enemies, but to enforce royal laws and strip away colonial self-government.</span>
            </div>
        </div>
        """

    elif strategy_code == "read_03_cloze_guided":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Guided Cloze Notes</div>

            <div style="margin-bottom: 0.75rem;">
                <b>1. PROBLEMS ARISE & SOLDIERS (p. 178):</b><br>
                Following the French and Indian War, Great Britain had huge war <span class="ws-student-answer">debt</span>. 
                To maintain control, Parliament kept <span class="ws-student-answer">10,000</span> troops stationed in the colonies and passed the <span class="ws-student-answer">Quartering Act</span>, requiring colonists to house them.
            </div>

            <div style="margin-bottom: 0.75rem;">
                <b>2. A PROCLAMATION LINE (p. 179):</b><br>
                To prevent further conflicts with Native Americans, King George issued the <span class="ws-student-answer">Proclamation of 1763</span>, forbidding settlers from moving west of the <span class="ws-student-answer">Appalachian</span> Mountains.
            </div>
        </div>
        """

    elif strategy_code == "read_06_whole_section_cloze":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Whole-Section CLOZE Reading</div>
            <div style="margin-bottom: 0.75rem;">
                <div style="font-weight: 700; color: #064e3b; font-size: 0.86rem; margin-bottom: 0.2rem;">Complete Answer Key (20 Blanks):</div>
                <div class="ws-student-answer" style="display: block; line-height: 1.5; font-size: 0.82rem;">
                    1. French (¶1) • 2. militias (¶1) • 3. prosperous (¶2) • 4. legislatures (¶2) • 5. George (¶3) • 6. Indian (¶3) • 7. Appalachian (¶4) • 8. Proclamation (¶4) • 9. debt (¶5) • 10. soldiers (¶5) • 11. laws (p. 2, ¶1) • 12. Quartering (p. 2, ¶1) • 13. business (p. 2, ¶2) • 14. freedoms (p. 2, ¶2) • 15. barracks (p. 2, ¶3) • 16. assembly (p. 2, ¶4) • 17. hostility (p. 2, ¶4) • 18. Americans (p. 2, ¶4) • 19. Covenant (p. 2, ¶5) • 20. Native (p. 2, ¶6)
                </div>
            </div>
            <div style="font-weight: 700; color: #064e3b; margin-top: 0.5rem; margin-bottom: 0.25rem;">Completed Reading Passage (Exemplar Sample):</div>
            <div style="font-size: 0.86rem; line-height: 1.5; color: #1e293b; margin-bottom: 0.75rem;">
                <b>[¶1]</b> At the end of the <span class="ws-student-answer">French</span> and Indian War, the British colonists in North America had plenty of reasons to be optimistic. The colonies' <span class="ws-student-answer">militias</span> had proven themselves to be able fighters alongside British soldiers.
                <br><b>[¶2]</b> After decades of economic growth, the colonies were <span class="ws-student-answer">prosperous</span>. Still, some felt dissatisfaction because freedom to govern was limited by King <span class="ws-student-answer">George</span> III and Parliament.
            </div>
            <div style="font-weight: 700; color: #064e3b; margin-top: 0.65rem; margin-bottom: 0.25rem; font-size: 0.86rem;">Comprehension Questions Student Exemplar:</div>
            <div style="margin-bottom: 0.45rem; font-size: 0.82rem;">
                <b>1. What was the most serious problem Great Britain faced after winning the French and Indian War?</b>
                <div class="ws-student-answer" style="display: block; margin-top: 0.15rem; padding: 0.35rem 0.55rem; font-size: 0.82rem;">
                    Great Britain faced massive war debt of over 130 million pounds and costly conflicts with Native Americans, leading King George III to issue the Proclamation of 1763 [p. 178, ¶5].
                </div>
            </div>
            <div style="margin-bottom: 0.45rem; font-size: 0.82rem;">
                <b>2. Why did American colonists view the presence of British peacetime soldiers with suspicion?</b>
                <div class="ws-student-answer" style="display: block; margin-top: 0.15rem; padding: 0.35rem 0.55rem; font-size: 0.82rem;">
                    Colonists feared peacetime soldiers were stationed in port cities to intimidate citizens and enforce oppressive royal taxes without colonial consent [p. 179, ¶2].
                </div>
            </div>
        </div>
        """

    elif strategy_code == "read_05_compare_perspectives":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Competing Perspectives</div>

            <table class="ws-table">
                <thead>
                    <tr>
                        <th style="width: 25%;">ISSUE / POLICY</th>
                        <th style="width: 37%;">BRITISH GOVERNMENT PERSPECTIVE</th>
                        <th style="width: 38%;">AMERICAN COLONISTS PERSPECTIVE</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><b>Stationing Troops in America</b></td>
                        <td>Believed troops were needed to protect frontiers and colonies should pay for defense.</td>
                        <td><span class="ws-student-answer">Feared peacetime troops were stationed in cities to intimidate citizens and suppress colonial liberties.</span></td>
                    </tr>
                    <tr>
                        <td><b>Proclamation of 1763</b></td>
                        <td><span class="ws-student-answer">Wanted to prevent costly wars with Native American tribes and stabilize the imperial frontier.</span></td>
                        <td>Believed Britain had no right to trap them east of the mountains after they fought for the land.</td>
                    </tr>
                </tbody>
            </table>
        </div>
        """

    elif strategy_code == "pmi_03_upgrade_it":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Upgraded Claim</div>

            <div style="font-weight: 700; color: #064e3b; margin-bottom: 0.4rem;">Upgraded 8th-Grade Historical Claim:</div>
            <div class="ws-student-answer" style="display: block; padding: 0.6rem 0.85rem; font-size: 0.92rem; line-height: 1.5;">
                "When Parliament imposed the Stamp Act to tax colonial documents without consent, organized groups like the Sons of Liberty and colonial merchants launched widespread boycotts and protests that forced Britain to repeal the act."
            </div>
        </div>
        """

    elif strategy_code == "read_04_sequence_timeline":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Sequence Tracker</div>
            
            <table class="ws-table">
                <thead>
                    <tr>
                        <th style="width: 15%; text-align: center;">ORDER</th>
                        <th style="width: 35%;">HISTORICAL EVENT & PAGE</th>
                        <th style="width: 50%;">WHAT OCCURRED? (Student Exemplar)</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td style="text-align: center; font-weight: 700;">STEP 1</td>
                        <td><b>1763: Treaty of Paris & Debt (p. 178)</b></td>
                        <td>Britain defeats France and gains Canada and land east of Mississippi River.</td>
                    </tr>
                    <tr>
                        <td style="text-align: center; font-weight: 700;">STEP 2</td>
                        <td><b>Spring 1763: Pontiac's War (p. 179)</b></td>
                        <td><span class="ws-student-answer">Ottawa chief Pontiac unites tribes to attack British forts to defend lands.</span></td>
                    </tr>
                    <tr>
                        <td style="text-align: center; font-weight: 700;">STEP 3</td>
                        <td><b>Fall 1763: Proclamation of 1763 (p. 179)</b></td>
                        <td><span class="ws-student-answer">King George forbids colonial settlement west of the Appalachians to calm frontier.</span></td>
                    </tr>
                </tbody>
            </table>
        </div>
        """

    elif strategy_code == "twr_because_but_so":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Because, But, So</div>
            <div style="font-weight: 600; color: #065f46; margin-bottom: 0.5rem;">
                Core Stem: Great Britain passed new taxes on American colonists...
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>• ...because</b> <span class="ws-student-answer">Britain was deep in debt from fighting the French and Indian War and wanted the colonies to help pay for defense.</span>
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>• ...but</b> <span class="ws-student-answer">colonists had no elected representatives in Parliament to vote on those taxes.</span>
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>• ...so</b> <span class="ws-student-answer">colonial leaders organized boycotts of British goods and formed the Stamp Act Congress.</span>
            </div>
        </div>
        """

    elif strategy_code == "twr_subordinating":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Subordinating Conjunctions</div>
            <div style="margin-bottom: 0.65rem;">
                <b>1. Although</b> Britain eventually repealed the Stamp Act, <span class="ws-student-answer">Parliament immediately passed the Declaratory Act claiming absolute authority over the colonies.</span>
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>2. Before</b> colonists initiated widespread boycotts, <span class="ws-student-answer">British authorities did not believe colonial protests would threaten British profits.</span>
            </div>
            <div style="margin-bottom: 0.65rem;">
                <b>3. Even though</b> the Boston Massacre involved a small mob, <span class="ws-student-answer">colonial leaders used Paul Revere's engraving as propaganda to unite colonial resistance.</span>
            </div>
        </div>
        """

    elif strategy_code == "twr_appositives":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Appositives</div>
            <div style="margin-bottom: 0.75rem;">
                <b>1. King George III,</b> <span class="ws-student-answer">the head of the British Empire</span>, refused to compromise with colonial petitions and ordered military enforcement of tax laws.
            </div>
            <div style="margin-bottom: 0.75rem;">
                <b>2. The Sons of Liberty,</b> <span class="ws-student-answer">an organized network of colonial activists led by Samuel Adams</span>, held public rallies and intimidated royal tax collectors.
            </div>
        </div>
        """

    elif strategy_code == "twr_kernel_expansion":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Kernel Expansion</div>
            <div style="font-weight: 600; color: #065f46; margin-bottom: 0.4rem;">Kernel: Colonists protested.</div>
            <div style="margin-bottom: 0.35rem;">• <i>When?</i> <span class="ws-student-answer">In 1765 after the Stamp Act was announced</span></div>
            <div style="margin-bottom: 0.35rem;">• <i>Where?</i> <span class="ws-student-answer">In port cities like Boston and New York</span></div>
            <div style="margin-bottom: 0.45rem;">• <i>Why?</i> <span class="ws-student-answer">To demand that only their elected assemblies could tax them</span></div>
            <div style="margin-top: 0.65rem; font-weight: 700; color: #064e3b;">Expanded Historical Sentence:</div>
            <div class="ws-student-answer" style="display: block; padding: 0.5rem 0.65rem; margin-top: 0.25rem;">
                In 1765, colonists in port cities like Boston and New York actively protested against the Stamp Act to demand that only their elected assemblies could impose taxes.
            </div>
        </div>
        """

    elif strategy_code == "twr_spo":
        return f"""
        {COMMON_CSS}
        <div class="ws-exemplar-container">
            <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar • Single-Paragraph Outline</div>
            <div style="margin-bottom: 0.5rem;">
                <b>• Topic Sentence:</b> <span class="ws-student-answer">British economic policies after 1763 pushed American colonists toward open rebellion.</span>
            </div>
            <div style="margin-bottom: 0.35rem; padding-left: 1rem;">
                1. <b>Detail 1:</b> <span class="ws-student-answer">Stamp Act taxed everyday legal documents without consent.</span>
            </div>
            <div style="margin-bottom: 0.35rem; padding-left: 1rem;">
                2. <b>Detail 2:</b> <span class="ws-student-answer">Quartering Act forced colonial assemblies to house peacetime British troops.</span>
            </div>
            <div style="margin-bottom: 0.35rem; padding-left: 1rem;">
                3. <b>Detail 3:</b> <span class="ws-student-answer">Boston Massacre highlighted growing violence between citizens and redcoats.</span>
            </div>
            <div style="margin-top: 0.5rem;">
                <b>• Concluding Sentence:</b> <span class="ws-student-answer">As Parliament continued to ignore colonial petitions, colonists concluded that peaceful compromise within the empire was no longer possible.</span>
            </div>
        </div>
        """

    return f"""
    {COMMON_CSS}
    <div class="ws-exemplar-container">
        <div class="ws-title-badge ws-badge-green">8th-Grade Student Exemplar</div>
        <div>Completed exemplar response available for this template.</div>
    </div>
    """


@_dedent_html
def render_preview_cover(cover_code: str) -> str:
    """Renders a clean mockup of the student booklet cover page layout."""
    if cover_code == "central_idea_tracker":
        return f"""
        {COMMON_CSS}
        <div class="ws-container" style="border: 2px solid #0f172a; max-width: 620px; margin: 0 auto;">
            <div style="text-align: center; border-bottom: 2px solid #0f172a; padding-bottom: 0.75rem; margin-bottom: 0.75rem;">
                <div style="font-size: 0.8rem; font-weight: 700; color: #64748b; letter-spacing: 0.1em; text-transform: uppercase;">8th Grade U.S. History • Student Chapter Booklet</div>
                <div style="font-size: 1.35rem; font-weight: 800; color: #0f172a; margin-top: 0.2rem;">CHAPTER 5: THE ROAD TO REVOLUTION</div>
                <div style="font-size: 0.85rem; color: #475569; margin-top: 0.3rem;"><b>Essential Question:</b> Why did British policies after 1763 lead colonies to declare independence?</div>
            </div>

            <div style="display: flex; gap: 1rem; margin-bottom: 1rem; font-size: 0.88rem;">
                <div style="flex: 2;"><b>Student Name:</b> <span style="display:inline-block; border-bottom: 1.5px solid #0f172a; width: 75%;">&nbsp;</span></div>
                <div style="flex: 1;"><b>Period:</b> <span style="display:inline-block; border-bottom: 1.5px solid #0f172a; width: 60%;">&nbsp;</span></div>
            </div>

            <div style="font-weight: 700; font-size: 0.85rem; color: #1e3a8a; margin-bottom: 0.4rem;">MASTER CENTRAL IDEA TRACKER & PROGRESS TABLE</div>
            <table class="ws-table" style="font-size: 0.82rem;">
                <thead>
                    <tr>
                        <th style="width: 20%;">Section</th>
                        <th style="width: 55%;">Student Central Idea Mastery Statement</th>
                        <th style="width: 25%; text-align: center;">Verified / Score</th>
                    </tr>
                </thead>
                <tbody>
                    <tr><td><b>Sec 5.1</b> (p. 178)</td><td><div class="ws-dotted-line"></div></td><td style="text-align: center;">[ &nbsp; ] ___ / 10</td></tr>
                    <tr><td><b>Sec 5.2</b> (p. 180)</td><td><div class="ws-dotted-line"></div></td><td style="text-align: center;">[ &nbsp; ] ___ / 10</td></tr>
                    <tr><td><b>Sec 5.3</b> (p. 182)</td><td><div class="ws-dotted-line"></div></td><td style="text-align: center;">[ &nbsp; ] ___ / 10</td></tr>
                    <tr><td><b>Sec 5.4</b> (p. 184)</td><td><div class="ws-dotted-line"></div></td><td style="text-align: center;">[ &nbsp; ] ___ / 10</td></tr>
                </tbody>
            </table>
        </div>
        """
    elif cover_code == "score_checklist":
        return f"""
        {COMMON_CSS}
        <div class="ws-container" style="border: 2px solid #0f172a; max-width: 620px; margin: 0 auto;">
            <div style="text-align: center; border-bottom: 2px solid #0f172a; padding-bottom: 0.75rem; margin-bottom: 0.75rem;">
                <div style="font-size: 0.8rem; font-weight: 700; color: #64748b; letter-spacing: 0.1em; text-transform: uppercase;">8th Grade Social Studies • Chapter Packet</div>
                <div style="font-size: 1.35rem; font-weight: 800; color: #0f172a; margin-top: 0.2rem;">CHAPTER 5 BOOKLET & SCORE CHECKLIST</div>
            </div>

            <div style="display: flex; gap: 1rem; margin-bottom: 1rem; font-size: 0.88rem;">
                <div style="flex: 2;"><b>Student:</b> <span style="display:inline-block; border-bottom: 1.5px solid #0f172a; width: 75%;">&nbsp;</span></div>
                <div style="flex: 1;"><b>Period:</b> <span style="display:inline-block; border-bottom: 1.5px solid #0f172a; width: 60%;">&nbsp;</span></div>
            </div>

            <table class="ws-table" style="font-size: 0.82rem;">
                <thead>
                    <tr>
                        <th style="width: 30%;">Packet Section</th>
                        <th style="width: 35%;">Required Tasks</th>
                        <th style="width: 15%; text-align: center;">Done</th>
                        <th style="width: 20%; text-align: center;">Score</th>
                    </tr>
                </thead>
                <tbody>
                    <tr><td><b>Section 5.1</b></td><td>Vocab + Reading + Central Idea</td><td style="text-align: center;">[ &nbsp; ]</td><td style="text-align: center;">___ / 10</td></tr>
                    <tr><td><b>Section 5.2</b></td><td>Vocab + Reading + Central Idea</td><td style="text-align: center;">[ &nbsp; ]</td><td style="text-align: center;">___ / 10</td></tr>
                    <tr><td><b>Section 5.3</b></td><td>Vocab + Reading + Central Idea</td><td style="text-align: center;">[ &nbsp; ]</td><td style="text-align: center;">___ / 10</td></tr>
                    <tr><td><b>Chapter Review</b></td><td>Vocabulary Match + DBQ Syntheses</td><td style="text-align: center;">[ &nbsp; ]</td><td style="text-align: center;">___ / 25</td></tr>
                </tbody>
            </table>
        </div>
        """
    else:
        return f"""
        {COMMON_CSS}
        <div class="ws-container" style="text-align: center; padding: 1.5rem; color: #64748b;">
            <b>No Front Cover Page Selected</b><br>
            <span style="font-size: 0.82rem;">The booklet begins directly on Section Page 1 without an extra front cover.</span>
        </div>
        """


@_dedent_html
def render_preview_footer(footer_code: str) -> str:
    """Renders a clean mockup of the page footer check box layout."""
    if footer_code == "stamp_box":
        return f"""
        {COMMON_CSS}
        <div class="ws-container" style="border: 1.5px solid #cbd5e1; max-width: 520px; margin: 0 auto; padding: 0.75rem 1rem;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <div style="font-size: 0.75rem; font-weight: 700; color: #64748b; text-transform: uppercase;">Teacher Checkpoint</div>
                    <div style="font-size: 0.95rem; font-weight: 800; color: #0f172a;">Section Completion Verification</div>
                </div>
                <div style="border: 2px dashed #94a3b8; border-radius: 6px; width: 140px; height: 55px; display: flex; align-items: center; justify-content: center; font-size: 0.75rem; color: #64748b; text-align: center;">
                    [ TEACHER STAMP / INITIALS ]
                </div>
            </div>
        </div>
        """
    elif footer_code == "points_10":
        return f"""
        {COMMON_CSS}
        <div class="ws-container" style="border: 1.5px solid #cbd5e1; max-width: 540px; margin: 0 auto; padding: 0.75rem 1rem;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div style="font-size: 0.85rem; color: #334155;">
                    <b>Scoring:</b> Vocab: ___/3 &nbsp;|&nbsp; Reading: ___/3 &nbsp;|&nbsp; Central Idea: ___/4
                </div>
                <div style="background: #f1f5f9; border: 1.5px solid #94a3b8; border-radius: 6px; padding: 0.35rem 0.75rem; font-weight: 800; font-size: 1rem; color: #0f172a;">
                    Total: ______ / 10 pts
                </div>
            </div>
        </div>
        """
    elif footer_code == "points_100":
        return f"""
        {COMMON_CSS}
        <div class="ws-container" style="border: 1.5px solid #cbd5e1; max-width: 540px; margin: 0 auto; padding: 0.75rem 1rem;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div style="font-size: 0.85rem; color: #334155;">
                    <b>Percent Grading Scale (Weighted Accuracy & Effort)</b>
                </div>
                <div style="background: #f1f5f9; border: 1.5px solid #94a3b8; border-radius: 6px; padding: 0.35rem 0.75rem; font-weight: 800; font-size: 1rem; color: #0f172a;">
                    Grade: ______ / 100%
                </div>
            </div>
        </div>
        """
    else:
        return f"""
        {COMMON_CSS}
        <div class="ws-container" style="text-align: center; padding: 0.75rem; color: #64748b; font-size: 0.82rem;">
            <b>No Footer Grading Box</b> (Section page ends cleanly after the Central Idea synthesis lines).
        </div>
        """


@_dedent_html
def render_preview_scaffold(scaffold_text: str) -> str:
    """Renders the blue callout box for scaffolded support elements."""
    if not scaffold_text:
        return ""
    
    # Clean text lines into bullet items
    raw_lines = scaffold_text.strip().splitlines()
    cleaned_items = []
    for l in raw_lines:
        l = l.strip()
        if not l or l.startswith("*Scaffolded Support"):
            continue
        cleaned_items.append(f"<li>{l.lstrip('-* ')}</li>")
    
    items_html = "".join(cleaned_items) if cleaned_items else f"<div>{scaffold_text}</div>"

    return f"""
    {COMMON_CSS}
    <div class="ws-scaffold-container">
        <div style="font-weight: 700; color: #1e40af; font-size: 0.88rem; margin-bottom: 0.45rem;">
            Possible Scaffolded Support Elements (Differentiated Edition)
        </div>
        <ul style="margin: 0; padding-left: 1.25rem; font-size: 0.85rem; color: #1e3a8a;">
            {items_html}
        </ul>
    </div>
    """


def _replace_inline_blanks(text: str) -> str:
    """Replaces inline underscore/dot runs with proportionally sized fill-in blanks."""
    def _rep_underscores(m):
        n = len(m.group(0))
        if n >= 49:
            cls = "ws-inline-blank ws-inline-blank-xl"
        elif n >= 31:
            cls = "ws-inline-blank ws-inline-blank-lg"
        elif n >= 23:
            cls = "ws-inline-blank ws-inline-blank-md"
        elif n >= 16:
            cls = "ws-inline-blank ws-inline-blank-sm"
        else:
            cls = "ws-inline-blank"
        return f'<span class="{cls}">&nbsp;</span>'

    def _rep_dots(m):
        n = len(m.group(0))
        w = min(280, max(110, n * 4))
        return f'<span class="ws-inline-dotted" style="width: {w}px;">&nbsp;</span>'

    text = re.sub(r"\.{8,}", _rep_dots, text)
    text = re.sub(r"_{6,}", _rep_underscores, text)
    return text


def _visible_text_len(md_fragment: str) -> int:
    """Estimates visible character length of a markdown/HTML fragment without markup."""
    plain = re.sub(r"<[^>]+>", "", md_fragment)
    plain = re.sub(r"[*_`]+", "", plain)
    return len(plain.strip())


def _format_table_cell_html(cell_md: str) -> str:
    """
    Formats a single markdown table cell into clean HTML:
    - Standalone underscore/dot sublines become 100%-cell-width writing lines (.ws-solid-line / .ws-dotted-line)
    - Prompt + trailing writing line becomes a full-width flex row (for short starters) or prompt + full-width line
    - Mid-sentence blanks become proportionally sized inline blanks
    - Trailing orphan periods after writing lines are stripped
    """
    sublines = re.split(r"<br\s*/?>", cell_md, flags=re.IGNORECASE)
    parts = []  # list of (is_block: bool, html: str)

    for raw_s in sublines:
        s = raw_s.strip()
        if not s:
            continue

        # Strip orphan trailing period after a long underscore/dot run
        s_clean = re.sub(r"([_\.]{6,})\.\s*$", r"\1", s)

        # 1. Pure standalone solid line inside cell
        if re.match(r"^_{6,}$", s_clean):
            parts.append((True, '<div class="ws-solid-line"></div>'))
            continue

        # 2. Pure standalone dotted line inside cell
        if re.match(r"^\.{6,}$", s_clean):
            parts.append((True, '<div class="ws-dotted-line"></div>'))
            continue

        # 3. Prompt / starter followed by end-of-subline writing line
        end_m = re.match(r"^(.*\S)\s+(_{12,}|\.{10,})\s*$", s_clean)
        if end_m:
            prefix = end_m.group(1).strip()
            line_tok = end_m.group(2)
            is_dotted = line_tok.startswith(".")
            vis_len = _visible_text_len(prefix)
            if vis_len <= 28:
                fill_cls = "ws-fill-dotted" if is_dotted else "ws-fill-solid"
                parts.append((
                    True,
                    f'<div class="ws-prompt-fill-row"><span class="ws-prompt-fill-label">{prefix}</span><span class="{fill_cls}"></span></div>',
                ))
            else:
                line_cls = "ws-dotted-line" if is_dotted else "ws-solid-line"
                parts.append((False, prefix))
                parts.append((True, f'<div class="{line_cls}"></div>'))
            continue

        # 4. Regular text or text with mid-sentence inline blanks
        parts.append((False, _replace_inline_blanks(s)))

    if not parts:
        return ""

    out = []
    for i, (is_blk, frag) in enumerate(parts):
        if i > 0 and not is_blk and not parts[i - 1][0]:
            out.append("<br>")
        out.append(frag)
    return "".join(out)


def _infer_table_col_widths(headers: list) -> list:
    """Returns balanced percentage column widths for standard curriculum tables."""
    num_cols = len(headers)
    if num_cols <= 1:
        return ["100%"] * num_cols

    joined_hdr = " ".join(headers).lower()
    if num_cols == 2:
        if any(k in joined_hdr for k in ("step", "paso", "perspective", "perspectiva", "section studied", "standard")):
            return ["36%", "64%"]
        return ["50%", "50%"]
    if num_cols == 3:
        if any(k in joined_hdr for k in ("stamp", "sello", "study guide", "guía de estudio")):
            return ["28%", "54%", "18%"]
        if any(k in joined_hdr for k in ("key term", "término clave", "definition", "definición")):
            return ["24%", "44%", "32%"]
        if any(k in joined_hdr for k in ("section", "sección", "subheading", "subtítulo")):
            return ["24%", "38%", "38%"]
        return ["33%", "34%", "33%"]
    if num_cols == 4:
        return ["15%", "40%", "23%", "22%"]
    pct = f"{round(100 / num_cols, 1)}%"
    return [pct] * num_cols


def _convert_md_table_to_html(md: str) -> str:
    """Converts standard markdown tables into styled .ws-table HTML with full-width cell writing lines."""
    table_pattern = re.compile(r'((?:^\|[^\n]+\|(?:[ \t]*\r?\n|$))+)', re.MULTILINE)

    def _rep_table(match):
        raw_table = match.group(1).strip()
        lines = [line.strip() for line in raw_table.splitlines() if line.strip()]
        if len(lines) < 2:
            return raw_table

        header_line = lines[0]
        sep_line = lines[1]
        if not re.match(r'^\|[\s\:\-\|]+\|$', sep_line):
            return raw_table

        headers = [h.strip() for h in header_line.strip('|').split('|')]
        col_widths = _infer_table_col_widths(headers)
        th_html = ''.join(
            f'<th style="width: {col_widths[i] if i < len(col_widths) else "auto"};">{h}</th>'
            for i, h in enumerate(headers)
        )

        rows_html = []
        for row_line in lines[2:]:
            cells = [c.strip() for c in row_line.strip('|').split('|')]
            td_html = ''.join(f'<td>{_format_table_cell_html(c)}</td>' for c in cells)
            rows_html.append(f'<tr>{td_html}</tr>')

        tbody_content = ''.join(rows_html)
        return f'<table class="ws-table"><thead><tr>{th_html}</tr></thead><tbody>{tbody_content}</tbody></table>\n'

    return table_pattern.sub(_rep_table, md)


def _convert_markdown_blocks_and_inlines(page_content: str) -> str:
    """
    Translates markdown blocks, lists, callouts, inline bold, and italics
    into clean, styled HTML elements suitable for web rendering and vector PDF print.
    Guarantees zero raw markdown syntax or formatting tokens leak into student or teacher layouts.
    """
    lines = page_content.split("\n")
    processed_lines = []
    in_callout = False
    callout_lines = []

    def flush_callout():
        nonlocal in_callout, callout_lines, processed_lines
        if callout_lines:
            inner_content = "<br>".join(callout_lines)
            processed_lines.append(
                f'<div class="ws-callout" style="background: #f8fafc; border: 1.5px solid #cbd5e1; border-left: 4px solid #1e3a8a; margin: 0.65rem 0; padding: 0.55rem 0.85rem;">{inner_content}</div>'
            )
            callout_lines = []
        in_callout = False

    for line in lines:
        stripped = line.strip()

        # Handle blockquotes
        if stripped.startswith(">"):
            in_callout = True
            clean_q = re.sub(r"^>\s*", "", stripped)
            callout_lines.append(clean_q)
            continue
        else:
            if in_callout:
                flush_callout()

        # Handle headings
        if stripped.startswith("####"):
            h_text = stripped.lstrip("#").strip()
            processed_lines.append(f'<div style="font-weight: 700; color: #1e3a8a; font-size: 0.90rem; margin: 0.65rem 0 0.25rem 0;">{h_text}</div>')
            continue
        elif stripped.startswith("###"):
            h_text = stripped.lstrip("#").strip()
            processed_lines.append(f'<div style="font-weight: 700; color: #0f172a; font-size: 0.95rem; margin: 0.75rem 0 0.30rem 0;">{h_text}</div>')
            continue

        # Handle checkbox list items (- [ ] ...)
        if re.match(r"^-\s*\[\s*\]\s+", stripped):
            cb_text = re.sub(r"^-\s*\[\s*\]\s+", "", stripped)
            processed_lines.append(f'<div class="ws-bullet-prompt" style="margin: 0.30rem 0 0.30rem 0.4rem; line-height: 1.45;"><span class="ws-checkbox"></span>{cb_text}</div>')
            continue

        # Handle bullet lists
        if re.match(r"^-\s+", stripped):
            b_text = re.sub(r"^-\s+", "", stripped)
            processed_lines.append(f'<div class="ws-bullet-prompt" style="margin: 0.25rem 0 0.25rem 0.5rem; line-height: 1.45;">• {b_text}</div>')
            continue

        # Handle numbered lists
        num_m = re.match(r"^(\d+)\.\s+(.*)", stripped)
        if num_m:
            processed_lines.append(f'<div style="margin: 0.30rem 0; line-height: 1.45;"><b>{num_m.group(1)}.</b> {num_m.group(2)}</div>')
            continue

        processed_lines.append(line)

    if in_callout:
        flush_callout()

    joined = "\n".join(processed_lines)

    # Paragraph formatting: wrap standalone text lines that are separated by blank lines in divs
    paragraphs = re.split(r"\n\s*\n", joined)
    out_paras = []
    for p in paragraphs:
        p_strip = p.strip()
        if not p_strip:
            continue
        if p_strip.startswith("<div") or p_strip.startswith("<table") or p_strip.startswith("<ul") or p_strip.startswith("<style"):
            out_paras.append(p_strip)
        else:
            lines_in_p = [l.strip() for l in p_strip.split("\n") if l.strip()]
            if len(lines_in_p) > 1:
                rebuilt = []
                for idx_l, ln_p in enumerate(lines_in_p):
                    is_blk = ln_p.startswith("<div") or ln_p.startswith("<table") or ln_p.startswith("<ul")
                    prev_blk = idx_l > 0 and (
                        lines_in_p[idx_l - 1].startswith("<div")
                        or lines_in_p[idx_l - 1].startswith("<table")
                        or lines_in_p[idx_l - 1].startswith("<ul")
                    )
                    if idx_l > 0 and not is_blk and not prev_blk:
                        rebuilt.append('<br style="margin-bottom: 0.35rem;">')
                    rebuilt.append(ln_p)
                out_paras.append(f'<div style="margin-bottom: 0.50rem; line-height: 1.45;">{"".join(rebuilt)}</div>')
            else:
                out_paras.append(f'<div style="margin-bottom: 0.50rem; line-height: 1.45;">{p_strip}</div>')
    joined = "\n".join(out_paras)

    # Convert inline bold and italics
    joined = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", joined)
    joined = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", joined)

    return joined


def format_booklet_for_web(booklet_md: str) -> str:
    """
    Transforms compiled booklet and standalone strategy markdown into spectacular,
    museum-quality HTML layouts matching the visual excellence of the model templates.
    """
    if not booklet_md:
        return ""

    pages = booklet_md.split("[PAGE_BREAK]")
    formatted_pages = []

    emoji_pattern = re.compile(
        "["
        "\U0001F300-\U0001F9FF"
        "\U00002600-\U000027BF"
        "\U0001FA00-\U0001FAFF"
        "\U00002702-\U000027B0"
        "]+",
        flags=re.UNICODE,
    )

    has_cover_page = bool(
        pages and re.search(r"^#\s+(?:Chapter|Capítulo)\s+\d+:", pages[0], flags=re.MULTILINE)
    )

    for page_idx, raw_page in enumerate(pages):
        page = emoji_pattern.sub("", raw_page)
        if not page.strip():
            continue

        # 0. Extract optional packed multi-section page metadata
        explicit_side = None
        packed_count = 0
        meta_m = re.search(
            r"^\s*\[PACKED_PAGE_META:\s*side=(left|right)\s*\|\s*count=(\d+)\]\s*\n*",
            page,
            flags=re.MULTILINE | re.IGNORECASE,
        )
        if meta_m:
            explicit_side = meta_m.group(1).lower()
            packed_count = int(meta_m.group(2))
            page = page[:meta_m.start()] + page[meta_m.end():]

        # 1. Convert markdown tables FIRST so standalone/trailing lines inside cells render at 100% cell width
        page = _convert_md_table_to_html(page)

        # 2. Convert handwriting lines outside tables: ASCII dots and underscores
        # 2a. Standalone lines become full-width writing lines
        page = re.sub(r"(?m)^\s*\.{10,}\s*$", '<div class="ws-dotted-line"></div>', page)
        page = re.sub(r"(?m)^\s*_{8,}\s*$", '<div class="ws-solid-line"></div>', page)

        # 2b. End-of-line prompt + writing line (open-ended responses & short label prompts)
        def _rep_eol_writing_line(m):
            prefix = m.group(1).strip()
            line_tok = m.group(2)
            is_dotted = line_tok.startswith(".")
            is_bullet = bool(re.match(r"^-\s+", prefix))
            clean_prefix = re.sub(r"^-\s+", "", prefix) if is_bullet else prefix
            vis_len = _visible_text_len(clean_prefix)

            # Short labels (e.g. "When?", "Where?", "Why?", "*because*") get a flex-fill line to the right margin
            if vis_len <= 26 and not re.match(r"^(?:Gist for|Idea clave para)\b", re.sub(r"[*_]+", "", clean_prefix).strip()):
                fill_cls = "ws-fill-dotted" if is_dotted else "ws-fill-solid"
                if is_bullet:
                    return (
                        f'<div class="ws-prompt-fill-row ws-bullet-prompt" style="margin: 0.25rem 0 0.25rem 0.5rem;">'
                        f'<span class="ws-prompt-fill-label">• {clean_prefix}</span>'
                        f'<span class="{fill_cls}"></span></div>'
                    )
                return (
                    f'<div class="ws-prompt-fill-row">'
                    f'<span class="ws-prompt-fill-label">{clean_prefix}</span>'
                    f'<span class="{fill_cls}"></span></div>'
                )

            # Longer prompts / stems get a full-width writing line directly underneath
            line_cls = "ws-dotted-line" if is_dotted else "ws-solid-line"
            return f'{prefix}\n<div class="{line_cls}"></div>'

        page = re.sub(
            r"(?m)^(?![<|])(.*\S)\s+(_{30,}|\.{25,})\.?\s*$",
            _rep_eol_writing_line,
            page,
        )

        # 2c. Remaining inline dots / underscores within sentences become proportionally sized fill-in blanks
        page = _replace_inline_blanks(page)

        # 3. Handle [CENTER_HEADING: ...]
        page = re.sub(
            r'\[CENTER_HEADING:\s*([^\]]+)\]',
            r'<div style="text-align: center; font-size: 1.05rem; font-weight: 700; color: #1e3a8a; margin: 1.15rem 0 0.5rem 0; letter-spacing: 0.02em;">\1</div>',
            page,
        )

        # 4. Handle [GRADE_BOX: ...]
        def _replace_grade_box(match):
            box_text = match.group(1).strip()
            return (
                f'<div class="ws-grade-box-wrapper" style="display: flex; justify-content: flex-end; margin: 1.15rem 0 0.35rem 0;">'
                f'<div class="ws-grade-box" style="font-size: 0.88rem; font-weight: 700; color: #1e3a8a; background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 4px; padding: 0.35rem 0.85rem; letter-spacing: 0.03em;">'
                f'{box_text}'
                f'</div></div>'
            )
        page = re.sub(r'\[GRADE_BOX:\s*([^\]]+)\]', _replace_grade_box, page)

        # 5. Check if page is an Exemplar page
        if re.search(r"^#\s+(?:Student Exemplar & Answer Key|Modelo y clave de respuestas para el docente):", page, flags=re.MULTILINE):
            is_es_ex = bool(re.search(r"Modelo y clave de respuestas", page, flags=re.IGNORECASE))
            def _rep_ex_header(m):
                sec_id = m.group(1).strip()
                strat = m.group(2).strip()
                badge_title = f"Modelo auténtico de estudiante de 8.º grado • Sec. {sec_id}" if is_es_ex else f"Authentic 8th-Grade Student Exemplar • Sec. {sec_id}"
                score_label = "Puntuación: 100/100" if is_es_ex else "Score: 100/100"
                return (
                    f'<div class="ws-title-badge ws-badge-green">{badge_title}</div>\n'
                    f'<div style="font-size: 1.15rem; font-weight: 700; color: #064e3b; margin: 0.15rem 0 0.25rem 0;">{strat} — <span style="color: #10b981;">{score_label}</span></div>\n'
                )
            page = re.sub(
                r"^#\s+(?:Student Exemplar & Answer Key|Modelo y clave de respuestas para el docente):\s*(?:Sec\.|Secs\.|Secciones|Sección)?\s*([^—]+?)\s*—\s*([^\n]+)",
                _rep_ex_header,
                page,
                flags=re.MULTILINE,
            )

            # Style Textbook Reference line
            def _rep_ref_line(m):
                lbl = m.group(1).strip()
                val = m.group(2).strip()
                return f'<div style="font-size: 0.82rem; color: #047857; margin-bottom: 0.75rem; border-bottom: 1px solid #bbf7d0; padding-bottom: 0.4rem;"><b>{lbl}:</b> {val}</div>'

            page = re.sub(
                r"^\*\*(Textbook Reference|Referencia del libro):\*\*\s*(.*?)(?=\n)",
                _rep_ref_line,
                page,
                flags=re.MULTILINE,
            )

            # Remove redundant headers
            page = re.sub(r"^###\s+(?:Authentic 8th-Grade Student Model Response|Respuesta modelo auténtica de estudiante de 8.º grado)\n+", "", page, flags=re.MULTILINE)
            page = re.sub(r"^>\s*\*(?:Student Response Sample for|Muestra de respuesta del estudiante para) [^\*]+\*:\n+", "", page, flags=re.MULTILINE)

            # Transform bullet exemplar answers into styled green pills
            def _rep_ex_bullet(m):
                label = m.group(1).strip()
                ans = m.group(2).strip()
                return (
                    f'<div style="margin-bottom: 0.75rem;">\n'
                    f'<div style="font-weight: 700; color: #064e3b; font-size: 0.86rem; margin-bottom: 0.2rem;">{label}:</div>\n'
                    f'<div class="ws-student-answer" style="display: block; padding: 0.45rem 0.65rem; font-size: 0.88rem; line-height: 1.45;">{ans}</div>\n'
                    f'</div>'
                )
            page = re.sub(
                r"^\s*-\s+\*\*([^\:]+)\:\s*(.*?)\*\*",
                _rep_ex_bullet,
                page,
                flags=re.MULTILINE,
            )

            # Style Textbook Source Grounding callout
            def _rep_grounding(m):
                lbl = m.group(1).strip()
                pg = m.group(2).strip()
                raw_txt = m.group(3).strip()
                clean_txt = re.sub(r'^[\s*"\']+|[\s*"\']+$', '', raw_txt)
                return (
                    f'<div class="ws-callout" style="background: #ffffff; border: 1.5px solid #a7f3d0; border-left: 5px solid #10b981; margin-top: 0.85rem; font-size: 0.83rem; color: #14532d;">\n'
                    f'<b>{lbl} (p. {pg}):</b> "<i>{clean_txt}</i>"\n'
                    f'</div>'
                )
            page = re.sub(
                r"^\*(Textbook Source Grounding|Fundamentación en el libro de texto) \((?:p\.|pág\.)\s*(\d+)\):\*\s*(.*)",
                _rep_grounding,
                page,
                flags=re.MULTILINE,
            )

            wrapped_page = f'<div class="ws-exemplar-container">\n{_convert_markdown_blocks_and_inlines(page.strip())}\n</div>'
            formatted_pages.append(wrapped_page)

        # 6. Check if page is Cover Page
        elif re.search(r"^#\s+(?:Chapter|Capítulo)\s+\d+:", page, flags=re.MULTILINE):
            is_es_cov = bool(re.search(r"^#\s+Capítulo\s+\d+:", page, flags=re.MULTILINE))
            def _rep_cov_header(m):
                prefix = m.group(1).strip()
                cnum = m.group(2).strip()
                ctitle = m.group(3).strip()
                edition = m.group(4).strip()
                is_scaf = ("scaffolded" in edition.lower()) or ("apoyo" in edition.lower())
                badge_cls = "ws-badge-amber" if is_scaf else "ws-badge-blue"
                if is_es_cov:
                    name_row = (
                        '<div class="ws-name-date-row" style="display: flex; justify-content: space-between; font-size: 0.78rem; color: #64748b; margin: 0.25rem 0 0.45rem 0; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.22rem;">'
                        '<span><b>Nombre:</b> ___________________________</span><span><b>Fecha:</b> _____________</span><span><b>Clase:</b> ________</span>'
                        '</div>\n'
                    )
                else:
                    name_row = (
                        '<div class="ws-name-date-row" style="display: flex; justify-content: space-between; font-size: 0.78rem; color: #64748b; margin: 0.25rem 0 0.45rem 0; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.22rem;">'
                        '<span><b>Name:</b> ___________________________</span><span><b>Date:</b> _____________</span><span><b>Class:</b> ________</span>'
                        '</div>\n'
                    )
                return (
                    f'<div class="ws-title-badge {badge_cls}">{prefix} {cnum} • {edition}</div>\n'
                    f'<div style="font-size: 1.18rem; font-weight: 800; color: #0f172a; margin: 0.15rem 0 0.25rem 0;">{prefix} {cnum}: {ctitle}</div>\n'
                    f'{name_row}'
                )
            page = re.sub(
                r"^#\s+(Chapter|Capítulo)\s+(\d+):\s*([^\n—]+)\s*—\s*([^\n]+)",
                _rep_cov_header,
                page,
                flags=re.MULTILINE,
            )
            row_count = len(re.findall(r"<tr\b", page))
            cov_cls = "ws-container ws-cover-compact" if row_count >= 10 else "ws-container"
            wrapped_page = f'<div class="{cov_cls}" style="border: 2px solid #3b82f6; background: #ffffff;">\n{_convert_markdown_blocks_and_inlines(page.strip())}\n</div>'
            formatted_pages.append(wrapped_page)

        # 7. Standard or Packed Student Section Handout
        elif re.search(r"^##\s+(?:Section|Sección|Sections|Secciones)\s+[\d\.\–\-,]+", page, flags=re.MULTILINE):
            is_es_page = bool(re.search(r"^##\s+(?:Sección|Secciones)", page, flags=re.MULTILINE))
            def _rep_handout_header(m):
                sec_lbl = m.group(1).strip()
                sec_id = m.group(2).strip()
                full_rest = m.group(3).strip()
                is_scaf = ("scaffolded" in full_rest.lower()) or ("apoyo" in full_rest.lower())

                pg_match = re.search(r'\((?:(?:Textbook|Libro de texto)\s+)?(?:pp?|págs?)\.\s*([^\)]+)\)', full_rest, flags=re.IGNORECASE)
                if pg_match:
                    pgs_str = f"(págs. {pg_match.group(1)})" if is_es_page else f"(pp. {pg_match.group(1)})"
                else:
                    pgs_str = ""

                clean_title = re.sub(r'\((?:(?:Textbook|Libro de texto)\s+)?(?:pp?|págs?)\.[^\)]+\)', '', full_rest, flags=re.IGNORECASE)
                clean_title = re.sub(r'\*?\([^\)]*(?:scaffolded|apoyo didáctico)[^\)]*\)\*?', '', clean_title, flags=re.IGNORECASE)
                clean_title = re.sub(r'\s*—\s*(?:Part|Parte)\s*2\s*$', '', clean_title, flags=re.IGNORECASE).strip()

                badge_cls = "ws-badge-amber" if is_scaf else "ws-badge-blue"
                pgs_formatted = f" <span style=\"font-size: 0.72rem; font-weight: 600; opacity: 0.9;\">{pgs_str}</span>" if pgs_str else ""

                if explicit_side in ("left", "right"):
                    is_right_page = (explicit_side == "right")
                else:
                    content_idx = (page_idx - 1) if (has_cover_page and page_idx > 0) else page_idx
                    is_right_page = (content_idx % 2 == 1) or ("part 2" in full_rest.lower()) or ("parte 2" in full_rest.lower())

                if is_es_page:
                    sec_name_clean = "Secciones" if "secc" in sec_lbl.lower() and "es" in sec_lbl.lower() else "Sección"
                    badge_markup = f'<div class="ws-title-badge-wrapper" style="margin-bottom: 0.35rem;"><span class="ws-title-badge {badge_cls}">Ficha de trabajo {sec_name_clean} {sec_id} • {clean_title}{pgs_formatted}</span></div>\n'
                    meta_row = "" if is_right_page else (
                        f'<div class="ws-name-date-row" style="display: flex; justify-content: space-between; font-size: 0.80rem; color: #64748b; margin-bottom: 0.65rem; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.30rem;">\n'
                        f'<span><b>Nombre:</b> ___________________________</span><span><b>Fecha:</b> _____________</span><span><b>Clase:</b> ________</span>\n'
                        f'</div>\n'
                    )
                else:
                    sec_name_clean = "Sections" if sec_lbl.lower().startswith("section") and sec_lbl.lower().endswith("s") else "Section"
                    badge_markup = f'<div class="ws-title-badge-wrapper" style="margin-bottom: 0.35rem;"><span class="ws-title-badge {badge_cls}">{sec_name_clean} {sec_id} Handout • {clean_title}{pgs_formatted}</span></div>\n'
                    meta_row = "" if is_right_page else (
                        f'<div class="ws-name-date-row" style="display: flex; justify-content: space-between; font-size: 0.80rem; color: #64748b; margin-bottom: 0.65rem; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.30rem;">\n'
                        f'<span><b>Name:</b> ___________________________</span><span><b>Date:</b> _____________</span><span><b>Class:</b> ________</span>\n'
                        f'</div>\n'
                    )
                return badge_markup + meta_row

            page = re.sub(
                r"^##\s+(Section|Sección|Sections|Secciones)\s+([\d\.\–\-]+(?:,\s*[\d\.]+)*):?\s+(.*)",
                _rep_handout_header,
                page,
                flags=re.MULTILINE,
            )

            # Style Strategy Focus badge (stripping any CCSS / ELA standards from student text)
            def _rep_strategy_focus(m):
                lbl = m.group(1).strip()
                focus_content = m.group(2).strip()
                clean_focus = re.sub(r"\s*\([A-Z]{3,4}\s+[^)]+\)", "", focus_content).strip()
                clean_focus = re.sub(r"(?i)optional\s+twr:\s*", "", clean_focus).strip()
                clean_focus = re.sub(r"(?i)^twr:\s*", "", clean_focus).strip()
                return (
                    f'<div class="ws-strategy-focus" style="background: #eff6ff; border: 1px solid #bfdbfe; border-left: 4px solid #3b82f6; border-radius: 6px; padding: 0.45rem 0.75rem; margin-bottom: 0.75rem; font-size: 0.85rem; color: #1e3a8a;">'
                    f'<b>{lbl}:</b> {clean_focus}'
                    f'</div>'
                )
            page = re.sub(
                r"^>\s*\*\*(Strategy Focus|Enfoque de la estrategia):\*\*\s*(.*?)(?=\n)",
                _rep_strategy_focus,
                page,
                flags=re.MULTILINE,
            )

            # Style Textbook Printed Main Idea callout
            def _rep_pmi_callout(m):
                lbl = m.group(1).strip()
                pg = m.group(2).strip()
                raw_txt = m.group(3).strip()
                clean_txt = re.sub(r'^[\s*"\']+|[\s*"\']+$', '', raw_txt)
                heading = f"{lbl} (pág. {pg})" if is_es_page else f"{lbl} (p. {pg})"
                return (
                    f'<div class="ws-callout ws-pmi-callout" style="background: #f8fafc; border: 1.5px solid #cbd5e1; border-left: 4px solid #1e3a8a; margin: 0.75rem 0;">\n'
                    f'<div style="font-size: 0.75rem; font-weight: 700; color: #1e3a8a; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.2rem;">{heading}</div>\n'
                    f'<div style="font-style: italic; color: #1e293b; font-size: 0.90rem;">"{clean_txt}"</div>\n'
                    f'</div>'
                )
            page = re.sub(
                r"^>\s*\*\*(Textbook (?:Printed|Basic) Main Idea|Idea principal(?: básica)? del libro(?: de texto)?)\s*\((?:p\.|pág\.)\s*(\d+)\):\*\*\s*(.*)",
                _rep_pmi_callout,
                page,
                flags=re.MULTILINE,
            )

            # Clean prompt subheading labels
            def _rep_gist_label(m):
                sh_name = m.group(1).strip()
                sub_label = "Idea clave de 10 palabras:" if is_es_page else "10-Word Subheading Gist:"
                return f'<div style="font-weight: 600; color: #1e3a8a; font-size: 0.88rem; margin: 0.65rem 0 0.15rem 0;">• {sh_name}:</div><div style="font-style: italic; color: #64748b; font-size: 0.80rem;">{sub_label}</div>'

            page = re.sub(
                r"^\s*-\s+\*\*(?:Gist for|Idea clave para)\s+([^\n:]+):\*\*",
                _rep_gist_label,
                page,
                flags=re.MULTILINE,
            )

            # Style sub-headings / parts
            page = re.sub(
                r"^###\s+([^\n]+)",
                r'<div style="font-weight: 700; color: #0f172a; font-size: 0.95rem; margin: 0.85rem 0 0.35rem 0;">\1</div>',
                page,
                flags=re.MULTILINE,
            )

            # Handle packed multi-section stacked blocks [PACKED_BLOCK_START: ...] ... [PACKED_BLOCK_END]
            if "[PACKED_BLOCK_START:" in page:
                block_pattern = re.compile(
                    r"\[PACKED_BLOCK_START:\s*([^\]]+)\]\s*\n(.*?)\n\s*\[PACKED_BLOCK_END\]",
                    flags=re.DOTALL,
                )
                first_m = block_pattern.search(page)
                last_end = 0
                card_htmls: list = []
                for bm in block_pattern.finditer(page):
                    meta_parts = [p.strip() for p in bm.group(1).split("|")]
                    b_code = meta_parts[0] if len(meta_parts) > 0 else ""
                    b_title = meta_parts[1] if len(meta_parts) > 1 else ""
                    b_pages = meta_parts[2] if len(meta_parts) > 2 else ""
                    b_strat = meta_parts[3] if len(meta_parts) > 3 else ""
                    b_ed = meta_parts[4].lower() if len(meta_parts) > 4 else "standard"
                    b_body_html = _convert_markdown_blocks_and_inlines(bm.group(2).strip())

                    pg_tag = f"(págs. {b_pages})" if (is_es_page and b_pages) else (f"(pp. {b_pages})" if b_pages else "")
                    scaf_cls = " ws-packed-block-scaf" if b_ed == "scaffolded" else ""
                    card_htmls.append(
                        f'<div class="ws-packed-block{scaf_cls}">'
                        f'<div class="ws-packed-block-header">'
                        f'<div><span class="ws-packed-block-title">Sec. {b_code}: {b_title}</span>'
                        f'<span class="ws-packed-block-pages">{pg_tag}</span></div>'
                        f'<div class="ws-packed-block-strat">{b_strat}</div>'
                        f'</div>'
                        f'<div class="ws-packed-block-body">{b_body_html}</div>'
                        f'</div>'
                    )
                    last_end = bm.end()

                prefix_html = _convert_markdown_blocks_and_inlines(page[:first_m.start()].strip()) if first_m else ""
                suffix_html = _convert_markdown_blocks_and_inlines(page[last_end:].strip()) if last_end else ""
                stack_html = f'<div class="ws-packed-blocks-stack">\n' + "\n".join(card_htmls) + "\n</div>"

                actual_cnt = max(packed_count, len(card_htmls))
                density_cls = "ws-packed-3up" if actual_cnt >= 3 else "ws-packed-2up"
                wrapped_page = (
                    f'<div class="ws-container ws-packed-page {density_cls}">\n'
                    f'{prefix_html}\n{stack_html}\n{suffix_html}\n'
                    f'</div>'
                )
            else:
                wrapped_page = f'<div class="ws-container">\n{_convert_markdown_blocks_and_inlines(page.strip())}\n</div>'
            formatted_pages.append(wrapped_page)

        else:
            formatted_pages.append(f'<div class="ws-container">\n{_convert_markdown_blocks_and_inlines(page.strip())}\n</div>')

    page_break_divider = (
        '\n\n<div style="margin: 2.5rem 0 2rem 0; border-top: 2px dashed #cbd5e1; text-align: center;">'
        '<span style="background: #ffffff; color: #64748b; font-size: 0.78rem; font-weight: 700; padding: 0.25rem 0.85rem; border: 1.5px solid #cbd5e1; border-radius: 9999px; position: relative; top: -12px; text-transform: uppercase; letter-spacing: 0.06em;">'
        'Page Break'
        '</span></div>\n\n'
    )

    full_html = page_break_divider.join(formatted_pages)
    return f"{COMMON_CSS}\n{full_html}"


HALF_SHEET_CSS = """
<style>
.half-sheet-page-wrapper {
    width: 100%;
    height: 10.10in;
    min-height: 10.10in;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-sizing: border-box;
}
.half-sheet-item {
    height: 4.88in;
    max-height: 4.92in;
    display: flex;
    flex-direction: column;
    box-sizing: border-box;
    overflow: hidden;
}
.ws-half-sheet {
    flex: 1 !important;
    height: 100% !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    box-sizing: border-box !important;
    padding: 0.35rem 0.65rem !important;
    font-size: 0.80rem !important;
    line-height: 1.30 !important;
    margin-bottom: 0 !important;
    box-shadow: none !important;
    border: 1.5px solid #cbd5e1 !important;
    border-radius: 6px !important;
}
.ws-half-sheet h2, .ws-half-sheet h3 {
    margin: 0.10rem 0 !important;
    font-size: 0.90rem !important;
}
.ws-half-sheet .ws-header-band {
    margin-bottom: 0.15rem !important;
    padding-bottom: 0.15rem !important;
}
.ws-half-sheet .ws-title-badge-wrapper {
    margin-bottom: 0.08rem !important;
}
.ws-half-sheet .ws-title-badge {
    margin-bottom: 0.06rem !important;
    padding: 0.08rem 0.35rem !important;
    font-size: 0.68rem !important;
}
.ws-half-sheet .ws-name-date-row {
    margin-bottom: 0.18rem !important;
    padding-bottom: 0.10rem !important;
    font-size: 0.74rem !important;
}
.ws-half-sheet .ws-strategy-focus {
    margin: 0.10rem 0 0.18rem 0 !important;
    padding: 0.15rem 0.45rem !important;
    font-size: 0.75rem !important;
    line-height: 1.20 !important;
}
.ws-half-sheet .ws-callout {
    margin: 0.12rem 0 0.20rem 0 !important;
    padding: 0.18rem 0.45rem !important;
    font-size: 0.76rem !important;
    line-height: 1.25 !important;
}
.ws-half-sheet .ws-bullet-prompt {
    margin: 0.12rem 0 0.04rem 0.35rem !important;
    font-size: 0.78rem !important;
    line-height: 1.25 !important;
}
.ws-half-sheet .ws-solid-line {
    height: 22px !important;
    border-bottom: 1.5px solid #64748b !important;
    margin: 2px 0 4px 0 !important;
}
.ws-half-sheet .ws-dotted-line {
    height: 20px !important;
    border-bottom: 1.5px dotted #94a3b8 !important;
    margin: 2px 0 4px 0 !important;
}
.ws-half-sheet .ws-prompt-fill-row {
    margin: 2px 0 4px 0 !important;
}
.ws-half-sheet .ws-fill-solid, .ws-half-sheet .ws-fill-dotted {
    height: 15px !important;
}
.ws-half-sheet .ws-inline-blank-md {
    min-width: 130px !important;
    width: 145px !important;
}
.ws-half-sheet .ws-inline-blank-lg {
    min-width: 185px !important;
    width: 210px !important;
}
.ws-half-sheet .ws-inline-blank-xl {
    min-width: 215px !important;
    width: 255px !important;
}
.ws-half-sheet .ws-table {
    margin: 0.15rem 0 0.20rem 0 !important;
}
.ws-half-sheet .ws-table th {
    padding: 0.15rem 0.35rem !important;
    font-size: 0.74rem !important;
}
.ws-half-sheet .ws-table td {
    padding: 0.20rem 0.35rem !important;
    font-size: 0.76rem !important;
    line-height: 1.25 !important;
}
.ws-half-sheet .ws-grade-box-wrapper {
    margin: 0.08rem 0 0 0 !important;
}
.ws-half-sheet .ws-grade-box {
    margin-top: 0 !important;
    padding: 0.08rem 0.30rem !important;
    font-size: 0.70rem !important;
}
.half-sheet-cut-divider {
    height: 0.22in;
    display: flex;
    align-items: center;
    box-sizing: border-box;
    margin: 0.04in 0;
}
.half-sheet-cut-divider::before {
    content: "";
    display: block;
    width: 100%;
    border-top: 2px dashed #94a3b8;
}
@media print {
    body {
        margin: 0 !important;
        padding: 0 !important;
    }
    .half-sheet-page-wrapper {
        height: 10.10in !important;
        min-height: 10.10in !important;
    }
    .half-sheet-item {
        height: 4.88in !important;
        page-break-inside: avoid !important;
        break-inside: avoid !important;
    }
    .half-sheet-cut-divider {
        page-break-inside: avoid !important;
        break-inside: avoid !important;
    }
}
</style>
"""


def format_half_sheet_2up(handout_html: str) -> str:
    """
    Transforms a single-page strategy worksheet HTML into an eco-friendly,
    2-Up Half-Sheet letter page (2 identical copies separated by a dashed cutting line).
    Saves 50% paper when photocopying for class sets.
    """
    if not handout_html:
        return ""

    # Strip existing style block so half sheet styles take precedence cleanly
    body = re.sub(r"^<style>.*?</style>\s*", "", handout_html, flags=re.DOTALL)

    # Apply ws-half-sheet compact class
    compact_body = body.replace('class="ws-container"', 'class="ws-container ws-half-sheet"')
    compact_body = compact_body.replace('class="ws-exemplar-container"', 'class="ws-exemplar-container ws-half-sheet"')

    return f"""{COMMON_CSS}
{HALF_SHEET_CSS}
<div class="half-sheet-page-wrapper">
    <div class="half-sheet-item">
        {compact_body}
    </div>
    <div class="half-sheet-cut-divider"></div>
    <div class="half-sheet-item">
        {compact_body}
    </div>
</div>
"""
