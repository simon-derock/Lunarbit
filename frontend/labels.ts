// Label bookkeeping the canvas would otherwise redo on every frame.

type Placed = { id: string; x: number; y: number };

export const LABEL_FAMILY = '"IBM Plex Mono", ui-monospace, monospace';

/**
 * Who sits next to whom, built once per graph. The entries are the live canvas nodes, so label
 * placement reads current positions through it while the graph blooms in or a node is dragged.
 */
export function labelNeighbours<T extends Placed>(
  links: readonly { source: string; target: string }[],
  byId: ReadonlyMap<string, T>,
): Map<string, T[]> {
  const neighbours = new Map<string, T[]>();
  const add = (from: T, to: T) => {
    const list = neighbours.get(from.id);
    if (list) list.push(to);
    else neighbours.set(from.id, [to]);
  };
  for (const link of links) {
    const source = byId.get(link.source);
    const target = byId.get(link.target);
    if (!source || !target) continue;
    add(source, target);
    add(target, source);
  }
  return neighbours;
}

// Widths at a 1 px font, per weight and label. Lunarbit ships no webfont, so the reader's
// monospace fallback decides the advance; measure it once and scale, rather than guess.
const unitWidths = new Map<string, number>();
const MAX_CACHED = 5000;

export function labelWidth(
  ctx: Pick<CanvasRenderingContext2D, "font" | "measureText">,
  label: string,
  weight: number,
  size: number,
): number {
  const key = `${weight}|${label}`;
  let unit = unitWidths.get(key);
  if (unit === undefined) {
    const font = ctx.font;
    ctx.font = `${weight} 100px ${LABEL_FAMILY}`;
    unit = ctx.measureText(label).width / 100;
    ctx.font = font;
    if (unitWidths.size >= MAX_CACHED) unitWidths.clear();
    unitWidths.set(key, unit);
  }
  return unit * size;
}
