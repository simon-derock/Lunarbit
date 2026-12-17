import type { ReactNode } from "react";
import type { PublicInsightsPayload } from "./api";
import { billLines, formatCount, platformSplit, rankingBars, type InsightFocus } from "./insights";

type Insights = PublicInsightsPayload;

function stage(insights: Insights, label: string): number | null {
  return insights.pipeline.find((row) => row.label === label)?.count ?? null;
}

/** How the receipts became a ledger: each step's count, as the graph holds it. */
function Pipeline({ insights }: { insights: Insights }) {
  const count = (label: string) => {
    const value = stage(insights, label);
    return value === null ? null : formatCount(value);
  };
  const rows = [
    { name: "emails · PDFs", value: [count("emails"), count("PDF documents")].filter(Boolean).join(" · ") },
    { name: "pages read", value: count("pages") },
    { name: "evidence chunks", value: count("evidence chunks") },
    { name: "money components", value: count("money components") },
    { name: "graph nodes · links", value: [count("graph nodes"), count("graph relationships")].filter(Boolean).join(" · ") },
  ].filter((row) => row.value);
  return (
    <ol className="insight-flow" aria-label="From receipts to a ledger">
      {rows.map((row) => (
        <li key={row.name}>
          <span>{row.name}</span>
          <span className="insight-num">{row.value}</span>
        </li>
      ))}
    </ol>
  );
}

function Figure({ label, value, detail }: { label: string; value: string; detail: ReactNode }) {
  return (
    <div className="insight-cell">
      <div className="tag">{label}</div>
      <div className="serif insight-value">{value}</div>
      <div className="insight-detail">{detail}</div>
    </div>
  );
}

/** The left plate on desktop, the metrics sheet on compact screens. */
export function LedgerPanel({ insights }: { insights: Insights }) {
  const leader = insights.ranking[0];
  return (
    <div className="insight-ledger">
      <div className="insight-row">
        <div className="tag">from receipts to a ledger</div>
        <Pipeline insights={insights} />
      </div>
      <div className="insight-grid">
        <Figure label="orders rebuilt" value={formatCount(insights.total_orders)} detail={platformSplit(insights)} />
        <Figure label="restaurants" value={formatCount(insights.restaurants)} detail={`resolved from ${formatCount(insights.outlets)} platform outlets`} />
        <Figure
          label="bill checks"
          value={formatCount(insights.checks)}
          detail={
            <>
              {formatCount(insights.exact_checks)} exact · <span className="insight-conflict">{formatCount(insights.conflicting_checks)} conflicts kept</span>
            </>
          }
        />
        {leader && <Figure label="most ordered" value={leader.name} detail={`${formatCount(leader.orders)} orders`} />}
      </div>
      <p className="insight-note">{insights.disclosure}</p>
    </div>
  );
}

function Ranking({ insights, lit }: { insights: Insights; lit: boolean }) {
  const leader = insights.ranking[0];
  return (
    <section className="insight-row" data-lit={lit || undefined} aria-label="Most ordered restaurants">
      <div className="tag">most ordered</div>
      <p className="serif insight-question">Which restaurants have the most orders?</p>
      <ol className="insight-bars">
        {rankingBars(insights).map((bar) => (
          <li key={bar.id}>
            <span className="insight-bar-name">{bar.name}</span>
            <span className="insight-bar" aria-hidden="true">
              <i style={{ width: `${bar.share}%` }} />
            </span>
            <span className="insight-num">{bar.orders}</span>
          </li>
        ))}
      </ol>
      <div className="insight-path" aria-label="Graph path">
        <b>Order</b>ordered_from<b>Restaurant</b>documented_by<b>Receipt</b>
      </div>
      <p className="insight-detail">
        Counted by code over the {formatCount(insights.ranked_orders)} orders tied to a restaurant
        {leader && leader.sources > 0 && ` · ${leader.name}'s ${formatCount(leader.orders)} trace to ${formatCount(leader.sources)} emails and PDFs`}
      </p>
    </section>
  );
}

