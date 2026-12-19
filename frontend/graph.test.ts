import { describe, expect, it } from "vitest";
import { DEFAULT_VIZ, formationPlaces, formationTargets, GRAPH_PROFILES, plainEdge, rampColor, THEMES, VIZ_PROFILES } from "./graph";

describe("graph views", () => {
  it("list each layer and relationship once, so every filter row keeps a unique key", () => {
    for (const view of GRAPH_PROFILES) {
      expect(new Set(view.layers).size, `${view.id} layers`).toBe(view.layers.length);
      expect(new Set(view.relationships).size, `${view.id} relationships`).toBe(view.relationships.length);
    }
  });
});

describe("looks", () => {
  it("open on Cortex in pink", () => {
    expect(DEFAULT_VIZ.id).toBe("cortex");
    expect(DEFAULT_VIZ.preferredTheme).toBe("rose");
  });

  it("pair every style with a theme that exists", () => {
    const themes = new Set(THEMES.map((theme) => theme.id));
    expect(VIZ_PROFILES.filter((viz) => !themes.has(viz.preferredTheme))).toEqual([]);
  });
});

describe("styles coloured by place", () => {
  const nodes = Array.from({ length: 320 }, (_, i) => ({ id: `n${i}` }));
  const placed = VIZ_PROFILES.filter((viz) => viz.colorMode === "place");

  it("are Event Horizon, Double Helix and Aurora, each with a shape and a theme of its own", () => {
    expect(placed.map((viz) => viz.name)).toEqual(["Event Horizon", "Double Helix", "Aurora"]);
    expect(new Set(placed.map((viz) => viz.formation)).size).toBe(3);
    expect(new Set(placed.map((viz) => viz.preferredTheme)).size).toBe(3);
  });

  it("give every node a tone and a light to be drawn with, at its formation's target", () => {
    for (const viz of placed) {
      const places = formationPlaces(viz.formation, nodes);
      const targets = formationTargets(viz.formation, nodes);
      expect(places.size).toBe(nodes.length);
      for (const [id, place] of places) {
        expect({ x: place.x, y: place.y }).toEqual(targets.get(id));
        expect(place.tone).toBeGreaterThanOrEqual(0);
        expect(place.tone).toBeLessThanOrEqual(1);
        expect(place.light).toBeGreaterThan(0);
        expect(place.light).toBeLessThanOrEqual(1);
      }
    }
  });

  it("keep the black hole dark: no node sits in its shadow above the disk", () => {
    const inside = [...formationPlaces("singularity", nodes).values()].filter(({ x, y }) => Math.hypot(x, y) < 150 && y < 0);
    expect(inside).toEqual([]);
  });
});

describe("rampColor", () => {
  it("blends between the ramp's colours and holds at its ends", () => {
    const ramp = ["#000000", "#ffffff", "#ff0000"];
    expect(rampColor(ramp, 0)).toBe("#000000");
    expect(rampColor(ramp, 0.25)).toBe("#808080");
    expect(rampColor(ramp, 0.5)).toBe("#ffffff");
    expect(rampColor(ramp, 2)).toBe("#ff0000");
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
