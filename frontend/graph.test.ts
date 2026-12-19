import { describe, expect, it } from "vitest";
import { DEFAULT_VIZ, GRAPH_PROFILES, plainEdge, THEMES, VIZ_PROFILES } from "./graph";

describe("graph views", () => {
  it("list each layer and relationship once, so every filter row keeps a unique key", () => {
    for (const view of GRAPH_PROFILES) {
      expect(new Set(view.layers).size, `${view.id} layers`).toBe(view.layers.length);
      expect(new Set(view.relationships).size, `${view.id} relationships`).toBe(view.relationships.length);
    }
  });
});

describe("looks", () => {
  it("open on Cortex in Obsidian Observatory", () => {
    expect(DEFAULT_VIZ.id).toBe("cortex");
    expect(DEFAULT_VIZ.preferredTheme).toBe("obsidian-observatory");
  });

  it("pair every style with a theme that exists", () => {
    const themes = new Set(THEMES.map((theme) => theme.id));
    expect(VIZ_PROFILES.filter((viz) => !themes.has(viz.preferredTheme))).toEqual([]);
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