function Bill({ bill, version, lit }: { bill: NonNullable<Insights["bill"]>; version: string; lit: boolean }) {
  const platform = `${bill.platform.charAt(0).toUpperCase()}${bill.platform.slice(1)}`;
  return (
    <section className="insight-row" data-lit={lit || undefined} aria-label="One bill, reconciled">
      <div className="flex items-baseline justify-between gap-2">
        <span className="tag">one bill, reconciled</span>
        <span className="tag">{version.replace(/^financial-truth-/, "")}</span>
      </div>
      <p className="serif insight-question">{bill.merchant} · {platform} order</p>
      <ul className="insight-checks">
        {billLines(bill).map((line) => (
          <li key={line.formula}>
            <span className="insight-check-sum">
              {line.sum} <span className={line.exact ? "insight-exact" : "insight-conflict"}>{line.exact ? "✓" : "✕"}</span>
            </span>
            <span className="insight-detail">
              {line.formula} · <span className={line.exact ? undefined : "insight-conflict"}>{line.note}</span>
            </span>
          </li>
        ))}
      </ul>
      <div className="insight-path" aria-label="Graph path">
        <b>Order</b>has_component<b>Money</b>reconciled_by<b>Check</b>
      </div>
    </section>
  );
}

/** The right plate on desktop, the findings sheet on compact screens: an answer and a bill. */
export function AnswerPanel({
  insights,
  focus,
  onFocus,
  leadWithFocus = false,
}: {
  insights: Insights;
  focus: InsightFocus | null;
  // desktop: pointing at a part lights its nodes
  onFocus?: (focus: InsightFocus) => void;
  // compact: the part a chip asked for comes first
  leadWithFocus?: boolean;
}) {
  const parts = [
    insights.ranking.length > 0 && (
      <div key="ranking" onPointerEnter={() => onFocus?.("ranking")} onFocus={() => onFocus?.("ranking")}>
        <Ranking insights={insights} lit={focus === "ranking"} />
      </div>
    ),
    insights.bill && (
      <div key="bill" onPointerEnter={() => onFocus?.("bill")} onFocus={() => onFocus?.("bill")}>
        <Bill bill={insights.bill} version={insights.algorithm_version} lit={focus === "bill"} />
      </div>
    ),
  ].filter(Boolean);
  return <div className="insight-answer">{leadWithFocus && focus === "bill" ? parts.reverse() : parts}</div>;
}

export type DeckTab = "ledger" | InsightFocus;

const DECK_TABS: { id: DeckTab; name: string }[] = [
  { id: "ledger", name: "ledger" },
  { id: "ranking", name: "most ordered" },
  { id: "bill", name: "one bill" },
];

/**
 * Compact screens: the figures open beside the graph from the start, one tab at a time, above
 * the toolbar. Hiding the deck hands the screen back to the graph.
 */
export function InsightDeck({
  insights,
  tab,
  onTab,
  onHide,
}: {
  insights: Insights;
  tab: DeckTab;
  onTab: (tab: DeckTab) => void;
  onHide: () => void;
}) {
  const tabs = DECK_TABS.filter((item) => (item.id === "ranking" ? insights.ranking.length > 0 : item.id === "bill" ? Boolean(insights.bill) : true));
  return (
    <section className="sheet insight-deck pointer-events-auto" aria-label="Money insights">
      <div className="insight-deck-head" role="tablist" aria-label="Money insights">
        {tabs.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={tab === item.id}
            className="insight-deck-tab tag"
            onClick={() => onTab(item.id)}
          >
            {item.name}
          </button>
        ))}
        <button type="button" className="insight-deck-hide tag" onClick={onHide}>
          hide
        </button>
      </div>
      <div className="sheet-body no-scrollbar" role="tabpanel">
        {tab === "ledger" ? (
          <LedgerPanel insights={insights} />
        ) : tab === "ranking" ? (
          <Ranking insights={insights} lit />
        ) : insights.bill ? (
          <Bill bill={insights.bill} version={insights.algorithm_version} lit />
        ) : null}
      </div>
    </section>
  );
}

/** A hidden deck leaves one line under the wordmark; a tap opens the deck again. */
export function InsightStrip({ insights, onOpen }: { insights: Insights; onOpen: () => void }) {
  const detail = `${formatCount(insights.exact_checks)} exact · ${formatCount(insights.conflicting_checks)} conflicts kept`;
  return (
    <button type="button" className="insight-strip pointer-events-auto" onClick={onOpen} aria-label={`Bill checks: ${formatCount(insights.checks)}, ${detail}. Show the money insights`}>
      <span className="insight-strip-text">
        <span className="tag">bill checks</span>
        <span className="insight-strip-line">
          <span className="serif insight-strip-value">{formatCount(insights.checks)}</span>
          <span className="insight-detail">{detail}</span>
        </span>
      </span>
      <span className="tag">show</span>
    </button>
  );
}
