"""Interactive horizontal page tray component with drag-to-reorder and hover-to-merge."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import streamlit as st

from src.packet_builder import (
    MAX_BLOCKS_PER_PAGE,
    estimate_page_fill_pct,
    get_page_blocks,
)
from src.strategy_thumbnails import get_tile_by_code

MERGE_HOLD_MS = 1600

_TRAY_CSS = """
:host {
  display: block;
  width: 100%;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  user-select: none;
  -webkit-user-select: none;
  box-sizing: border-box;
}

*, *::before, *::after {
  box-sizing: border-box;
}

.tray-root {
  position: relative;
  width: 100%;
}

.tray-scroll-strip {
  position: relative;
  overflow-x: auto;
  overflow-y: hidden;
  display: flex;
  flex-wrap: nowrap;
  align-items: stretch;
  gap: 14px;
  padding: 0.55rem 0.45rem 1.05rem 0.45rem;
  scrollbar-width: thin;
  scrollbar-color: #3b82f6 #f1f5f9;
  -webkit-overflow-scrolling: touch;
}

.tray-scroll-strip::-webkit-scrollbar {
  height: 10px;
}

.tray-scroll-strip::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 6px;
}

.tray-scroll-strip::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 6px;
  border: 2px solid #f1f5f9;
}

.tray-scroll-strip::-webkit-scrollbar-thumb:hover {
  background: #1e3a8a;
}

.tray-tile {
  flex: 0 0 185px;
  min-width: 185px;
  max-width: 185px;
  width: 185px;
  min-height: 222px;
  border: 1.5px solid #cbd5e1;
  background: #ffffff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  border-radius: 10px;
  padding: 0.72rem;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: relative;
  cursor: grab;
  touch-action: pan-x;
  transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1),
              border-color 0.18s ease,
              box-shadow 0.2s ease,
              opacity 0.18s ease,
              background-color 0.18s ease;
  outline: none;
}

.tray-tile:hover:not(.is-drag-source) {
  transform: translateY(-3px) scale(1.02);
  border-color: #1e3a8a;
  box-shadow: 0 10px 22px -4px rgba(30, 58, 138, 0.15), 0 4px 10px -4px rgba(15, 23, 42, 0.07);
  z-index: 10;
}

.tray-tile:focus-visible {
  outline: 3px solid #2563eb;
  outline-offset: 2px;
}

.tray-tile.is-active {
  border: 2.5px solid #1e3a8a;
  background: #f0f7ff;
  box-shadow: 0 4px 12px rgba(30, 58, 138, 0.12);
}

.tray-tile.is-drag-source {
  opacity: 0.32;
  border: 2px dashed #64748b;
  background: #f8fafc;
  box-shadow: none;
  transform: scale(0.97);
}

.tray-tile.is-merge-target {
  transform: scale(1.045);
  border: 2.5px solid #2563eb;
  background: #eff6ff;
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.22), 0 14px 28px -4px rgba(30, 58, 138, 0.24);
  z-index: 25;
}

.tray-tile.is-merge-complete {
  transform: scale(1.06);
  border: 2.5px solid #10b981;
  background: #ecfdf5;
  box-shadow: 0 0 0 5px rgba(16, 185, 129, 0.28), 0 14px 28px -4px rgba(16, 185, 129, 0.25);
  z-index: 30;
}

.tray-tile.is-merge-blocked {
  border: 2px dashed #f59e0b;
  background: #fffbeb;
  box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.18);
  z-index: 20;
}

.tray-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 4px;
  margin-bottom: 0.22rem;
}

.tray-header.has-delete {
  padding-right: 24px;
}

.tray-title-wrap {
  display: flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
  flex: 1;
}

.drag-grip {
  display: inline-grid;
  grid-template-columns: repeat(2, 3px);
  gap: 2px;
  opacity: 0.45;
  flex-shrink: 0;
  transition: opacity 0.15s ease;
}

.tray-tile:hover .drag-grip {
  opacity: 0.9;
}

.drag-grip span {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: #64748b;
  display: block;
}

.tray-title {
  font-size: 0.82rem;
  font-weight: 700;
  color: #0f172a;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.status-pill {
  display: inline-block;
  padding: 2px 6px;
  border-radius: 9999px;
  font-size: 0.64rem;
  font-weight: 600;
  white-space: nowrap;
  flex-shrink: 0;
}

.status-pill.editing {
  background: #1e3a8a;
  color: #ffffff;
  font-weight: 700;
}

.status-pill.combined {
  background: #dbeafe;
  color: #1e40af;
}

.status-pill.gray {
  background: #f1f5f9;
  color: #475569;
}

.tray-subline {
  font-size: 0.73rem;
  font-weight: 600;
  color: #334155;
  margin-bottom: 0.24rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  display: flex;
  align-items: center;
  gap: 4px;
}

.tray-subline-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.scaf-pill {
  background: #fef3c7;
  color: #92400e;
  border-radius: 9999px;
  font-size: 0.60rem;
  font-weight: 700;
  padding: 0 5px;
  flex-shrink: 0;
}

