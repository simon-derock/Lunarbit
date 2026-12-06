// Settles the force layout with the same forces the live graph uses. A few hundred ticks over a
// few hundred nodes take a noticeable fraction of a second, so the console runs this in a worker
// (layout.worker.ts) and keeps the main thread free for the intro.
import { forceCenter, forceLink, forceManyBody, forceSimulation } from "d3-force-3d";
import { formForce, gravityForces, type ForceSettings } from "./forces";
import { formationTargets, type Formation } from "./graph";

type Pt = { x: number; y: number };

export interface LayoutRequest {
  key: string;
  nodes: { id: string; x: number; y: number }[];
  links: { source: string; target: string }[];
  targets: [string, Pt][];
  settings: ForceSettings;
}

export interface LayoutResult {
  key: string;
  positions: [string, Pt][];
}

const TICKS = 300;
const GOLDEN = Math.PI * (3 - Math.sqrt(5));

// Start from the formation itself, or from a calm golden-angle spiral for free layouts.
export function layoutRequest(
  key: string,
  nodes: { id: string }[],
  links: { source: string; target: string }[],
  formation: Formation,
  settings: ForceSettings,
): LayoutRequest {
  const targets = formationTargets(formation, nodes);
  return {
    key,
    nodes: nodes.map(({ id }, i) => {
      const seed = targets.get(id);
      const radius = 14 * Math.sqrt(i + 0.5);
      return { id, x: seed?.x ?? Math.cos(i * GOLDEN) * radius, y: seed?.y ?? Math.sin(i * GOLDEN) * radius };
    }),
    links: links.map(({ source, target }) => ({ source, target })),
    targets: [...targets],
    settings,
  };
}

export function settle({ key, nodes, links, targets, settings }: LayoutRequest): LayoutResult {
  const bodies = nodes.map((node) => ({ ...node }));
  const [gx, gy] = gravityForces(settings.gravity);
  const simulation = forceSimulation(bodies, 2)
    .stop()
    .force("charge", forceManyBody().strength(settings.charge))
    .force(
      "link",
      forceLink(links.map((link) => ({ ...link })))
        .id((node) => node.id)
        .distance(settings.linkDistance)
        .strength(settings.linkStrength),
    )
    .force("center", forceCenter().strength(settings.center))
    .force("x", gx)
    .force("y", gy)
    .force("form", formForce(new Map(targets), settings.form))
    .velocityDecay(0.62)
    // alpha falls from 1 to d3's resting threshold over exactly TICKS steps
    .alphaDecay(1 - Math.pow(0.001, 1 / TICKS));
  for (let i = 0; i < TICKS; i += 1) simulation.tick();
  return { key, positions: bodies.map((body) => [body.id, { x: body.x, y: body.y }]) };
}
