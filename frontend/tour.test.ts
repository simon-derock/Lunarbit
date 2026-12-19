import { describe, expect, it } from "vitest";
import { tourSteps } from "./tour";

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