.tray-sheet-mockup {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 0.42rem;
  height: 110px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  margin: 0.30rem 0;
  overflow: hidden;
  pointer-events: none;
  transition: transform 0.18s ease;
}

.tray-tile:hover:not(.is-drag-source) .tray-sheet-mockup {
  transform: scale(1.02);
}

.tray-sheet-mockup > div {
  width: 100%;
}

.mini-stack {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: space-evenly;
  gap: 3px;
}

.mini-card {
  width: 100%;
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-left: 3px solid #1e3a8a;
  border-radius: 3px;
  padding: 3px 5px;
  text-align: left;
}

.mini-card.scaf {
  border-left-color: #d97706;
}

.mini-card-title {
  font-size: 0.65rem;
  font-weight: 700;
  color: #0f172a;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.mini-card-line {
  height: 2px;
  background: #cbd5e1;
  border-radius: 1px;
  margin-top: 2px;
  width: 82%;
}

.fill-track {
  width: 100%;
  height: 4px;
  background: #e2e8f0;
  border-radius: 3px;
  overflow: hidden;
  margin-top: 3px;
}

.fill-bar {
  height: 100%;
  border-radius: 3px;
}

.tray-footer {
  font-size: 0.67rem;
  color: #64748b;
  text-align: center;
  margin-top: 0.22rem;
}

.tray-delete-btn {
  position: absolute;
  top: 7px;
  right: 8px;
  z-index: 15;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.68rem;
  font-weight: 700;
  line-height: 1;
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  color: #64748b;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.08);
  cursor: pointer;
  padding: 0;
  transition: all 0.14s ease;
}

.tray-delete-btn:hover {
  background: #fee2e2;
  border-color: #ef4444;
  color: #b91c1c;
  transform: scale(1.12);
}

.tray-add-card {
  flex: 0 0 185px;
  min-width: 185px;
  max-width: 185px;
  width: 185px;
  min-height: 222px;
  border: 2px dashed #94a3b8;
  background: #f8fafc;
  border-radius: 10px;
  padding: 0.75rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  cursor: pointer;
  font-family: inherit;
  transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
  outline: none;
}

.tray-add-card:hover {
  transform: translateY(-3px) scale(1.02);
  border-color: #1e3a8a;
  background: #eff6ff;
  box-shadow: 0 10px 22px -4px rgba(30, 58, 138, 0.14);
}

.tray-add-card:focus-visible {
  outline: 3px solid #2563eb;
  outline-offset: 2px;
}

.add-plus {
  font-size: 1.55rem;
  font-weight: 700;
  color: #1e3a8a;
  line-height: 1;
  margin-bottom: 0.35rem;
}

.add-title {
  font-size: 0.86rem;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 0.25rem;
}

.add-desc {
  font-size: 0.72rem;
  color: #64748b;
  line-height: 1.35;
}

/* Merge dwell overlay */
.merge-overlay {
  position: absolute;
  inset: 0;
  border-radius: 8px;
  background: rgba(239, 246, 255, 0.92);
  display: none;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 0.85rem;
  text-align: center;
  z-index: 20;
  pointer-events: none;
}

.tray-tile.is-merge-target .merge-overlay,
.tray-tile.is-merge-complete .merge-overlay,
.tray-tile.is-merge-blocked .merge-overlay {
  display: flex;
}

.tray-tile.is-merge-complete .merge-overlay {
  background: rgba(236, 253, 245, 0.94);
}

.tray-tile.is-merge-blocked .merge-overlay {
  background: rgba(255, 251, 235, 0.94);
}

.merge-badge {
  font-size: 0.72rem;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: #1d4ed8;
  background: #dbeafe;
  border: 1px solid #93c5fd;
  padding: 3px 9px;
  border-radius: 9999px;
  margin-bottom: 0.45rem;
}

.tray-tile.is-merge-complete .merge-badge {
  color: #065f46;
  background: #d1fae5;
  border-color: #6ee7b7;
}

.tray-tile.is-merge-blocked .merge-badge {
  color: #92400e;
  background: #fef3c7;
  border-color: #fcd34d;
}

.merge-detail {
  font-size: 0.76rem;
  font-weight: 700;
  color: #0f172a;
  line-height: 1.3;
  margin-bottom: 0.55rem;
}

.merge-progress-track {
  width: 100%;
  height: 8px;
  background: #dbeafe;
  border-radius: 9999px;
  overflow: hidden;
  border: 1px solid #bfdbfe;
}

.merge-progress-fill {
  width: 0%;
  height: 100%;
  background: linear-gradient(90deg, #2563eb 0%, #1d4ed8 100%);
  border-radius: 9999px;
}

.tray-tile.is-merge-complete .merge-progress-fill {
  background: #10b981;
}

.tray-tile.is-merge-blocked .merge-progress-track {
  display: none;
}

.merge-hint {
  font-size: 0.66rem;
  color: #475569;
  margin-top: 0.4rem;
  font-weight: 600;
}

/* Reorder insertion indicator */
.drop-indicator {
  position: absolute;
  top: 0.55rem;
  bottom: 1.05rem;
  width: 4px;
  background: #2563eb;
  border-radius: 4px;
  pointer-events: none;
  z-index: 40;
  display: none;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.22);
}

