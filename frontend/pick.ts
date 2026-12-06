// What a tap or click lands on, read from where the graph is drawn now.
//
// The graph library finds the object under the pointer on a hidden hit map that it repaints at
// most every 800 ms, and it treats any pointer movement as a drag. A click straight after a pan or
// a camera glide would land on where things were, and a finger that drifts a pixel or two would
// select nothing. These helpers read live positions and give a finger some slack.

export type Pt = { x: number; y: number };

// How far a press may travel and still count as a tap, in screen pixels.
const MOUSE_SLOP = 5;
const TOUCH_SLOP = 10;
// The smallest hit radius in screen pixels: the mouse keeps the 14 px it always had, and a finger
// gets a 44 px target.
const MOUSE_FLOOR = 14;
const TOUCH_FLOOR = 22;

/** Whether a press released at `up` after going down at `down` is a tap rather than a drag. */
export function isTap(down: Pt, up: Pt, pointer: string): boolean {
  const slop = pointer === "mouse" ? MOUSE_SLOP : TOUCH_SLOP;
  return Math.hypot(up.x - down.x, up.y - down.y) <= slop;
}

/** The radius, in graph units, within which a node of this weight answers a pointer at zoom k. */
export function nodeHitRadius(weight: number, vizScale: number, k: number, pointer: string): number {
  const zoom = k || 1;
  // marks are drawn larger when the fit zooms out, so they stay legible
  const compensation = Math.min(2.2, Math.max(0.7, 0.8 / zoom));
  const floor = (pointer === "mouse" ? MOUSE_FLOOR : TOUCH_FLOOR) / zoom;
  return Math.max(floor, (2.6 + Math.sqrt(weight) * 1.5) * vizScale * compensation * 1.6);
}

/** Half the width, in graph units, of the band within which a relationship answers at zoom k. */
export function linkHitHalfWidth(k: number): number {
  return Math.max(12 / (k || 1), 8) / 2;
}

/** The node nearest the point among those whose hit area holds it. */
export function pickNode<N extends Pt>(nodes: readonly N[], at: Pt, radius: (node: N) => number): N | null {
  let best: N | null = null;
  let nearest = Infinity;
  for (const node of nodes) {
    const distance = Math.hypot(node.x - at.x, node.y - at.y);
    if (distance <= radius(node) && distance < nearest) {
      best = node;
      nearest = distance;
    }
  }
  return best;
}

function segmentDistance(p: Pt, a: Pt, b: Pt): number {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const length = dx * dx + dy * dy;
  const t = length ? Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / length)) : 0;
  return Math.hypot(p.x - (a.x + t * dx), p.y - (a.y + t * dy));
}

// The engine swaps a link's ends for node objects once it has placed them.
const placed = (end: unknown): end is Pt =>
  typeof end === "object" && end !== null && Number.isFinite((end as Pt).x) && Number.isFinite((end as Pt).y);

/** The relationship nearest the point among those whose band holds it. */
export function pickLink<L extends { source: unknown; target: unknown }>(
  links: readonly L[],
  at: Pt,
  halfWidth: number,
): L | null {
  let best: L | null = null;
  let nearest = Infinity;
  for (const link of links) {
    if (!placed(link.source) || !placed(link.target)) continue;
    const distance = segmentDistance(at, link.source, link.target);
    if (distance <= halfWidth && distance < nearest) {
      best = link;
      nearest = distance;
    }
  }
  return best;
}
