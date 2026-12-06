import { describe, expect, it } from "vitest";
import { LABEL_FAMILY, labelNeighbours, labelWidth } from "./labels";

describe("labelNeighbours", () => {
  const a = { id: "a", x: 0, y: 0 };
  const b = { id: "b", x: 10, y: 0 };
  const c = { id: "c", x: 0, y: 10 };
  const byId = new Map([a, b, c].map((node) => [node.id, node]));

  it("links each node to the nodes on its edges, both ways", () => {
    const neighbours = labelNeighbours([{ source: "a", target: "b" }, { source: "c", target: "a" }], byId);
    expect(neighbours.get("a")).toEqual([b, c]);
    expect(neighbours.get("b")).toEqual([a]);
    expect(neighbours.get("c")).toEqual([a]);
  });

  it("skips edges whose ends are not on the canvas", () => {
    const neighbours = labelNeighbours([{ source: "a", target: "gone" }], byId);
    expect(neighbours.size).toBe(0);
  });

  it("holds the live nodes, so labels follow a drag without rebuilding", () => {
    const neighbours = labelNeighbours([{ source: "a", target: "b" }], byId);
    b.x = 42;
    expect(neighbours.get("a")![0]!.x).toBe(42);
  });
});

describe("labelWidth", () => {
  // a stand-in canvas whose glyphs advance 0.55 of the font size, like many monospace fallbacks
  function fakeContext() {
    const calls: string[] = [];
    const ctx = {
      font: "400 9px serif",
      measureText(text: string) {
        calls.push(this.font);
        const px = Number(/(\d+(?:\.\d+)?)px/.exec(this.font)![1]);
        return { width: text.length * px * 0.55 } as TextMetrics;
      },
    };
    return { ctx, calls };
  }

  it("measures the real font, not a guess, and scales it to the label size", () => {
    const { ctx, calls } = fakeContext();
    expect(labelWidth(ctx, "Order AFDAID", 400, 10)).toBeCloseTo(12 * 10 * 0.55, 9);
    expect(calls).toEqual([`400 100px ${LABEL_FAMILY}`]);
  });

  it("measures each label once per weight, whatever the zoom", () => {
    const { ctx, calls } = fakeContext();
    labelWidth(ctx, "Tax INR 8", 500, 9);
    labelWidth(ctx, "Tax INR 8", 500, 14.5);
    labelWidth(ctx, "Tax INR 8", 400, 9);
    expect(calls).toHaveLength(2);
  });

  it("leaves the canvas font as it found it", () => {
    const { ctx } = fakeContext();
    ctx.font = `500 11px ${LABEL_FAMILY}`;
    labelWidth(ctx, "Invoice Total INR 257.25", 500, 11);
    expect(ctx.font).toBe(`500 11px ${LABEL_FAMILY}`);
  });
});
