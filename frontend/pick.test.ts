import { describe, expect, it } from "vitest";
import { isTap, linkHitHalfWidth, nodeHitRadius, pickLink, pickNode } from "./pick";

describe("taps", () => {
  it("counts a press that stays within a few pixels as a tap", () => {
    expect(isTap({ x: 10, y: 10 }, { x: 13, y: 13 }, "mouse")).toBe(true);
    expect(isTap({ x: 10, y: 10 }, { x: 18, y: 10 }, "mouse")).toBe(false);
  });

  it("forgives a finger more drift than a mouse", () => {
    expect(isTap({ x: 0, y: 0 }, { x: 6, y: 6 }, "touch")).toBe(true);
    expect(isTap({ x: 0, y: 0 }, { x: 6, y: 6 }, "pen")).toBe(true);
    expect(isTap({ x: 0, y: 0 }, { x: 6, y: 6 }, "mouse")).toBe(false);
    expect(isTap({ x: 0, y: 0 }, { x: 12, y: 0 }, "touch")).toBe(false);
  });
});

describe("hit areas", () => {
  it("match the area drawn for the pointer when a mouse clicks", () => {
    // weight 4 at zoom 1: the 14 px floor outweighs the 7.2-unit mark
    expect(nodeHitRadius(4, 1, 1, "mouse")).toBeCloseTo(14);
    // zoomed in 4x the mark's own reach wins: (2.6 + 2 * 1.5) * 0.7 * 1.6
    expect(nodeHitRadius(4, 1, 4, "mouse")).toBeCloseTo(6.272);
  });

  it("give a finger a target at least 44 px across", () => {
    expect(nodeHitRadius(4, 1, 1, "touch") * 2).toBeCloseTo(44);
    // in graph units at zoom 2: 11 units are 22 screen pixels
    expect(nodeHitRadius(4, 1, 2, "touch")).toBeCloseTo(11);
  });

  it("keep a relationship band at least 12 px wide", () => {
    expect(linkHitHalfWidth(1) * 2).toBeCloseTo(12);
    expect(linkHitHalfWidth(4)).toBeCloseTo(4);
  });
});

describe("picking from live positions", () => {
  const nodes = [
    { id: "a", x: 0, y: 0 },
    { id: "b", x: 30, y: 0 },
  ];

  it("picks the nearest node whose hit area holds the point", () => {
    expect(pickNode(nodes, { x: 12, y: 0 }, () => 20)?.id).toBe("a");
    expect(pickNode(nodes, { x: 18, y: 0 }, () => 20)?.id).toBe("b");
  });

  it("finds no node outside every hit area", () => {
    expect(pickNode(nodes, { x: 0, y: 40 }, () => 20)).toBeNull();
  });

  it("honours each node's own radius", () => {
    const radius = (node: { id: string }) => (node.id === "a" ? 30 : 5);
    expect(pickNode(nodes, { x: 22, y: 0 }, radius)?.id).toBe("a");
  });

  it("picks the relationship whose band holds the point", () => {
    const links = [
      { id: "ab", source: nodes[0]!, target: nodes[1]! },
      { id: "low", source: { x: 0, y: 20 }, target: { x: 30, y: 20 } },
    ];
    expect(pickLink(links, { x: 15, y: 4 }, 6)?.id).toBe("ab");
    expect(pickLink(links, { x: 15, y: 17 }, 6)?.id).toBe("low");
    expect(pickLink(links, { x: 15, y: 10 }, 6)).toBeNull();
  });

  it("measures a band to the segment, not to the line through it", () => {
    const links = [{ id: "ab", source: nodes[0]!, target: nodes[1]! }];
    expect(pickLink(links, { x: 40, y: 0 }, 6)).toBeNull();
    expect(pickLink(links, { x: 34, y: 0 }, 6)?.id).toBe("ab");
  });

  it("skips relationships whose ends are not placed yet", () => {
    const links = [{ id: "raw", source: "a", target: "b" }];
    expect(pickLink(links, { x: 15, y: 0 }, 6)).toBeNull();
  });
});
