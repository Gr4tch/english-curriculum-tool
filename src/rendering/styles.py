"""Single source of truth for worksheet preview and print CSS."""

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
.ws-inline-blank-sm { min-width: 120px; width: 132px; }
.ws-inline-blank-md { min-width: 160px; width: 180px; }
.ws-inline-blank-lg { min-width: 230px; width: 265px; max-width: 100%; }
.ws-inline-blank-xl { min-width: 270px; width: 320px; max-width: 100%; }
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

/* Dual Perspectives Side-by-Side Comparison Cards (Matches Strategy Thumbnail) */
.ws-dual-grid {
    display: flex;
    gap: 0.75rem;
    align-items: stretch;
    margin: 0.75rem 0;
    page-break-inside: avoid;
    break-inside: avoid;
}
.ws-dual-card {
    flex: 1 1 50%;
    min-width: 0;
    border-radius: 6px;
    padding: 0.75rem 0.90rem;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
}
.ws-dual-side-a {
    background: #eff6ff;
    border: 1.5px solid #bfdbfe;
}
.ws-dual-side-b {
    background: #f0fdf4;
    border: 1.5px solid #bbf7d0;
}
.ws-dual-card-header {
    font-size: 0.88rem;
    font-weight: 800;
    line-height: 1.3;
    margin-bottom: 0.20rem;
}
.ws-dual-side-a .ws-dual-card-header { color: #1e3a8a; }
.ws-dual-side-b .ws-dual-card-header { color: #166534; }
.ws-dual-card-sub {
    font-size: 0.75rem;
    font-weight: 600;
    margin-bottom: 0.45rem;
    padding-bottom: 0.30rem;
}
.ws-dual-side-a .ws-dual-card-sub {
    color: #3b5998;
    border-bottom: 1px solid #bfdbfe;
}
.ws-dual-side-b .ws-dual-card-sub {
    color: #15803d;
    border-bottom: 1px solid #bbf7d0;
}
.ws-dual-starter {
    font-size: 0.83rem;
    font-style: italic;
    color: #334155;
    line-height: 1.4;
    margin-bottom: 0.15rem;
}
.ws-dual-lines {
    display: flex;
    flex-direction: column;
    flex: 1 1 auto;
    justify-content: flex-start;
}
.ws-dual-card .ws-dotted-line {
    border-bottom: 1.5px dotted #94a3b8;
    height: 24px;
    margin: 4px 0 6px 0;
}

/* Packed Multi-Section 2-Page Spread Layouts */
.ws-packed-page {
    padding: 0.70rem 0.85rem !important;
    line-height: 1.36 !important;
    font-size: 0.83rem !important;
}
.ws-packed-page .ws-title-badge-wrapper { margin-bottom: 0.22rem !important; }
.ws-packed-page .ws-title-badge { font-size: 0.72rem !important; padding: 0.15rem 0.48rem !important; margin-bottom: 0.15rem !important; }
.ws-packed-page .ws-name-date-row { font-size: 0.76rem !important; margin-bottom: 0.40rem !important; padding-bottom: 0.22rem !important; }
.ws-packed-blocks-stack { display: flex; flex-direction: column; gap: 0.50rem; }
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
.ws-packed-block-scaf { border-left-color: #d97706; }
.ws-packed-block-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.5rem;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 0.22rem;
    margin-bottom: 0.35rem;
}
.ws-packed-block-title { font-size: 0.86rem; font-weight: 800; color: #0f172a; }
.ws-packed-block-pages { font-size: 0.75rem; font-weight: 600; color: #475569; margin-left: 0.25rem; }
.ws-packed-block-strat { font-size: 0.73rem; font-weight: 600; color: #475569; white-space: nowrap; }
.ws-packed-page .ws-callout { padding: 0.38rem 0.60rem !important; margin: 0.30rem 0 !important; font-size: 0.79rem !important; line-height: 1.32 !important; }
.ws-packed-page .ws-table { margin: 0.32rem 0 !important; font-size: 0.79rem !important; }
.ws-packed-page .ws-table th { padding: 0.30rem 0.48rem !important; font-size: 0.76rem !important; }
.ws-packed-page .ws-table td { padding: 0.34rem 0.48rem !important; font-size: 0.78rem !important; line-height: 1.32 !important; }
.ws-packed-page .ws-solid-line { height: 18px !important; margin: 2px 0 4px 0 !important; }
.ws-packed-page .ws-dotted-line { height: 17px !important; margin: 2px 0 4px 0 !important; }
.ws-packed-page .ws-prompt-fill-row { margin: 2px 0 4px 0 !important; }
.ws-packed-page .ws-inline-blank { min-width: 82px !important; width: 96px !important; }
.ws-packed-page .ws-inline-blank-md { min-width: 118px !important; width: 136px !important; }
.ws-packed-page .ws-inline-blank-lg { min-width: 165px !important; width: 195px !important; }
.ws-packed-page .ws-grade-box-wrapper { margin: 0.45rem 0 0.05rem 0 !important; }
.ws-packed-page .ws-grade-box { font-size: 0.78rem !important; padding: 0.22rem 0.65rem !important; }
.ws-packed-page .ws-dual-grid { gap: 0.50rem !important; margin: 0.35rem 0 !important; }
.ws-packed-page .ws-dual-card { padding: 0.45rem 0.60rem !important; }
.ws-packed-page .ws-dual-card-header { font-size: 0.80rem !important; }
.ws-packed-page .ws-dual-card-sub { font-size: 0.70rem !important; margin-bottom: 0.25rem !important; padding-bottom: 0.18rem !important; }
.ws-packed-page .ws-dual-card .ws-dotted-line { height: 19px !important; margin: 2px 0 4px 0 !important; }

/* Extra-tight density when 3+ subsections share a single Letter page */
.ws-packed-3up { padding: 0.50rem 0.70rem !important; font-size: 0.76rem !important; line-height: 1.26 !important; }
.ws-packed-3up .ws-packed-blocks-stack { gap: 0.34rem !important; }
.ws-packed-3up .ws-packed-block { padding: 0.30rem 0.50rem !important; }
.ws-packed-3up .ws-packed-block-header { padding-bottom: 0.14rem !important; margin-bottom: 0.22rem !important; }
.ws-packed-3up .ws-packed-block-title { font-size: 0.80rem !important; }
.ws-packed-3up .ws-packed-block-pages, .ws-packed-3up .ws-packed-block-strat { font-size: 0.69rem !important; }
.ws-packed-3up .ws-callout { padding: 0.24rem 0.45rem !important; margin: 0.18rem 0 !important; font-size: 0.73rem !important; }
.ws-packed-3up .ws-table { margin: 0.20rem 0 !important; font-size: 0.73rem !important; }
.ws-packed-3up .ws-table th { padding: 0.20rem 0.38rem !important; font-size: 0.70rem !important; }
.ws-packed-3up .ws-table td { padding: 0.22rem 0.38rem !important; font-size: 0.72rem !important; line-height: 1.22 !important; }
.ws-packed-3up .ws-solid-line { height: 15px !important; margin: 1px 0 3px 0 !important; }
.ws-packed-3up .ws-dotted-line { height: 14px !important; margin: 1px 0 3px 0 !important; }
.ws-packed-3up .ws-bullet-prompt { margin: 0.12rem 0 0.12rem 0.35rem !important; line-height: 1.24 !important; }
.ws-packed-3up .ws-grade-box-wrapper { margin: 0.28rem 0 0 0 !important; }
.ws-packed-3up .ws-dual-grid { gap: 0.38rem !important; margin: 0.22rem 0 !important; }
.ws-packed-3up .ws-dual-card { padding: 0.32rem 0.45rem !important; }
.ws-packed-3up .ws-dual-card-header { font-size: 0.74rem !important; }
.ws-packed-3up .ws-dual-card-sub { font-size: 0.65rem !important; margin-bottom: 0.16rem !important; padding-bottom: 0.12rem !important; }
.ws-packed-3up .ws-dual-card .ws-dotted-line { height: 15px !important; margin: 1px 0 3px 0 !important; }

/* Compact cover page styling when a full chapter booklet has 9+ sections */
.ws-cover-compact { padding: 0.60rem 0.80rem !important; font-size: 0.77rem !important; line-height: 1.28 !important; }
.ws-cover-compact .ws-table { margin: 0.30rem 0 !important; font-size: 0.72rem !important; }
.ws-cover-compact .ws-table th { padding: 0.22rem 0.40rem !important; font-size: 0.71rem !important; }
.ws-cover-compact .ws-table td { padding: 0.18rem 0.40rem !important; font-size: 0.71rem !important; line-height: 1.22 !important; }
.ws-cover-compact .ws-solid-line { height: 14px !important; margin: 1px 0 2px 0 !important; }
</style>
"""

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
.ws-half-sheet h2, .ws-half-sheet h3 { margin: 0.10rem 0 !important; font-size: 0.90rem !important; }
.ws-half-sheet .ws-header-band { margin-bottom: 0.15rem !important; padding-bottom: 0.15rem !important; }
.ws-half-sheet .ws-title-badge-wrapper { margin-bottom: 0.08rem !important; }
.ws-half-sheet .ws-title-badge { margin-bottom: 0.06rem !important; padding: 0.08rem 0.35rem !important; font-size: 0.68rem !important; }
.ws-half-sheet .ws-name-date-row { margin-bottom: 0.18rem !important; padding-bottom: 0.10rem !important; font-size: 0.74rem !important; }
.ws-half-sheet .ws-strategy-focus { margin: 0.10rem 0 0.18rem 0 !important; padding: 0.15rem 0.45rem !important; font-size: 0.75rem !important; line-height: 1.20 !important; }
.ws-half-sheet .ws-callout { margin: 0.12rem 0 0.20rem 0 !important; padding: 0.18rem 0.45rem !important; font-size: 0.76rem !important; line-height: 1.25 !important; }
.ws-half-sheet .ws-bullet-prompt { margin: 0.12rem 0 0.04rem 0.35rem !important; font-size: 0.78rem !important; line-height: 1.25 !important; }
.ws-half-sheet .ws-solid-line { height: 22px !important; border-bottom: 1.5px solid #64748b !important; margin: 2px 0 4px 0 !important; }
.ws-half-sheet .ws-dotted-line { height: 20px !important; border-bottom: 1.5px dotted #94a3b8 !important; margin: 2px 0 4px 0 !important; }
.ws-half-sheet .ws-prompt-fill-row { margin: 2px 0 4px 0 !important; }
.ws-half-sheet .ws-fill-solid, .ws-half-sheet .ws-fill-dotted { height: 15px !important; }
.ws-half-sheet .ws-inline-blank-md { min-width: 130px !important; width: 145px !important; }
.ws-half-sheet .ws-inline-blank-lg { min-width: 185px !important; width: 210px !important; }
.ws-half-sheet .ws-inline-blank-xl { min-width: 215px !important; width: 255px !important; }
.ws-half-sheet .ws-table { margin: 0.15rem 0 0.20rem 0 !important; }
.ws-half-sheet .ws-table th { padding: 0.15rem 0.35rem !important; font-size: 0.74rem !important; }
.ws-half-sheet .ws-table td { padding: 0.20rem 0.35rem !important; font-size: 0.76rem !important; line-height: 1.25 !important; }
.ws-half-sheet .ws-dual-grid { gap: 0.45rem !important; margin: 0.20rem 0 !important; }
.ws-half-sheet .ws-dual-card { padding: 0.40rem 0.55rem !important; }
.ws-half-sheet .ws-dual-card-header { font-size: 0.78rem !important; margin-bottom: 0.12rem !important; }
.ws-half-sheet .ws-dual-card-sub { font-size: 0.68rem !important; margin-bottom: 0.22rem !important; padding-bottom: 0.14rem !important; }
.ws-half-sheet .ws-dual-starter { font-size: 0.74rem !important; }
.ws-half-sheet .ws-dual-card .ws-dotted-line { height: 20px !important; margin: 2px 0 4px 0 !important; }
.ws-half-sheet .ws-grade-box-wrapper { margin: 0.08rem 0 0 0 !important; }
.ws-half-sheet .ws-grade-box { margin-top: 0 !important; padding: 0.08rem 0.30rem !important; font-size: 0.70rem !important; }
.half-sheet-cut-divider { height: 0.22in; display: flex; align-items: center; box-sizing: border-box; margin: 0.04in 0; }
.half-sheet-cut-divider::before { content: ""; display: block; width: 100%; border-top: 2px dashed #94a3b8; }
@media print {
    body { margin: 0 !important; padding: 0 !important; }
    .half-sheet-page-wrapper { height: 10.10in !important; min-height: 10.10in !important; }
    .half-sheet-item { height: 4.88in !important; page-break-inside: avoid !important; break-inside: avoid !important; }
    .half-sheet-cut-divider { page-break-inside: avoid !important; break-inside: avoid !important; }
}
</style>
"""
