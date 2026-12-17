import type { PublicInsightsPayload } from "./api";

type Bill = NonNullable<PublicInsightsPayload["bill"]>;
export type InsightFocus = "ranking" | "bill";

const COUNT = new Intl.NumberFormat("en-IN");

export function formatCount(value: number): string {
  return COUNT.format(value);
}

/**
 * An amount from the graph as rupees, without its sign: the amounts arrive as exact decimal
 * strings and are only regrouped here, never added up in the browser.
 */
export function formatRupees(amount: string): string {
  const [whole = "0", paise = "00"] = amount.replace(/^-/, "").split(".");
  const rupees = COUNT.format(BigInt(whole));
  return paise === "00" ? `₹${rupees}` : `₹${rupees}.${paise.padEnd(2, "0").slice(0, 2)}`;
}

export function platformSplit(insights: PublicInsightsPayload): string {
  return insights.orders
    .map((row) => {
      const name = row.order_type === "food" ? row.platform : row.order_type;
      return `${name.charAt(0).toUpperCase()}${name.slice(1)} ${formatCount(row.orders)}`;
    })
    .join(" · ");
}

export function rankingBars(insights: PublicInsightsPayload) {
  const leader = Math.max(1, ...insights.ranking.map((row) => row.orders));
  return insights.ranking.map((row) => ({
    id: row.public_id,
    name: row.name,
    orders: row.orders,
    share: Math.round((row.orders / leader) * 100),
  }));
}

export function billLines(bill: Bill) {
  return bill.checks.map((check) => {
    const exact = check.status === "exact";
    return {
      formula: check.formula,
      sum: `${formatRupees(check.calculated)} ${exact ? "=" : "≠"} ${formatRupees(check.stated)}`,
      exact,
      note: exact ? "exact" : `${formatRupees(check.gap)} gap kept, not hidden`,
    };
  });
}

/** The graph nodes an insight is about, to light while it is open. */
export function litNodeIds(insights: PublicInsightsPayload, focus: InsightFocus | null): string[] {
  if (focus === "ranking") return insights.ranking.map((row) => row.public_id);
  if (focus === "bill" && insights.bill) return [insights.bill.public_id];
  return [];
}
