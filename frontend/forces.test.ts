import { describe, expect, it } from "vitest";
import { forceSettings, formForce } from "./forces";
import { VIZ_PROFILES } from "./graph";

type Body = { id: string; x: number; y: number; vx: number; vy: number; fx?: number; fy?: number };

const body = (id: string, pinned = false): Body => ({
  id,
  x: 0,
  y: 0,
  vx: 0,
  vy: 0,
  ...(pinned ? { fx: 0, fy: 0 } : {}),
});
const formed = VIZ_PROFILES.filter((viz) => viz.formStrength > 0);
const free = VIZ_PROFILES.filter((viz) => viz.formStrength === 0);

describe("forceSettings", () => {
  it("lets a formation hold the shape with soft charge, slack links and no centring", () => {
    expect(formed.length).toBeGreaterThan(0);
    for (const viz of formed) {
      expect(forceSettings(viz)).toEqual({
        charge: viz.charge * 0.06,
        linkDistance: viz.linkDistance,
        linkStrength: 0.01,
        center: 0,
        gravity: 0,
        form: viz.formStrength,
      });
    }
  });

  it("gives free layouts full charge, rigid links, centring and a faint pull to the middle", () => {
    expect(free.length).toBeGreaterThan(0);
    for (const viz of free) {
      expect(forceSettings(viz)).toEqual({
        charge: viz.charge,
        linkDistance: viz.linkDistance,
        linkStrength: 1,
        center: 1,
        gravity: 0.035,
        form: 0,
      });
    }
  });
});

describe("formForce", () => {
  it("springs each free node toward its place however far the simulation has cooled", () => {
    const force = formForce(new Map([["a", { x: 10, y: -20 }]]), 0.5);
    const a = body("a");
    force.initialize?.([a]);
    force(1);
    expect([a.vx, a.vy]).toEqual([5, -10]);
    force(0.001);
    expect([a.vx, a.vy]).toEqual([10, -20]);
  });

  it("leaves pinned nodes and nodes without a place in the formation alone", () => {
    const force = formForce(new Map([["held", { x: 10, y: 10 }]]), 0.5);
    const held = body("held", true);
    const stray = body("stray");
    force.initialize?.([held, stray]);
    force(1);
    expect([held.vx, held.vy, stray.vx, stray.vy]).toEqual([0, 0, 0, 0]);
  });

  it("does nothing for free layouts", () => {
    const force = formForce(new Map([["a", { x: 10, y: 10 }]]), 0);
    const a = body("a");
    force.initialize?.([a]);
    force(1);
    expect([a.vx, a.vy]).toEqual([0, 0]);
  });
});
