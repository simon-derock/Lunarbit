import { describe, expect, it } from "vitest";
import { forceSettings } from "./forces";
import { formationTargets, VIZ_PROFILES, type VizProfile } from "./graph";
import { layoutRequest, settle } from "./layout";

// Hubs with spokes on a ring, so every node has neighbours and the graph is one piece.
function sample(count = 60) {
  const nodes = Array.from({ length: count }, (_, i) => ({ id: `n${i}`, label: `node ${i}` }));
  const links = nodes.flatMap((node, i) => {
    const out = [{ source: node.id, target: nodes[(i + 1) % count]!.id, relationship_type: "NEXT" }];
    if (i % 6 !== 0) out.push({ source: node.id, target: nodes[i - (i % 6)]!.id, relationship_type: "HUB" });
    return out;
  });
  return { nodes, links };
}

function requestFor(viz: VizProfile) {
  const { nodes, links } = sample();
  return layoutRequest(viz.id, nodes, links, viz.formation, forceSettings(viz));
}

const formed = VIZ_PROFILES.filter((viz) => viz.formStrength > 0);
const free = VIZ_PROFILES.filter((viz) => viz.formStrength === 0);

describe("layoutRequest", () => {
  it("starts formed layouts on their formation", () => {
    for (const viz of formed) {
      const { nodes } = sample();
      const request = requestFor(viz);
      const targets = [...formationTargets(viz.formation, nodes)];
      expect(request.targets).toEqual(targets);
      expect(request.nodes.map(({ id, x, y }) => [id, { x, y }])).toEqual(targets);
    }
  });

  it("starts free layouts on a golden-angle spiral with no two nodes stacked", () => {
    const request = requestFor(free[0]!);
    const radii = request.nodes.map(({ x, y }) => Math.hypot(x, y));
    expect(request.targets).toEqual([]);
    expect(new Set(request.nodes.map(({ x, y }) => `${x.toFixed(3)},${y.toFixed(3)}`)).size).toBe(radii.length);
    expect(radii).toEqual([...radii].sort((a, b) => a - b));
  });

  it("hands the worker only ids, positions and endpoints", () => {
    const request = requestFor(formed[0]!);
    expect(Object.keys(request.nodes[0]!)).toEqual(["id", "x", "y"]);
    expect(Object.keys(request.links[0]!)).toEqual(["source", "target"]);
  });
});

describe("settle", () => {
  it("settles the same graph to the same place every time", () => {
    for (const viz of [formed[0]!, free[0]!]) {
      expect(settle(requestFor(viz))).toEqual(settle(requestFor(viz)));
    }
  });

  it("returns a finite resting place for every node in every style", () => {
    for (const viz of VIZ_PROFILES) {
      const request = requestFor(viz);
      const result = settle(request);
      expect(result.key).toBe(viz.id);
      expect(result.positions.map(([id]) => id)).toEqual(request.nodes.map(({ id }) => id));
      expect(result.positions.every(([, at]) => Number.isFinite(at.x) && Number.isFinite(at.y))).toBe(true);
    }
  });

  it("rests formed styles on their silhouette", () => {
    for (const viz of formed) {
      const request = requestFor(viz);
      const targets = new Map(request.targets);
      const offsets = settle(request)
        .positions.map(([id, at]) => Math.hypot(at.x - targets.get(id)!.x, at.y - targets.get(id)!.y))
        .sort((a, b) => a - b);
      // formations span roughly 950 px; a settled node sits within a few pixels of its place
      expect(offsets[Math.floor(offsets.length / 2)]).toBeLessThan(4);
    }
  });
});
