import { describe, expect, it } from "vitest";
import { GRAPH_PROFILES } from "./graph";

describe("graph views", () => {
  it("list each layer and relationship once, so every filter row keeps a unique key", () => {
    for (const view of GRAPH_PROFILES) {
      expect(new Set(view.layers).size, `${view.id} layers`).toBe(view.layers.length);
      expect(new Set(view.relationships).size, `${view.id} relationships`).toBe(view.relationships.length);
    }
  });
});
