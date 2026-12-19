import { describe, expect, it } from "vitest";
import { DEFAULT_VIZ, VIZ_PROFILES } from "./graph";
import { nextStyle, STYLE_ROUND, STYLE_TURN_MS, tourSteps } from "./tour";

describe("the styles' round", () => {
  it("starts on the opening style and shows only styles that exist", () => {
    expect(STYLE_ROUND[0]).toBe(DEFAULT_VIZ.id);
    expect(STYLE_ROUND.filter((id) => !VIZ_PROFILES.some((viz) => viz.id === id))).toEqual([]);
  });

  it("moves on every seven seconds, through pink Cortex and the other scenes, and comes round again", () => {
    expect(STYLE_TURN_MS).toBe(7000);
    const seen = [DEFAULT_VIZ.id];
    for (let turn = 0; turn < 4; turn += 1) seen.push(nextStyle(seen.at(-1)!));
    expect(seen).toEqual(["event-horizon", "cortex", "dyson-sphere", "collider", "event-horizon"]);
  });
});

describe("tourSteps", () => {
  it("turns two cards one at a time and ends where it began", () => {
    expect(tourSteps([["receipts", "figures"], ["ranking", "bill"]])).toEqual([
      ["receipts", "ranking"],
      ["figures", "ranking"],
      ["figures", "bill"],
      ["receipts", "bill"],
      ["receipts", "ranking"],
    ]);
  });

  it("walks a single card through every page and back", () => {
    expect(tourSteps([["ledger", "ranking", "bill"]])).toEqual([["ledger"], ["ranking"], ["bill"], ["ledger"]]);
  });

  it("leaves a card with one page alone", () => {
    expect(tourSteps([["receipts", "figures"], ["ranking"]])).toEqual([
      ["receipts", "ranking"],
      ["figures", "ranking"],
      ["receipts", "ranking"],
    ]);
  });

  it("has nothing to play without a second page", () => {
    expect(tourSteps([["ledger"]])).toEqual([["ledger"]]);
  });
});
