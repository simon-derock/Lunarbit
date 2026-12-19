import { useLayoutEffect, useRef, type ReactNode } from "react";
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

function Receipts({ insights }: { insights: Insights }) {
  return (
    <div className="insight-row">
      <div className="tag">from receipts to a ledger</div>
      <Pipeline insights={insights} />
    </div>
  );
}

function Figures({ insights }: { insights: Insights }) {
  const leader = insights.ranking[0];
  return (
    <section className="insight-grid" aria-label="Figures from the graph">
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
    </section>
  );
}

/** The metrics sheet on compact screens, and the deck's first page: the whole ledger at once. */
export function LedgerPanel({ insights }: { insights: Insights }) {
  return (
    <div className="insight-ledger">
      <Receipts insights={insights} />
      <Figures insights={insights} />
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

/** The findings sheet on compact screens: the answer, then the bill. */
export function AnswerPanel({ insights, focus }: { insights: Insights; focus: InsightFocus | null }) {
  return (
    <div className="insight-answer">
      {insights.ranking.length > 0 && <Ranking insights={insights} lit={focus === "ranking"} />}
      {insights.bill && <Bill bill={insights.bill} version={insights.algorithm_version} lit={focus === "bill"} />}
    </div>
  );
}

export type LedgerPage = "receipts" | "figures";
export type DeckTab = "ledger" | InsightFocus;

interface Page<Id extends string> {
  id: Id;
  name: string;
  body: ReactNode;
}

/** The pages each card can open; a page the graph has nothing for is left out. */
export function answerPages(insights: Insights): Page<InsightFocus>[] {
  const pages: Page<InsightFocus>[] = [];
  if (insights.ranking.length) pages.push({ id: "ranking", name: "most ordered", body: <Ranking insights={insights} lit /> });
  if (insights.bill) pages.push({ id: "bill", name: "one bill", body: <Bill bill={insights.bill} version={insights.algorithm_version} lit /> });
  return pages;
}

export function ledgerPages(insights: Insights): Page<LedgerPage>[] {
  return [
    { id: "receipts", name: "receipts", body: <Receipts insights={insights} /> },
    { id: "figures", name: "figures", body: <Figures insights={insights} /> },
  ];
}

export function deckPages(insights: Insights): Page<DeckTab>[] {
  return [{ id: "ledger", name: "ledger", body: <LedgerPanel insights={insights} /> }, ...answerPages(insights)];
}

/**
 * A card with a menu of pages. Every page keeps its place in one shared cell, so the card holds
 * its size while pages change and the graph beside it never has to reframe. While `playing`, the
 * open tab's underline fills until the intro turns the page.
 */
export function InsightMenu<Id extends string>({
  className,
  label,
  pages,
  page,
  playing,
  onPage,
  onHide,
  footer,
}: {
  className: string;
  label: string;
  pages: Page<Id>[];
  page: Id;
  playing: boolean;
  onPage: (page: Id) => void;
  onHide?: () => void;
  footer?: ReactNode;
}) {
  const open = pages.some((item) => item.id === page) ? page : pages[0]?.id;
  // the pages share one scroll area, and each opens at its top
  const scroller = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    if (scroller.current) scroller.current.scrollTop = 0;
  }, [open]);
  return (
    <section className={`insight-menu pointer-events-auto ${className}`} aria-label={label}>
      <div className="insight-menu-head">
        <div className="insight-tabs" role="tablist" aria-label={label}>
          {pages.map((item) => (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={item.id === open}
              data-playing={(playing && item.id === open) || undefined}
              className="insight-tab tag"
              onClick={() => onPage(item.id)}
            >
              {item.name}
            </button>
          ))}
        </div>
        {onHide && (
          <button type="button" className="insight-hide tag" onClick={onHide}>
            hide
          </button>
        )}
      </div>
      <div ref={scroller} className="insight-pages sheet-body no-scrollbar">
        {pages.map((item) => (
          <div key={item.id} role="tabpanel" aria-label={item.name} className="insight-page" data-open={item.id === open || undefined} inert={item.id !== open}>
            {item.body}
          </div>
        ))}
      </div>
      {footer}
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