.drop-indicator::before,
.drop-indicator::after {
  content: "";
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #2563eb;
  border: 2px solid #ffffff;
}

.drop-indicator::before {
  top: -4px;
}

.drop-indicator::after {
  bottom: -4px;
}

/* Floating drag ghost */
.drag-ghost {
  position: fixed;
  top: 0;
  left: 0;
  width: 185px;
  pointer-events: none;
  z-index: 99999;
  transform: scale(0.94) rotate(1.4deg);
  box-shadow: 0 22px 44px -8px rgba(15, 23, 42, 0.26), 0 8px 18px -4px rgba(30, 58, 138, 0.20);
  border: 2.5px solid #2563eb;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.90);
  transition: transform 0.16s ease, opacity 0.16s ease, border-color 0.16s ease, background-color 0.16s ease;
}

.drag-ghost.is-hovering-merge {
  transform: scale(0.78) rotate(0deg);
  background: rgba(255, 255, 255, 0.35);
  border-color: #1d4ed8;
  box-shadow: 0 10px 24px rgba(30, 58, 138, 0.18);
}

.drag-ghost.is-hovering-merge > :not(.drag-ghost-hud) {
  opacity: 0.22;
}

.drag-ghost.is-hovering-blocked {
  transform: scale(0.84) rotate(0deg);
  background: rgba(255, 251, 235, 0.45);
  border-color: #f59e0b;
}

.drag-ghost.is-hovering-blocked > :not(.drag-ghost-hud) {
  opacity: 0.25;
}

.drag-ghost .tray-delete-btn {
  display: none;
}

.drag-ghost-hud {
  position: absolute;
  top: -14px;
  left: 50%;
  transform: translateX(-50%);
  background: #1e3a8a;
  color: #ffffff;
  font-size: 0.68rem;
  font-weight: 700;
  padding: 3px 10px;
  border-radius: 9999px;
  white-space: nowrap;
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.28);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  min-width: 112px;
}

.drag-ghost.is-hovering-merge .drag-ghost-hud {
  background: #1d4ed8;
  transform: translateX(-50%) scale(1.22);
}

.drag-ghost.is-hovering-blocked .drag-ghost-hud {
  background: #b45309;
  transform: translateX(-50%) scale(1.14);
}

.drag-ghost-hud-bar {
  width: 100%;
  height: 4px;
  background: rgba(255, 255, 255, 0.28);
  border-radius: 9999px;
  overflow: hidden;
  display: none;
}

.drag-ghost.is-hovering-merge .drag-ghost-hud-bar {
  display: block;
}

.drag-ghost-hud-fill {
  width: 0%;
  height: 100%;
  background: #60a5fa;
  border-radius: 9999px;
}

.tray-root.is-dragging {
  cursor: grabbing;
}

