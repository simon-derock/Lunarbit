import { describe, expect, it } from "vitest";
import { bloomOrigin, bloomPoint, chromeClearance, frameView, panelsBeside, splitDock, type View } from "./camera";

type Pt = { x: number; y: number };

const shape: Pt[] = [
  { x: -300, y: -120 },
  { x: 500, y: 80 },
  { x: 100, y: 200 },
];
const desktop = { w: 1440, h: 900 };
const onScreen = (view: View, size: { w: number; h: number }, p: Pt) => ({
  x: size.w / 2 + (p.x - view.x) * view.k,
  y: size.h / 2 + (p.y - view.y) * view.k,
});

describe("frameView", () => {
  it("centres the finished shape in the stage left between open panels", () => {
    const clear = { left: 216, right: 320 };
    const view = frameView(shape, desktop, clear)!;
    const middle = onScreen(view, desktop, { x: 100, y: 40 });
    expect(middle.x).toBeCloseTo((216 + 28 + (desktop.w - 320 - 28)) / 2, 6);
    expect(middle.y).toBeCloseTo((84 + (desktop.h - 124)) / 2, 6);
  });

  it("fills the clear stage with air around the shape, never past its edges", () => {
    const view = frameView(shape, desktop)!;
    const corners = [onScreen(view, desktop, { x: -300, y: -120 }), onScreen(view, desktop, { x: 500, y: 200 })];
    expect(corners[0]!.x).toBeGreaterThanOrEqual(80);
    expect(corners[1]!.x).toBeLessThanOrEqual(desktop.w - 80);
    expect(corners[0]!.y).toBeGreaterThanOrEqual(84);
    expect(corners[1]!.y).toBeLessThanOrEqual(desktop.h - 124);
    const usedWidth = (corners[1]!.x - corners[0]!.x) / (desktop.w - 160);
    const usedHeight = (corners[1]!.y - corners[0]!.y) / (desktop.h - 208);
    expect(Math.max(usedWidth, usedHeight)).toBeCloseTo(0.94, 6);
  });

  it("never zooms a small neighbourhood so close that one node fills the stage", () => {
    expect(frameView([{ x: 5, y: 5 }], desktop)!.k).toBeCloseTo(4 * 0.94, 6);
    expect(frameView([{ x: 0, y: 0 }, { x: 2, y: 1 }], desktop)!.k).toBeCloseTo(4 * 0.94, 6);
  });

  it("keeps a huge shape at a readable minimum scale", () => {
    expect(frameView([{ x: -1e6, y: 0 }, { x: 1e6, y: 1 }], desktop)!.k).toBe(0.04);
  });

  it("ignores side panels that would leave the graph no real stage", () => {
    const phone = { w: 390, h: 844 };
    expect(frameView(shape, phone, { left: 200, right: 120 })).toEqual(frameView(shape, phone));
  });

  it("frames into a measured band between header and dock while it is still a usable stage", () => {
    const phone = { w: 390, h: 844 };
    const banded = frameView(shape, phone, { left: 0, right: 0, top: 150, bottom: 220 })!;
    const middle = onScreen(banded, phone, { x: 100, y: 40 });
    expect(middle.y).toBeCloseTo((150 + (phone.h - 220)) / 2, 6);
    const cramped = { left: 0, right: 0, top: 400, bottom: 400 };
    expect(frameView(shape, phone, cramped)).toEqual(frameView(shape, phone));
  });

  it("has nothing to frame before the stage or the layout exists", () => {
    expect(frameView([], desktop)).toBeNull();
    expect(frameView(shape, { w: 0, h: 900 })).toBeNull();
  });
});

