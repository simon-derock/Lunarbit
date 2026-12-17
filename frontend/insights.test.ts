import { describe, expect, it } from "vitest";
import type { PublicInsightsPayload } from "./api";
import { billLines, formatCount, formatRupees, litNodeIds, platformSplit, rankingBars } from "./insights";

const insights: PublicInsightsPayload = {
  disclosure: "Computed by code from the graph.",
  pipeline: [
    { label: "emails", count: 456 },
    { label: "graph nodes", count: 54094 },
  ],
  orders: [
    { platform: "zomato", order_type: "food", orders: 207 },
    { platform: "swiggy", order_type: "food", orders: 215 },
    { platform: "swiggy", order_type: "instamart", orders: 32 },
  ],
  total_orders: 454,
  restaurants: 108,
  outlets: 423,
  ranked_orders: 421,
  checks: 256,
  exact_checks: 57,
  conflicting_checks: 199,
  algorithm_version: "financial-truth-v1.0.0",
  ranking: [
    { public_id: "pub:node:aaaaaaaaaaaa", name: "C3 Cafe", orders: 33, sources: 124 },
    { public_id: "pub:node:bbbbbbbbbbbb", name: "Mohal Biriyani", orders: 27, sources: 75 },
  ],
  bill: {
    public_id: "pub:node:cccccccccccc",
    merchant: "Velan's Kitchen",
    platform: "zomato",
    currency: "INR",
    checks: [
      { formula: "platform fee = invoice total", calculated: "5.00", stated: "5.00", gap: "0.00", status: "exact" },
      { formula: "item line ×3 = invoice total", calculated: "500.00", stated: "245.00", gap: "-255.00", status: "conflicting" },
    ],
  },
};

describe("money insights", () => {
  it("formats counts and rupees the Indian way, dropping empty paise", () => {
    expect(formatCount(54094)).toBe("54,094");
    expect(formatCount(123456)).toBe("1,23,456");
    expect(formatRupees("5.00")).toBe("₹5");
    expect(formatRupees("12.49")).toBe("₹12.49");
    expect(formatRupees("-255.00")).toBe("₹255");
    expect(formatRupees("123456.50")).toBe("₹1,23,456.50");
  });

  it("splits orders by platform, naming Instamart on its own", () => {
    expect(platformSplit(insights)).toBe("Zomato 207 · Swiggy 215 · Instamart 32");
  });

  it("draws the ranking against its leader", () => {
    expect(rankingBars(insights)).toEqual([
      { id: "pub:node:aaaaaaaaaaaa", name: "C3 Cafe", orders: 33, share: 100 },
      { id: "pub:node:bbbbbbbbbbbb", name: "Mohal Biriyani", orders: 27, share: 82 },
    ]);
  });

  it("states each bill check, keeping the conflict and its gap", () => {
    expect(billLines(insights.bill!)).toEqual([
      { formula: "platform fee = invoice total", sum: "₹5 = ₹5", exact: true, note: "exact" },
      { formula: "item line ×3 = invoice total", sum: "₹500 ≠ ₹245", exact: false, note: "₹255 gap kept, not hidden" },
    ]);
  });

  it("lights the nodes an insight talks about", () => {
    expect(litNodeIds(insights, "ranking")).toEqual(["pub:node:aaaaaaaaaaaa", "pub:node:bbbbbbbbbbbb"]);
    expect(litNodeIds(insights, "bill")).toEqual(["pub:node:cccccccccccc"]);
    expect(litNodeIds(insights, null)).toEqual([]);
    expect(litNodeIds({ ...insights, bill: null }, "bill")).toEqual([]);
  });
});