.tray-root.is-dragging .tray-tile {
  cursor: grabbing;
}
"""

_TRAY_JS = r"""
export default function(component) {
  const { data, setTriggerValue, parentElement } = component;
  const payload = data || {};
  const pages = Array.isArray(payload.pages) ? payload.pages : [];
  const maxBlocks = Number(payload.max_blocks || 4);
  const mergeHoldMs = Number(payload.merge_hold_ms || 1600);
  const scrollKey = "__curriculumTrayScrollLeft";

  const mount = parentElement.querySelector(".tray-mount") || parentElement;
  if (mount !== parentElement) {
    mount.innerHTML = "";
  } else {
    Array.from(parentElement.children).forEach((child) => {
      if (child.tagName !== "STYLE") {
        parentElement.removeChild(child);
      }
    });
  }

  const root = document.createElement("div");
  root.className = "tray-root";

  const strip = document.createElement("div");
  strip.className = "tray-scroll-strip";
  strip.setAttribute("role", "list");
  strip.setAttribute("aria-label", "Packet page tray");

  const dropIndicator = document.createElement("div");
  dropIndicator.className = "drop-indicator";
  strip.appendChild(dropIndicator);

  const emitAction = (actionObj) => {
    window[scrollKey] = strip.scrollLeft;
    const actionId = Date.now().toString(36) + "_" + Math.random().toString(36).slice(2, 8);
    setTriggerValue("action", Object.assign({}, actionObj, { id: actionId }));
  };

  const buildTileElement = (pg, isGhost = false) => {
    const tile = document.createElement("div");
    tile.className = "tray-tile" + (pg.is_active && !isGhost ? " is-active" : "");
    tile.dataset.idx = String(pg.idx);
    tile.dataset.blockCount = String(pg.block_count);
    tile.dataset.codesDisp = pg.codes_disp || "";
    if (!isGhost) {
      tile.setAttribute("role", "listitem");
      tile.setAttribute("tabindex", "0");
      tile.setAttribute(
        "aria-label",
        `Page ${pg.page_num}: Sec ${pg.codes_disp}. Click to edit, drag to reorder, or hold over another page to merge.`
      );
    }

    const topWrap = document.createElement("div");

    const header = document.createElement("div");
    header.className = "tray-header" + (pg.can_delete && !isGhost ? " has-delete" : "");

    const titleWrap = document.createElement("div");
    titleWrap.className = "tray-title-wrap";

    const grip = document.createElement("span");
    grip.className = "drag-grip";
    grip.setAttribute("aria-hidden", "true");
    for (let g = 0; g < 6; g++) {
      grip.appendChild(document.createElement("span"));
    }

    const titleSpan = document.createElement("span");
    titleSpan.className = "tray-title";
    titleSpan.textContent = `Pg ${pg.page_num}: Sec ${pg.codes_disp}`;

    titleWrap.appendChild(grip);
    titleWrap.appendChild(titleSpan);
    header.appendChild(titleWrap);

    const pill = document.createElement("span");
    const pillClass = pg.is_active
      ? "editing"
      : (pg.status_label === "Combined" ? "combined" : "gray");
    pill.className = "status-pill " + pillClass;
    pill.textContent = pg.status_label || "Standalone";
    header.appendChild(pill);
    topWrap.appendChild(header);

    const subline = document.createElement("div");
    subline.className = "tray-subline";
    const subText = document.createElement("span");
    subText.className = "tray-subline-text";
    subText.textContent = pg.sub_line_text || "";
    subline.appendChild(subText);
    if (pg.has_scaf_badge) {
      const scaf = document.createElement("span");
      scaf.className = "scaf-pill";
      scaf.textContent = "Scaf";
      subline.appendChild(scaf);
    }
    topWrap.appendChild(subline);

    const mockup = document.createElement("div");
    mockup.className = "tray-sheet-mockup";
    if (pg.block_count === 1) {
      mockup.innerHTML = pg.thumbnail_html || "";
    } else {
      const stack = document.createElement("div");
      stack.className = "mini-stack";
      const minis = Array.isArray(pg.mini_blocks) ? pg.mini_blocks : [];
      minis.forEach((mb) => {
        const mc = document.createElement("div");
        mc.className = "mini-card" + (mb.is_scaffolded ? " scaf" : "");
        const mt = document.createElement("div");
        mt.className = "mini-card-title";
        mt.textContent = `Sec ${mb.code} \u2022 ${mb.name}`;
        const ml = document.createElement("div");
        ml.className = "mini-card-line";
        mc.appendChild(mt);
        mc.appendChild(ml);
        stack.appendChild(mc);
      });
      mockup.appendChild(stack);
    }
    topWrap.appendChild(mockup);

    const fillTrack = document.createElement("div");
    fillTrack.className = "fill-track";
    const fillBar = document.createElement("div");
    fillBar.className = "fill-bar";
    fillBar.style.width = `${pg.fill_clamped || 8}%`;
    fillBar.style.backgroundColor = pg.fill_color || "#10b981";
    fillTrack.appendChild(fillBar);
    topWrap.appendChild(fillTrack);

    tile.appendChild(topWrap);

    const footer = document.createElement("div");
    footer.className = "tray-footer";
    footer.textContent = pg.is_active ? "Currently editing" : "Click to edit \u2022 Drag to move";
    tile.appendChild(footer);

    if (!isGhost) {
      const overlay = document.createElement("div");
      overlay.className = "merge-overlay";
      const mBadge = document.createElement("div");
      mBadge.className = "merge-badge";
      mBadge.textContent = "Hold to merge";
      const mDetail = document.createElement("div");
      mDetail.className = "merge-detail";
      const mTrack = document.createElement("div");
      mTrack.className = "merge-progress-track";
      const mFill = document.createElement("div");
      mFill.className = "merge-progress-fill";
      mTrack.appendChild(mFill);
      const mHint = document.createElement("div");
      mHint.className = "merge-hint";
      mHint.textContent = "Keep holding to combine";
      overlay.appendChild(mBadge);
      overlay.appendChild(mDetail);
      overlay.appendChild(mTrack);
      overlay.appendChild(mHint);
      tile.appendChild(overlay);

      if (pg.can_delete) {
        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "tray-delete-btn";
        delBtn.textContent = "X";
        delBtn.title = `Remove Page ${pg.page_num} from packet`;
        delBtn.setAttribute("aria-label", `Remove Page ${pg.page_num} from packet`);
        delBtn.addEventListener("pointerdown", (ev) => {
          ev.stopPropagation();
        });
        delBtn.addEventListener("click", (ev) => {
          ev.stopPropagation();
          ev.preventDefault();
          emitAction({ type: "delete", idx: pg.idx });
        });
        tile.appendChild(delBtn);
      }
    }

    return tile;
  };

  const tileEls = [];
  pages.forEach((pg) => {
    const el = buildTileElement(pg, false);
    tileEls.push(el);
    strip.appendChild(el);
  });

  // "+ Add Major Spread" card
  const addCard = document.createElement("button");
  addCard.type = "button";
  addCard.className = "tray-add-card";
  addCard.setAttribute("aria-label", "Add Major Spread");
  const addPlus = document.createElement("div");
  addPlus.className = "add-plus";
  addPlus.textContent = "+";
  const addTitle = document.createElement("div");
  addTitle.className = "add-title";
  addTitle.textContent = "Add Major Spread";
  const addDesc = document.createElement("div");
  addDesc.className = "add-desc";
  addDesc.textContent = "Append next 2-page major section spread";
  addCard.appendChild(addPlus);
  addCard.appendChild(addTitle);
  addCard.appendChild(addDesc);
  addCard.addEventListener("click", () => {
    emitAction({ type: "add_spread" });
  });
  strip.appendChild(addCard);

  root.appendChild(strip);
  mount.appendChild(root);

  // Restore scroll position across Streamlit reruns
  if (typeof window[scrollKey] === "number") {
    strip.scrollLeft = window[scrollKey];
  }
  const onStripScroll = () => {
    window[scrollKey] = strip.scrollLeft;
  };
  strip.addEventListener("scroll", onStripScroll, { passive: true });

  // Drag-and-merge state
  const DRAG_THRESHOLD_PX = 6;
  let pointerId = null;
  let sourceIdx = null;
  let startX = 0;
  let startY = 0;
  let lastX = 0;
  let lastY = 0;
  let grabOffsetX = 0;
  let grabOffsetY = 0;
  let fixedOriginX = 0;
  let fixedOriginY = 0;
  let isDragging = false;
  let ghostEl = null;
  let hoverTargetIdx = null;
  let hoverBlockedIdx = null;
  let hoverStartTime = 0;
  let activeInsertIdx = null;
  let rafId = null;
  let mergeFired = false;

  const resetGhostHud = () => {
    if (!ghostEl || sourceIdx === null) return;
    ghostEl.classList.remove("is-hovering-merge", "is-hovering-blocked");
    const hudLabel = ghostEl.querySelector(".drag-ghost-hud-label");
    const hudFill = ghostEl.querySelector(".drag-ghost-hud-fill");
    if (hudLabel) hudLabel.textContent = `Moving Pg ${pages[sourceIdx].page_num}`;
    if (hudFill) hudFill.style.width = "0%";
  };

  const clearTargetStates = () => {
    tileEls.forEach((el) => {
      el.classList.remove("is-merge-target", "is-merge-complete", "is-merge-blocked");
      const fill = el.querySelector(".merge-progress-fill");
      if (fill) fill.style.width = "0%";
    });
    resetGhostHud();
    hoverTargetIdx = null;
    hoverBlockedIdx = null;
    hoverStartTime = 0;
  };

  const hideDropIndicator = () => {
    dropIndicator.style.display = "none";
    activeInsertIdx = null;
  };

  const cleanupDrag = (keepCompleteFlash = false) => {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (ghostEl && ghostEl.parentNode) {
      ghostEl.parentNode.removeChild(ghostEl);
    }
    ghostEl = null;
    root.classList.remove("is-dragging");
    tileEls.forEach((el) => {
      el.classList.remove("is-drag-source");
    });
    if (!keepCompleteFlash) {
      clearTargetStates();
    }
    hideDropIndicator();
    pointerId = null;
    sourceIdx = null;
    isDragging = false;
    mergeFired = false;
  };

  const showDropIndicatorAt = (insertIdx) => {
    if (tileEls.length === 0) return;
    const stripRect = strip.getBoundingClientRect();
    let xInStrip = 0;
    if (insertIdx <= 0) {
      const firstRect = tileEls[0].getBoundingClientRect();
      xInStrip = (firstRect.left - stripRect.left) + strip.scrollLeft - 9;
    } else if (insertIdx >= tileEls.length) {
      const lastRect = tileEls[tileEls.length - 1].getBoundingClientRect();
      xInStrip = (lastRect.right - stripRect.left) + strip.scrollLeft + 5;
    } else {
      const prevRect = tileEls[insertIdx - 1].getBoundingClientRect();
      const nextRect = tileEls[insertIdx].getBoundingClientRect();
      const midViewport = (prevRect.right + nextRect.left) / 2;
      xInStrip = (midViewport - stripRect.left) + strip.scrollLeft - 2;
    }
    dropIndicator.style.left = `${Math.max(2, Math.round(xInStrip))}px`;
    dropIndicator.style.display = "block";
    activeInsertIdx = insertIdx;
  };

  const updateHitTesting = (now) => {
    if (!isDragging || sourceIdx === null || mergeFired) return;

    const stripRect = strip.getBoundingClientRect();
    const inBand =
      lastY >= stripRect.top - 75 &&
      lastY <= stripRect.bottom + 75 &&
      lastX >= stripRect.left - 65 &&
      lastX <= stripRect.right + 65;

    if (!inBand) {
      clearTargetStates();
      hideDropIndicator();
      return;
    }

    const srcPage = pages[sourceIdx];
    const srcBlocks = srcPage ? Number(srcPage.block_count || 1) : 1;

    // 1. Check center merge zones on all other tiles
    let foundMergeIdx = null;
    for (let i = 0; i < tileEls.length; i++) {
      if (i === sourceIdx) continue;
      const r = tileEls[i].getBoundingClientRect();
      const edgePad = r.width * 0.20;
      if (
        lastX >= r.left + edgePad &&
        lastX <= r.right - edgePad &&
        lastY >= r.top - 14 &&
        lastY <= r.bottom + 14
      ) {
        foundMergeIdx = i;
        break;
      }
    }

    if (foundMergeIdx !== null) {
      hideDropIndicator();
      const tgtPage = pages[foundMergeIdx];
      const tgtBlocks = tgtPage ? Number(tgtPage.block_count || 1) : 1;
      const totalBlocks = srcBlocks + tgtBlocks;
      const targetEl = tileEls[foundMergeIdx];

      if (totalBlocks > maxBlocks) {
        if (hoverBlockedIdx !== foundMergeIdx) {
          clearTargetStates();
          hoverBlockedIdx = foundMergeIdx;
          targetEl.classList.add("is-merge-blocked");
          const badge = targetEl.querySelector(".merge-badge");
          const detail = targetEl.querySelector(".merge-detail");
          const hint = targetEl.querySelector(".merge-hint");
          if (badge) badge.textContent = "Page Full";
          if (detail) detail.textContent = `Max ${maxBlocks} sections per page`;
          if (hint) hint.textContent = `Would combine ${totalBlocks} blocks`;
          if (ghostEl) {
            ghostEl.classList.add("is-hovering-blocked");
            const hudLabel = ghostEl.querySelector(".drag-ghost-hud-label");
            if (hudLabel) hudLabel.textContent = `Max ${maxBlocks} sections/page`;
          }
        }
        return;
      }

      if (hoverTargetIdx !== foundMergeIdx) {
        clearTargetStates();
        hoverTargetIdx = foundMergeIdx;
        hoverStartTime = now;
        targetEl.classList.add("is-merge-target");
        const badge = targetEl.querySelector(".merge-badge");
        const detail = targetEl.querySelector(".merge-detail");
        const hint = targetEl.querySelector(".merge-hint");
        if (badge) badge.textContent = "Hold to merge";
        if (detail) {
          detail.textContent = `Sec ${tgtPage.codes_disp} + Sec ${srcPage.codes_disp}`;
        }
        if (hint) {
          hint.textContent = `Combines into ${totalBlocks} stacked blocks`;
        }
        if (ghostEl) {
          ghostEl.classList.add("is-hovering-merge");
          const hudLabel = ghostEl.querySelector(".drag-ghost-hud-label");
          if (hudLabel) hudLabel.textContent = `Hold to merge -> Pg ${tgtPage.page_num}`;
        }
      }

      const elapsed = now - hoverStartTime;
      const pct = Math.min(100, Math.max(0, (elapsed / mergeHoldMs) * 100));
      const fill = targetEl.querySelector(".merge-progress-fill");
      if (fill) {
        fill.style.width = `${pct.toFixed(1)}%`;
      }
      if (ghostEl) {
        const hudFill = ghostEl.querySelector(".drag-ghost-hud-fill");
        if (hudFill) hudFill.style.width = `${pct.toFixed(1)}%`;
      }

      if (elapsed >= mergeHoldMs) {
        mergeFired = true;
        const srcIdxToEmit = sourceIdx;
        const tgtIdxToEmit = foundMergeIdx;
        targetEl.classList.remove("is-merge-target");
        targetEl.classList.add("is-merge-complete");
        const badge = targetEl.querySelector(".merge-badge");
        const hint = targetEl.querySelector(".merge-hint");
        if (badge) badge.textContent = "Merged!";
        if (hint) hint.textContent = "Combining pages...";
        if (fill) fill.style.width = "100%";
        cleanupDrag(true);
        emitAction({
          type: "merge",
          source_idx: srcIdxToEmit,
          target_idx: tgtIdxToEmit,
        });
      }
      return;
    }

    // 2. Otherwise evaluate reorder insertion slot between tiles
    clearTargetStates();
    let insertIdx = tileEls.length;
    for (let k = 0; k < tileEls.length; k++) {
      const r = tileEls[k].getBoundingClientRect();
      if (lastX < r.left + r.width / 2) {
        insertIdx = k;
        break;
      }
    }

    if (insertIdx === sourceIdx || insertIdx === sourceIdx + 1) {
      hideDropIndicator();
    } else {
      showDropIndicatorAt(insertIdx);
    }
  };

  const tick = (now) => {
    if (!isDragging || mergeFired) return;

    // Auto-scroll strip when dragging near left/right edges
    const stripRect = strip.getBoundingClientRect();
    const edgeZone = 56;
    if (lastX < stripRect.left + edgeZone && strip.scrollLeft > 0) {
      const factor = Math.max(0.2, (stripRect.left + edgeZone - lastX) / edgeZone);
      strip.scrollLeft = Math.max(0, strip.scrollLeft - Math.round(10 * factor));
    } else if (
      lastX > stripRect.right - edgeZone &&
      strip.scrollLeft < strip.scrollWidth - strip.clientWidth
    ) {
      const factor = Math.max(0.2, (lastX - (stripRect.right - edgeZone)) / edgeZone);
      strip.scrollLeft = Math.min(
        strip.scrollWidth - strip.clientWidth,
        strip.scrollLeft + Math.round(10 * factor)
      );
    }

    updateHitTesting(now);
    if (isDragging && !mergeFired) {
      rafId = requestAnimationFrame(tick);
    }
  };

  const startDragVisuals = () => {
    if (sourceIdx === null) return;
    isDragging = true;
    root.classList.add("is-dragging");
    const srcEl = tileEls[sourceIdx];
    const srcRect = srcEl.getBoundingClientRect();
    grabOffsetX = startX - srcRect.left;
    grabOffsetY = startY - srcRect.top;
    srcEl.classList.add("is-drag-source");

    const ghost = buildTileElement(pages[sourceIdx], true);
    ghost.classList.add("drag-ghost");
    const hud = document.createElement("div");
    hud.className = "drag-ghost-hud";
    const hudLabel = document.createElement("span");
    hudLabel.className = "drag-ghost-hud-label";
    hudLabel.textContent = `Moving Pg ${pages[sourceIdx].page_num}`;
    const hudBar = document.createElement("div");
    hudBar.className = "drag-ghost-hud-bar";
    const hudFill = document.createElement("div");
    hudFill.className = "drag-ghost-hud-fill";
    hudBar.appendChild(hudFill);
    hud.appendChild(hudLabel);
    hud.appendChild(hudBar);
    ghost.appendChild(hud);
    root.appendChild(ghost);

    // Measure fixed coordinate origin in case an ancestor has transform/contain
    ghost.style.left = "0px";
    ghost.style.top = "0px";
    const probeRect = ghost.getBoundingClientRect();
    fixedOriginX = probeRect.left;
    fixedOriginY = probeRect.top;

    ghost.style.left = `${lastX - grabOffsetX - fixedOriginX}px`;
    ghost.style.top = `${lastY - grabOffsetY - fixedOriginY}px`;
    ghostEl = ghost;

    rafId = requestAnimationFrame(tick);
  };

  const onWindowPointerMove = (ev) => {
    if (pointerId === null || ev.pointerId !== pointerId) return;
    lastX = ev.clientX;
    lastY = ev.clientY;

    if (!isDragging) {
      const dist = Math.hypot(lastX - startX, lastY - startY);
      if (dist >= DRAG_THRESHOLD_PX) {
        startDragVisuals();
      }
      return;
    }

    ev.preventDefault();
    if (ghostEl) {
      ghostEl.style.left = `${lastX - grabOffsetX - fixedOriginX}px`;
      ghostEl.style.top = `${lastY - grabOffsetY - fixedOriginY}px`;
    }
  };

  const onWindowPointerUp = (ev) => {
    if (pointerId === null || ev.pointerId !== pointerId) return;
    const clickedIdx = sourceIdx;
    const wasDragging = isDragging;
    const dropSlot = activeInsertIdx;
    const alreadyMerged = mergeFired;

    cleanupDrag(false);

    if (alreadyMerged) return;

    if (!wasDragging && clickedIdx !== null) {
      emitAction({ type: "select", idx: clickedIdx });
    } else if (wasDragging && clickedIdx !== null && dropSlot !== null) {
      emitAction({ type: "reorder", source_idx: clickedIdx, insert_idx: dropSlot });
    }
  };

  const onWindowPointerCancel = (ev) => {
    if (pointerId === null || ev.pointerId !== pointerId) return;
    cleanupDrag(false);
  };

  const onKeyDown = (ev) => {
    if (ev.key === "Escape" && isDragging) {
      ev.preventDefault();
      cleanupDrag(false);
    }
  };

  tileEls.forEach((el, idx) => {
    el.addEventListener("dragstart", (ev) => {
      ev.preventDefault();
    });

    el.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0) return;
      if (ev.target && ev.target.closest && ev.target.closest(".tray-delete-btn")) {
        return;
      }
      pointerId = ev.pointerId;
      sourceIdx = idx;
      startX = ev.clientX;
      startY = ev.clientY;
      lastX = ev.clientX;
      lastY = ev.clientY;
      isDragging = false;
      mergeFired = false;
    });

    el.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        emitAction({ type: "select", idx });
      }
    });
  });

  window.addEventListener("pointermove", onWindowPointerMove, { passive: false });
  window.addEventListener("pointerup", onWindowPointerUp);
  window.addEventListener("pointercancel", onWindowPointerCancel);
  window.addEventListener("keydown", onKeyDown);

  return () => {
    cleanupDrag(false);
    strip.removeEventListener("scroll", onStripScroll);
    window.removeEventListener("pointermove", onWindowPointerMove);
    window.removeEventListener("pointerup", onWindowPointerUp);
    window.removeEventListener("pointercancel", onWindowPointerCancel);
    window.removeEventListener("keydown", onKeyDown);
  };
}
"""

_PAGE_TRAY_COMPONENT = st.components.v2.component(
    "packet_page_tray",
    html='<div class="tray-mount"></div>',
    css=_TRAY_CSS,
    js=_TRAY_JS,
    isolate_styles=True,
)


def build_tray_component_payload(
    tray_pages: List[Dict[str, Any]],
    active_idx: int,
    merge_hold_ms: int = MERGE_HOLD_MS,
) -> Dict[str, Any]:
    """Builds JSON-serializable tile metadata for the interactive page tray component."""
    pages_payload: List[Dict[str, Any]] = []
    can_delete = len(tray_pages) > 1

    for i, page in enumerate(tray_pages):
        is_active = (i == active_idx)
        p_blocks = get_page_blocks(page)
        n_blks = len(p_blocks)
        p_mode = page.get("page_mode", "standalone")
        p_side = page.get("spread_side", "left")
        has_spread = bool(page.get("spread_id"))

        sec_codes_list = [str(b.get("section_meta", {}).get("section_code", "?")) for b in p_blocks]
        codes_disp = (
            ", ".join(sec_codes_list)
            if len(sec_codes_list) <= 3
            else f"{sec_codes_list[0]}-{sec_codes_list[-1]}"
        )
        _, _, fill_pct = estimate_page_fill_pct(page)
        fill_clamped = min(100, max(8, fill_pct))
        fill_color = "#10b981" if fill_pct <= 92 else ("#f59e0b" if fill_pct <= 106 else "#ef4444")

        if is_active:
            status_label = "Editing"
        elif p_mode == "packed":
            if has_spread:
                status_label = "Left Pg" if p_side == "left" else "Right Pg"
            else:
                status_label = "Combined"
        else:
            status_label = "Standalone"

        clean_thumb = ""
        mini_blocks: List[Dict[str, Any]] = []
        has_scaf_badge = False

        if n_blks == 1:
            b0 = p_blocks[0]
            t_match = get_tile_by_code(b0.get("strategy_code", ""))
            if t_match:
                clean_thumb = re.sub(
                    r">\s*\n\s*<",
                    "><",
                    re.sub(r"\n\s*", " ", t_match["thumbnail_svg"].strip()),
                )
            sub_line_text = (
                t_match["name"]
                if t_match
                else b0.get("strategy_code", "").replace("_", " ").title()
            )
            has_scaf_badge = bool(b0.get("is_scaffolded"))
        else:
            for blk in p_blocks:
                bc = str(blk.get("section_meta", {}).get("section_code", "?"))
                tm = get_tile_by_code(blk.get("strategy_code", ""))
                bn = tm["name"] if tm else blk.get("strategy_code", "").replace("_", " ").title()
                mini_blocks.append(
                    {
                        "code": bc,
                        "name": bn,
                        "is_scaffolded": bool(blk.get("is_scaffolded")),
                    }
                )
            sub_line_text = f"{n_blks} Sections Stacked ({fill_pct}% fit)"

        pages_payload.append(
            {
                "idx": i,
                "page_num": i + 1,
                "is_active": is_active,
                "codes_disp": codes_disp,
                "sec_codes": sec_codes_list,
                "block_count": n_blks,
                "page_mode": p_mode,
                "spread_side": p_side,
                "status_label": status_label,
                "sub_line_text": sub_line_text,
                "has_scaf_badge": has_scaf_badge,
                "thumbnail_html": clean_thumb,
                "mini_blocks": mini_blocks,
                "fill_pct": fill_pct,
                "fill_clamped": fill_clamped,
                "fill_color": fill_color,
                "can_delete": can_delete,
            }
        )

    return {
        "pages": pages_payload,
        "max_blocks": MAX_BLOCKS_PER_PAGE,
        "merge_hold_ms": merge_hold_ms,
    }


def render_interactive_page_tray(
    tray_pages: List[Dict[str, Any]],
    active_idx: int,
    key: str = "packet_page_tray",
) -> Optional[Dict[str, Any]]:
    """Mounts the interactive drag-and-merge tray and returns any triggered user action."""
    payload = build_tray_component_payload(tray_pages, active_idx)
    result = _PAGE_TRAY_COMPONENT(
        key=key,
        data=payload,
        width="stretch",
        height="content",
        on_action_change=lambda: None,
    )
    action = getattr(result, "action", None)
    if isinstance(action, dict):
        return action
    return None