describe("bloom intro", () => {
  const points: Pt[] = [
    { x: 0, y: 0 },
    { x: 10, y: 0 },
    { x: 200, y: 0 },
    { x: 0, y: -200 },
  ];
  const { centre, reach } = bloomOrigin(points);
  const scaleAt = (end: Pt, t: number) => {
    const p = bloomPoint(end, centre, reach, t);
    return Math.hypot(p.x - centre.x, p.y - centre.y) / Math.hypot(end.x - centre.x, end.y - centre.y);
  };

  it("finds the centre of the shape and how far its rim reaches", () => {
    expect(centre).toEqual({ x: 52.5, y: -50 });
    expect(reach).toBeCloseTo(Math.hypot(52.5, 150), 9);
  });

  it("starts every node drawn in and turned slightly, then lands it exactly", () => {
    for (const end of points) {
      expect(scaleAt(end, 0)).toBeCloseTo(0.74, 9);
      const landed = bloomPoint(end, centre, reach, 1);
      expect(landed.x).toBeCloseTo(end.x, 9);
      expect(landed.y).toBeCloseTo(end.y, 9);
    }
    const start = bloomPoint(points[2]!, centre, reach, 0);
    const turned = Math.atan2(start.y - centre.y, start.x - centre.x) - Math.atan2(-centre.y, 200 - centre.x);
    expect(turned).toBeCloseTo(-0.16, 9);
  });

  it("lets the core lead while the rim waits its turn", () => {
    const core = points[1]!;
    const rim = points[3]!;
    expect(scaleAt(rim, 0.3)).toBeCloseTo(0.74, 9);
    expect(scaleAt(core, 0.3)).toBeGreaterThan(scaleAt(rim, 0.3));
    for (const t of [0.2, 0.5, 0.8]) expect(scaleAt(rim, t + 0.1)).toBeGreaterThanOrEqual(scaleAt(rim, t));
  });
});

describe("chromeClearance", () => {
  const box = (left: number, top: number, right: number, bottom: number) => ({ left, top, right, bottom });
  const hidden = box(0, 0, 0, 0);

  it("measures the stage left between header, dock and the side plates", () => {
    const clear = chromeClearance(desktop, {
      header: box(0, 0, 1440, 80),
      dock: box(0, 808, 1440, 900),
      leftPanels: [box(16, 340, 216, 560)],
      rightPanels: [box(1120, 242, 1424, 658)],
    });
    expect(clear).toEqual({ left: 216, right: 320, top: 80, bottom: 92 });
  });

  it("ignores chrome the current layout hides or has not drawn", () => {
    const clear = chromeClearance(desktop, {
      header: box(0, 0, 1440, 80),
      dock: box(0, 808, 1440, 900),
      leftPanels: [hidden],
      rightPanels: [box(1120, 450, 1424, 450), null],
    });
    expect(clear).toEqual({ left: 0, right: 0, top: 80, bottom: 92 });
  });

  it("keeps the graph below overlays that drop in under the header", () => {
    const phone = { w: 390, h: 844 };
    const clear = chromeClearance(phone, {
      header: box(0, 0, 390, 96),
      dock: box(0, 730, 390, 844),
      overlays: [box(12, 115, 378, 178), hidden],
    });
    expect(clear).toEqual({ left: 0, right: 0, top: 178, bottom: 114 });
  });
});

describe("splitDock", () => {
  const box = (left: number, top: number, right: number, bottom: number) => ({ left, top, right, bottom });
  const askBar = box(880, 840, 1424, 884);

  it("keeps only the dock's control row clear on a wide screen", () => {
    expect(splitDock([box(16, 850, 320, 884), askBar], desktop, true)).toEqual({
      dock: box(0, 826, 1440, 900),
      leftPanels: [],
      rightPanels: [],
    });
  });

  it("sets tall dock panels beside the graph on a wide screen", () => {
    const filters = box(16, 466, 320, 884);
    const answer = box(880, 600, 1424, 820);
    expect(splitDock([filters, answer, askBar], desktop, true)).toEqual({
      dock: box(0, 826, 1440, 900),
      leftPanels: [filters],
      rightPanels: [answer],
    });
  });

  it("keeps the whole dock below the graph on a narrow screen", () => {
    const phone = { w: 390, h: 844 };
    expect(splitDock([box(16, 500, 374, 560), box(16, 570, 374, 614), null], phone, false)).toEqual({
      dock: box(0, 486, 390, 844),
      leftPanels: [],
      rightPanels: [],
    });
  });

  it("has no dock to clear when nothing in it is drawn", () => {
    expect(splitDock([box(0, 0, 0, 0), null], desktop, true)).toEqual({ dock: null, leftPanels: [], rightPanels: [] });
  });
});

describe("panelsBeside", () => {
  it("sets tall dock panels beside the graph on desktop widths", () => {
    expect(panelsBeside(desktop)).toBe(true);
    expect(panelsBeside({ w: 1024, h: 1366 })).toBe(true);
  });

  it("sets them beside it on a landscape phone, where a band below would leave the graph no height", () => {
    expect(panelsBeside({ w: 844, h: 390 })).toBe(true);
    expect(panelsBeside({ w: 568, h: 320 })).toBe(true);
  });

  it("keeps them below it on portrait phones and tablets, where the graph has the width", () => {
    expect(panelsBeside({ w: 390, h: 844 })).toBe(false);
    expect(panelsBeside({ w: 900, h: 1200 })).toBe(false);
  });
});
