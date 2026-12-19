import { describe, expect, it } from "vitest";
import { DEFAULT_VIZ, formationTargets, GRAPH_PROFILES, isScene, plainEdge, THEMES, VIZ_PROFILES } from "./graph";

describe("graph views", () => {
  it("list each layer and relationship once, so every filter row keeps a unique key", () => {
    for (const view of GRAPH_PROFILES) {
      expect(new Set(view.layers).size, `${view.id} layers`).toBe(view.layers.length);
      expect(new Set(view.relationships).size, `${view.id} relationships`).toBe(view.relationships.length);
    }
  });
});

describe("looks", () => {
  it("open on the blue black hole", () => {
    expect(DEFAULT_VIZ.id).toBe("event-horizon");
    expect(DEFAULT_VIZ.preferredTheme).toBe("event-horizon");
  });

  it("pair every style with a theme that exists", () => {
    const themes = new Set(THEMES.map((theme) => theme.id));
    expect(VIZ_PROFILES.filter((viz) => !themes.has(viz.preferredTheme))).toEqual([]);
  });
});

describe("scenes", () => {
  const scenes = VIZ_PROFILES.filter((viz) => isScene(viz.formation));
  const at = (viz: (typeof scenes)[number], count: number) => [...formationTargets(viz.formation, Array.from({ length: count }, (_, i) => ({ id: `n${i}` }))).values()];
  const width = (points: { x: number }[]) => Math.max(...points.map((p) => p.x)) - Math.min(...points.map((p) => p.x));

  it("are Event Horizon, Dyson Sphere and Collider, each with a picture and a theme of its own", () => {
    expect(scenes.map((viz) => viz.name)).toEqual(["Event Horizon", "Dyson Sphere", "Collider"]);
    expect(new Set(scenes.map((viz) => viz.formation)).size).toBe(3);
    expect(new Set(scenes.map((viz) => viz.preferredTheme)).size).toBe(3);
  });

  it("give every node a place of its own, however many there are", () => {
    for (const viz of scenes) {
      for (const count of [1, 320, 700]) {
        const points = at(viz, count);
        expect(new Set(points.map(({ x, y }) => `${x},${y}`)).size, `${viz.name} with ${count}`).toBe(count);
      }
    }
  });

  it("spread a few nodes over the whole scene, so a small graph still frames it", () => {
    for (const viz of scenes) expect(width(at(viz, 12)), viz.name).toBeGreaterThan(width(at(viz, 480)) * 0.8);
  });
});

describe("plainEdge", () => {
  const edge = {
    id: "edge-1",
    relationship_type: "HAS_FEE",
    confidence: 0.92,
    provenance_label: "public projection",
  };

  it("maps a clicked canvas link back to node ids, so the inspector renders text, not node objects", () => {
    // the canvas engine swaps each link's ends for its live nodes and tags the link with its own fields
    const clicked = {
      ...edge,
      source: { id: "order-a", label: "Order A", x: 4, y: 9 },
      target: { id: "fee-b", label: "Platform Fee", x: -2, y: 1 },
      index: 7,
      __indexColor: "#00000b",
    };
    expect(plainEdge(clicked)).toEqual({ ...edge, source: "order-a", target: "fee-b" });
  });

  it("keeps ends that are still ids", () => {
    expect(plainEdge({ ...edge, source: "order-a", target: "fee-b" })).toEqual({ ...edge, source: "order-a", target: "fee-b" });
  });
});
