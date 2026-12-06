// Pure geometry for putting a settled layout on stage: where the camera frames the finished
// shape, and where each node sits while the shape blooms in.

export type Pt = { x: number; y: number };

/** Screen pixels covered by console chrome on each side of the canvas. */
export interface Clearance {
  left: number;
  right: number;
  top?: number;
  bottom?: number;
}

/** Camera centre in graph coordinates, and zoom. */
export interface View {
  x: number;
  y: number;
  k: number;
}

export const INTRO_MS = 1500;
// share of the intro by which the rim starts later than the core
const STAGGER = 0.3;
const FILL = 0.94;
// small neighbourhoods may come in close, but never so close a single node fills the stage
const MAX_ZOOM = 4;
const MIN_ZOOM = 0.04;

export const easeOutCubic = (t: number) => 1 - Math.pow(1 - t, 3);

/** A screen rectangle, as getBoundingClientRect reports it. */
export interface Box {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

/** Console chrome that sits over the canvas; null or empty boxes are not on screen. */
export interface Chrome {
  header?: Box | null;
  dock?: Box | null;
  /** panels that drop in under the header, such as the phone selection card */
  overlays?: (Box | null)[];
  leftPanels?: (Box | null)[];
  rightPanels?: (Box | null)[];
}

const shown = (box: Box | null | undefined): box is Box =>
  Boolean(box) && box!.right > box!.left && box!.bottom > box!.top;

// Dock items taller than a control row are panels: the open filter list or an answer card.
const DOCK_ROW = 120;
const DOCK_GAP = 14;

/**
 * Whether tall dock panels sit beside the graph rather than below it: in the corners of a desktop
 * screen, and on any landscape screen, where a band below would leave the graph no height.
 */
export function panelsBeside(size: { w: number; h: number }): boolean {
  return size.w >= 1024 || size.w > size.h;
}

/**
 * Sort the dock's items into what lies below the graph and what lies beside it. On a wide screen
 * a tall dock panel sits in a corner, so it pushes the graph sideways rather than squashing it
 * into the band above; on a narrow screen the dock spans the width and all of it stays below.
 */
export function splitDock(
  items: (Box | null)[],
  size: { w: number; h: number },
  wide: boolean,
): { dock: Box | null; leftPanels: Box[]; rightPanels: Box[] } {
  const drawn = items.filter(shown);
  const panels = wide ? drawn.filter((box) => box.bottom - box.top > DOCK_ROW) : [];
  const rows = drawn.filter((box) => !panels.includes(box));
  const top = Math.min(...rows.map((box) => box.top));
  return {
    dock: rows.length ? { left: 0, top: top - DOCK_GAP, right: size.w, bottom: size.h } : null,
    leftPanels: panels.filter((box) => box.left + box.right < size.w),
    rightPanels: panels.filter((box) => box.left + box.right >= size.w),
  };
}

/** The screen pixels each side of the canvas that chrome covers; frameView keeps the graph clear. */
export function chromeClearance(size: { w: number; h: number }, chrome: Chrome): Clearance {
  const left = Math.max(0, ...(chrome.leftPanels ?? []).filter(shown).map((box) => box.right));
  const right = Math.max(0, ...(chrome.rightPanels ?? []).filter(shown).map((box) => size.w - box.left));
  const top = Math.max(0, ...[chrome.header, ...(chrome.overlays ?? [])].filter(shown).map((box) => box.bottom));
  const bottom = shown(chrome.dock) ? Math.max(0, size.h - chrome.dock.top) : 0;
  return { left: Math.round(left), right: Math.round(right), top: Math.round(top), bottom: Math.round(bottom) };
}

export function frameView(points: Iterable<Pt>, size: { w: number; h: number }, clear?: Clearance): View | null {
  if (!size.w || !size.h) return null;
  let minX = Infinity;
  let minY = Infinity;
  let maxX = -Infinity;
  let maxY = -Infinity;
  for (const p of points) {
    minX = Math.min(minX, p.x);
    maxX = Math.max(maxX, p.x);
    minY = Math.min(minY, p.y);
    maxY = Math.max(maxY, p.y);
  }
  if (minX > maxX) return null;
  // Marks and labels reach well past their node centres, so the shape gets air around it.
  const phone = size.w < 600;
  const side = phone ? 36 : 80;
  // Keep clear of side panels too, as long as that still leaves the graph a real stage.
  const panelLeft = clear?.left ?? 0;
  const panelRight = clear?.right ?? 0;
  const roomy = size.w - panelLeft - panelRight > size.w * 0.38;
  const left = roomy ? Math.max(side, panelLeft + 28) : side;
  const right = roomy ? Math.max(side, panelRight + 28) : side;
  // A measured band between header and dock wins while it is still a usable stage.
  const bandTop = clear?.top;
  const bandBottom = clear?.bottom;
  const band = bandTop !== undefined && bandBottom !== undefined && size.h - bandTop - bandBottom >= 90;
  const top = band ? bandTop : phone ? 36 : 84;
  const bottom = band ? bandBottom : phone ? 36 : 124;
  const fit = Math.min(
    (size.w - left - right) / Math.max(1, maxX - minX),
    (size.h - top - bottom) / Math.max(1, maxY - minY),
    MAX_ZOOM,
  );
  const k = Math.max(MIN_ZOOM, fit * FILL);
  // centre the shape in the clear band, not the whole canvas
  return {
    x: (minX + maxX) / 2 - (left - right) / (2 * k),
    y: (minY + maxY) / 2 - (top - bottom) / (2 * k),
    k,
  };
}

/** The shape's centre and how far its rim reaches from it. */
export function bloomOrigin(points: Iterable<Pt>): { centre: Pt; reach: number } {
  const all = [...points];
  if (!all.length) return { centre: { x: 0, y: 0 }, reach: 0 };
  let cx = 0;
  let cy = 0;
  for (const p of all) {
    cx += p.x / all.length;
    cy += p.y / all.length;
  }
  let reach = 0;
  for (const p of all) reach = Math.max(reach, Math.hypot(p.x - cx, p.y - cy));
  return { centre: { x: cx, y: cy }, reach };
}

/** Where a node sits at intro progress t (0..1): drawn in and turned, then unfolding to its end. */
export function bloomPoint(end: Pt, centre: Pt, reach: number, t: number): Pt {
  const dx = end.x - centre.x;
  const dy = end.y - centre.y;
  // the core leads and the rim follows, so the shape unfolds rather than pops
  const lead = reach ? Math.hypot(dx, dy) / reach : 0;
  const e = easeOutCubic(Math.min(1, Math.max(0, (t - lead * STAGGER) / (1 - STAGGER))));
  const s = 0.74 + 0.26 * e;
  const a = (1 - e) * -0.16;
  return {
    x: centre.x + (dx * Math.cos(a) - dy * Math.sin(a)) * s,
    y: centre.y + (dx * Math.sin(a) + dy * Math.cos(a)) * s,
  };
}
