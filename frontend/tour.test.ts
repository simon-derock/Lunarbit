import { describe, expect, it } from "vitest";
import { DEFAULT_VIZ, VIZ_PROFILES } from "./graph";
import { nextStyle, STYLE_ROUND, styleTime, tourSteps } from "./tour";

describe("the styles' round", () => {
  it("starts on the opening style and shows only styles that exist", () => {
    expect(STYLE_ROUND[0]!.id).toBe(DEFAULT_VIZ.id);
    expect(STYLE_ROUND.filter(({ id }) => !VIZ_PROFILES.some((viz) => viz.id === id))).toEqual([]);
  });

  it("holds pink Cortex for 8 seconds, the black hole for 5, and goes round again", () => {
    expect(STYLE_ROUND).toEqual([
      { id: "cortex", ms: 8000 },
      { id: "event-horizon", ms: 5000 },
    ]);
    expect([nextStyle("cortex"), nextStyle("event-horizon")]).toEqual(["event-horizon", "cortex"]);
    expect([styleTime("cortex"), styleTime("event-horizon")]).toEqual([8000, 5000]);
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
