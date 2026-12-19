import { useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from "react";
import { GraphSurface } from "./GraphSurface";
import { INTRO_MS, chromeClearance, panelsBeside, splitDock, type Box, type Clearance } from "./camera";
import { fetchPublicInsights, fetchPublicMerchantNeighborhood, fetchPublicSnapshot, fetchSessionHistory, fetchShowcaseAnswer, mapPublicSnapshot, resumeReviewedChat, streamPrivateChat, type ChatStreamResult, type PublicInsightsPayload, type PublicShowcaseAnswerPayload, type SessionHistory } from "./api";
import {
  DEFAULT_VIZ,
  GRAPH_PROFILES,
  SORTS,
  THEMES,
  VIZ_PROFILES,
  type GraphNode,
  type LayerId,
  type SortId,
  type Snapshot,
} from "./graph";
import { Icon } from "./icons";
import { AnswerPanel, answerPages, deckPages, InsightMenu, InsightStrip, LedgerPanel, ledgerPages, type DeckTab, type LedgerPage } from "./Insights";
import { litNodeIds, type InsightFocus } from "./insights";
import { sceneReady } from "./scene";
import { nextStyle, STYLE_TURN_MS, tourSteps, TOUR_STEP_MS } from "./tour";
import { Wordmark } from "./Wordmark";
import { useMediaQuery, useViewportState } from "./viewport";

const EMPTY_SNAPSHOT: Snapshot = {
  metrics: [],
  graph_nodes: [],
  graph_edges: [],
  findings: [],
  disclosure: "Waiting for the verified public Neo4j projection.",
};

const SNAPSHOT_CACHE_KEY = "lunarbit.public.snapshot.v1";
const DECK_HIDDEN_KEY = "lunarbit.insights.hidden";
// what a reader does that ends the cards' intro
const ENDS_TOUR = ["pointerdown", "keydown", "wheel"] as const;
// what a reader does that gives the style on screen its full time again
const HOLDS_STYLE = ["pointerdown", "pointermove", "keydown", "wheel"] as const;
const LUNARBIT_PRODUCT_URL = "https://github.com/simon-derock/Lunarbit";
// Private chat answers from personal records; only a private, access-controlled build turns it on.
// Everywhere else Ask goes to the reviewed public showcase.
const PRIVATE_CHAT = import.meta.env.VITE_LUNARBIT_PRIVATE_CHAT === "enabled";
// Tailwind's lg: the desktop console with its side plates. Below it the compact console takes over.
const DESKTOP_QUERY = "(min-width: 1024px)";

// The floating toolbar: how the graph looks, then what to read about it.
type LookTool = "view" | "style" | "theme";
type ToolId = LookTool | "filters" | "findings" | "metrics";
type SheetId = ToolId | "node" | "edge";
const LOOK_TOOLS: LookTool[] = ["view", "style", "theme"];
const READ_TOOLS: ToolId[] = ["filters", "findings", "metrics"];
const isLook = (id: ToolId): id is LookTool => (LOOK_TOOLS as ToolId[]).includes(id);

// the opening style's picture loads beside the graph data instead of after it
void sceneReady(DEFAULT_VIZ.formation);

type Option = { id: string; name: string; hint?: string; swatches?: string[] };

/* ---------------------------------------------------------------- *
 * One pick from a list — a rule-bordered plate, no glass, no radius
 * ---------------------------------------------------------------- */
function OptionList({
  label,
  value,
  options,
  onPick,
}: {
  label: string;
  value: string;
  options: Option[];
  onPick: (id: string) => void;
}) {
  const list = useRef<HTMLDivElement>(null);
  // Open with the current choice in view. Only the list's own plate scrolls, never the page.
  useLayoutEffect(() => {
    const plate = list.current?.parentElement;
    const current = list.current?.querySelector<HTMLElement>('[aria-checked="true"]');
    if (!plate || !current) return;
    const box = plate.getBoundingClientRect();
    const row = current.getBoundingClientRect();
    plate.scrollTop += row.top - box.top - (box.height - row.height) / 2;
  }, []);

  return (
    <div ref={list} data-menu role="menu" aria-label={label} className="option-list">
      {options.map((o) => (
        <button
          key={o.id}
          type="button"
          role="menuitemradio"
          aria-checked={o.id === value}
          onClick={() => onPick(o.id)}
          className={`flex w-full items-start gap-2 border-b border-border px-3 py-2.5 text-left transition-colors last:border-b-0 hover:bg-foreground/5 ${
            o.id === value ? "bg-foreground/[0.07]" : ""
          }`}
        >
          <span className="tag w-3 pt-[2px]">{o.id === value ? "▪" : ""}</span>
          <span className="flex-1">
            <span className="menu-option-name block text-[11px] text-foreground">{o.name}</span>
            {o.hint && <span className="menu-option-hint mt-[3px] block text-[10px] text-muted-foreground">{o.hint}</span>}
          </span>
          {o.swatches && (
            <span className="flex gap-[2px] pt-[3px]">
              {o.swatches.slice(0, 6).map((c, i) => (
                <span key={i} className="h-3 w-[3px]" style={{ background: c }} />
              ))}
            </span>
          )}
        </button>
      ))}
    </div>
  );
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="border-b border-border px-3 py-2.5 last:border-b-0">
      <div className="tag">{label}</div>
      <div className="mt-1.5">{children}</div>
    </div>
  );
}

function Chip({
  on,
  onClick,
  children,
  color,
}: {
  on: boolean;
  onClick: () => void;
  children: ReactNode;
  color?: string;
}) {
  return (
    <button
      onClick={onClick}
      className={`chip flex items-center gap-1.5 border px-1.5 py-[3px] text-[9.5px] uppercase tracking-[0.12em] transition-colors ${
        on ? "border-foreground/45 text-foreground" : "border-border text-muted-foreground"
      }`}
    >
      {color && <span className="h-2 w-[3px]" style={{ background: on ? color : "currentColor" }} />}
      {children}
    </button>
  );
}

const STATUS: Record<string, string> = {
  verified: "text-foreground",
  residual: "text-muted-foreground",
  conflict: "text-[color:var(--destructive)]",
  abstained: "text-muted-foreground",
};

export function Console() {
  const viewport = useViewportState();
  const wide = useMediaQuery(DESKTOP_QUERY);
  const compact = !wide;
  const [profileId, setProfileId] = useState(GRAPH_PROFILES[0]!.id);
  const [vizId, setVizId] = useState(DEFAULT_VIZ.id);
  const [themeId, setThemeId] = useState(DEFAULT_VIZ.preferredTheme);
  // A style brings its theme, but only once the graph is drawn in it, so both change in one frame.
  const [drawnId, setDrawnId] = useState(DEFAULT_VIZ.id);
  const styleTheme = useRef<{ style: string; theme: string } | null>(null);
  const handleStyleDrawn = (style: string) => {
    setDrawnId(style);
    if (styleTheme.current?.style !== style) return;
    setThemeId(styleTheme.current.theme);
    styleTheme.current = null;
  };
  const showStyle = (style: string) => {
    setVizId(style);
    styleTheme.current = { style, theme: VIZ_PROFILES.find((v) => v.id === style)!.preferredTheme };
    if (drawnId === style) handleStyleDrawn(style);
  };
  // Styles follow one another until the reader uses the toolbar.
  const [rotating, setRotating] = useState(true);
  const stopRotating = () => {
    if (!rotating) return;
    setRotating(false);
    // a style still on its way stays away
    if (drawnId !== vizId) showStyle(drawnId);
  };
  const [sort, setSort] = useState<SortId>("weight");
  const [minConfidence, setMinConfidence] = useState(0.6);
  const [mutedLayers, setMutedLayers] = useState<LayerId[]>([]);
  const [mutedRels, setMutedRels] = useState<string[]>([]);
  const [selected, setSelected] = useState<GraphNode | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<Snapshot["graph_edges"][number] | null>(null);
  // What the floating toolbar has open: a menu or the filters on desktop, any sheet on compact screens.
  const [tool, setTool] = useState<ToolId | null>(null);
  // The desktop keeps findings and metrics on plates beside the graph; the toolbar shows or hides them.
  const [plates, setPlates] = useState({ findings: true, metrics: true });
  const [ask, setAsk] = useState("");
  const [liveSnapshot, setLiveSnapshot] = useState<Snapshot | null>(null);
  const [merchantSnapshot, setMerchantSnapshot] = useState<Snapshot | null>(null);
  const [merchantLoading, setMerchantLoading] = useState(false);
  const [merchantError, setMerchantError] = useState<string | null>(null);
  const [apiState, setApiState] = useState<"loading" | "cached" | "live" | "error">("loading");
  // each press of "try again" asks for the projection once more
  const [attempt, setAttempt] = useState(0);
  const [queryState, setQueryState] = useState<string | null>(null);
  const [chatResult, setChatResult] = useState<ChatStreamResult | null>(null);
  const [showcase, setShowcase] = useState<PublicShowcaseAnswerPayload | null>(null);
  const [chatBusy, setChatBusy] = useState(false);
  const [reviewBusy, setReviewBusy] = useState(false);
  const [streamCitations, setStreamCitations] = useState<ChatStreamResult["answer"]["citations"]>([]);
  const [sessionHistory, setSessionHistory] = useState<SessionHistory | null>(null);
  const [graphFocusIds, setGraphFocusIds] = useState<string[]>([]);
  // money insights computed from the graph; without them the console keeps its plain plates
  const [insights, setInsights] = useState<PublicInsightsPayload | null>(null);
  const [insightFocus, setInsightFocus] = useState<InsightFocus>("ranking");
  const [ledgerPage, setLedgerPage] = useState<LedgerPage>("receipts");
  // the card the intro turns next, while it plays
  const [turning, setTurning] = useState<number | null>(null);
  const toured = useRef(false);
  // compact screens open with the insight deck; hiding it is remembered for the visit
  const [deckTab, setDeckTab] = useState<DeckTab>("ledger");
  const [deckHidden, setDeckHidden] = useState(() => {
    try { return window.sessionStorage.getItem(DECK_HIDDEN_KEY) === "1"; } catch { return false; }
  });
  const hideDeck = (hidden: boolean) => {
    setDeckHidden(hidden);
    try { window.sessionStorage.setItem(DECK_HIDDEN_KEY, hidden ? "1" : "0"); } catch { /* optional */ }
  };
  const chatAbort = useRef<AbortController | null>(null);
  const merchantAbort = useRef<AbortController | null>(null);
  // Chrome over the canvas: the graph frames itself in the stage these leave free.
  const stageRef = useRef<HTMLElement>(null);
  const headerRef = useRef<HTMLElement>(null);
  const dockRef = useRef<HTMLElement>(null);
  const ledgerRef = useRef<HTMLDivElement>(null);
  const inspectorRef = useRef<HTMLDivElement>(null);
  const merchantStatusRef = useRef<HTMLDivElement>(null);
  const [chrome, setChrome] = useState<Clearance>({ left: 0, right: 0 });
  const [chatSessionId, setChatSessionId] = useState<string | undefined>(() => {
    try { return window.sessionStorage.getItem("lunarbit.session") ?? undefined; } catch { return undefined; }
  });

  const submitAsk = () => {
    const question = ask.trim();
    if (!question) return;
    setChatBusy(true);
    chatAbort.current?.abort();
    const controller = new AbortController();
    chatAbort.current = controller;
    if (!PRIVATE_CHAT) {
      setShowcase(null);
      setQueryState("thinking");
      fetchShowcaseAnswer(question, controller.signal)
        .then((result) => {
          setShowcase(result);
          setQueryState(result.status);
        })
        .catch((error) => {
          if (error instanceof DOMException && error.name === "AbortError") return;
          setQueryState("answer unavailable");
        })
        .finally(() => {
          if (chatAbort.current === controller) chatAbort.current = null;
          setChatBusy(false);
        });
      return;
    }
    setChatResult(null);
    setStreamCitations([]);
    setGraphFocusIds([]);
    setQueryState("thinking");
    streamPrivateChat(question, (stage) => setQueryState(stage), (citation) => setStreamCitations((current) => [...current, citation]), (nodeIds) => setGraphFocusIds(nodeIds), chatSessionId, controller.signal)
      .then((result) => {
        setChatResult(result);
        setChatSessionId(result.session_id);
        try { window.sessionStorage.setItem("lunarbit.session", result.session_id); } catch { /* storage is optional */ }
        setQueryState(result.answer.status);
      })
      .catch((error) => setQueryState(error instanceof Error ? error.message : "chat unavailable"))
      .finally(() => {
        if (chatAbort.current === controller) chatAbort.current = null;
        setChatBusy(false);
      });
  };

  const resumeReview = () => {
    if (!chatResult?.answer.review_required || reviewBusy) return;
    setReviewBusy(true);
    resumeReviewedChat(chatResult.session_id, chatResult.turn_index)
      .then((result) => {
        setChatResult(result);
        setQueryState(result.answer.status);
        return fetchSessionHistory(result.session_id).then(setSessionHistory);
      })
      .catch((error) => setQueryState(error instanceof Error ? error.message : "review unavailable"))
      .finally(() => setReviewBusy(false));
  };

  useEffect(() => () => chatAbort.current?.abort(), []);

  useEffect(() => () => merchantAbort.current?.abort(), []);

  const handleNodeSelect = (node: GraphNode | null) => {
    setSelected(node);
    setSelectedEdge(null);
    // compact screens show one sheet at a time, and the reader's pick replaces the open one
    if (node && compact) setTool(null);
    if (!node || node.type !== "Merchant") return;
    if (merchantSnapshot && node.id === merchantSnapshot.graph_nodes.find((candidate) => candidate.type === "Merchant")?.id) return;
    merchantAbort.current?.abort();
    const controller = new AbortController();
    merchantAbort.current = controller;
    setMerchantLoading(true);
    setMerchantError(null);
    fetchPublicMerchantNeighborhood(node.id, controller.signal)
      .then((payload) => setMerchantSnapshot(mapPublicSnapshot(payload)))
      .catch((error) => {
        if (error instanceof DOMException && error.name === "AbortError") return;
        setMerchantError(error instanceof Error ? error.message : "merchant neighborhood unavailable");
      })
      .finally(() => {
        if (merchantAbort.current === controller) merchantAbort.current = null;
        setMerchantLoading(false);
      });
  };

  const handleEdgeSelect = (edge: Snapshot["graph_edges"][number] | null) => {
    setSelectedEdge(edge);
    if (edge && compact) setTool(null);
  };

  const clearMerchantNeighborhood = () => {
    merchantAbort.current?.abort();
    merchantAbort.current = null;
    setMerchantSnapshot(null);
    setMerchantError(null);
    setMerchantLoading(false);
    setSelected(null);
    setSelectedEdge(null);
  };

  useLayoutEffect(() => {
    const stage = stageRef.current;
    if (!stage) return;
    const measure = () => {
      const frame = stage.getBoundingClientRect();
      const box = (element: Element | null): Box | null => {
        if (!element) return null;
        const rect = element.getBoundingClientRect();
        return { left: rect.left - frame.left, top: rect.top - frame.top, right: rect.right - frame.left, bottom: rect.bottom - frame.top };
      };
      const size = { w: frame.width, h: frame.height };
      // tall dock panels sit beside the graph on wide and landscape screens, below it otherwise
      const dock = splitDock(Array.from(dockRef.current?.children ?? [], box), size, panelsBeside(size));
      const next = chromeClearance(size, {
        header: box(headerRef.current),
        dock: dock.dock,
        overlays: [box(merchantStatusRef.current)],
        leftPanels: [box(ledgerRef.current), ...dock.leftPanels],
        rightPanels: [box(inspectorRef.current), ...dock.rightPanels],
      });
      // ignore sub-pixel and font-settling jitter so the camera never twitches
      setChrome((prev) =>
        (["left", "right", "top", "bottom"] as const).every((side) => Math.abs((prev[side] ?? 0) - (next[side] ?? 0)) < 4) ? prev : next,
      );
    };
    measure();
    const watch = new ResizeObserver(measure);
    const dockItems = Array.from(dockRef.current?.children ?? []);
    for (const element of [stage, headerRef.current, dockRef.current, ...dockItems, ledgerRef.current, inspectorRef.current, merchantStatusRef.current]) {
      if (element) watch.observe(element);
    }
    return () => watch.disconnect();
    // conditional overlays mount with these; the observer follows size changes in between
  }, [compact, selected, selectedEdge, tool, plates, merchantSnapshot, merchantLoading, merchantError, apiState, chatResult, showcase, insights, deckHidden, deckTab]);

  const theme = THEMES.find((t) => t.id === themeId)!;
  const profile = GRAPH_PROFILES.find((p) => p.id === profileId)!;
  const viz = VIZ_PROFILES.find((v) => v.id === vizId)!;
  useEffect(() => {
    if (!PRIVATE_CHAT || !chatSessionId) return;
    fetchSessionHistory(chatSessionId).then(setSessionHistory).catch(() => setSessionHistory(null));
  }, [chatSessionId]);
  useEffect(() => {
    if (!graphFocusIds.length || !liveSnapshot) return;
    const focused = liveSnapshot.graph_nodes.find((node) => graphFocusIds.includes(node.id));
    if (focused) setSelected(focused);
  }, [graphFocusIds, liveSnapshot]);
  useEffect(() => {
    let active = true;
    setApiState("loading");
    // Rehydrate the last verified projection first so a refresh never leaves
    // the canvas empty while Aura responds. The network result below always
    // replaces this cache, so it cannot become the source of truth.
    try {
      const cached = window.sessionStorage.getItem(SNAPSHOT_CACHE_KEY);
      if (cached) {
        const payload = JSON.parse(cached) as Parameters<typeof mapPublicSnapshot>[0];
        if (payload && Array.isArray(payload.nodes) && Array.isArray(payload.edges) && active) {
          setLiveSnapshot(mapPublicSnapshot(payload));
          setApiState("cached");
        }
      }
    } catch {
      // Browser storage is optional (private mode and hardened browsers).
    }
    fetchPublicSnapshot()
      .then((payload) => {
        if (active) {
          setLiveSnapshot(mapPublicSnapshot(payload));
          try { window.sessionStorage.setItem(SNAPSHOT_CACHE_KEY, JSON.stringify(payload)); } catch { /* optional */ }
          setApiState("live");
        }
      })
      .catch(() => {
        if (active) setApiState("error");
      });
    return () => {
      active = false;
    };
  }, [attempt]);

  useEffect(() => {
    const controller = new AbortController();
    fetchPublicInsights(controller.signal)
      .then(setInsights)
      .catch(() => {
        // optional: the plain metrics and findings stay in their place
      });
    return () => controller.abort();
  }, [attempt]);

  const snapshot = merchantSnapshot ?? liveSnapshot ?? EMPTY_SNAPSHOT;
  // the insights sit beside a graph on screen, never on an empty stage
  const shownInsights = liveSnapshot ? insights : null;

  // The first load introduces the cards: once the graph has bloomed they turn their pages, one at
  // a time, and the nodes each page is about light up with it. It plays once per load, waits
  // under the pointer and in a hidden window, and any press, key or scroll ends it.
  const touring = Boolean(shownInsights) && !(compact && deckHidden);
  useEffect(() => {
    if (!touring || !shownInsights || toured.current) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const ids = (pages: { id: string }[]) => pages.map((page) => page.id);
    const steps = tourSteps(compact ? [ids(deckPages(shownInsights))] : [ids(ledgerPages(shownInsights)), ids(answerPages(shownInsights))]);
    if (steps.length < 2) return;
    const nextCard = (at: number) => steps[at + 1]?.findIndex((page, card) => page !== steps[at]![card]) ?? null;
    let at = 0;
    let timer = 0;
    const halt = () => {
      window.clearTimeout(timer);
      setTurning(null);
      for (const kind of ENDS_TOUR) window.removeEventListener(kind, end, true);
    };
    const end = () => {
      toured.current = true;
      halt();
    };
    const turn = () => {
      if (document.hidden || document.querySelector(".insight-menu:hover")) {
        timer = window.setTimeout(turn, 400);
        return;
      }
      at += 1;
      const open = steps[at]!;
      if (compact) setDeckTab(open[0] as DeckTab);
      else {
        setLedgerPage(open[0] as LedgerPage);
        if (open[1]) setInsightFocus(open[1] as InsightFocus);
      }
      if (at === steps.length - 1) {
        end();
        return;
      }
      setTurning(nextCard(at));
      timer = window.setTimeout(turn, TOUR_STEP_MS);
    };
    for (const kind of ENDS_TOUR) window.addEventListener(kind, end, true);
    timer = window.setTimeout(() => {
      setTurning(nextCard(0));
      timer = window.setTimeout(turn, TOUR_STEP_MS);
    }, INTRO_MS);
    return halt;
  }, [touring, compact]);

  // Left alone, the graph shows its styles in turn, each for its full time on screen. A node, an
  // answer or a question in hand holds the style, and so does a hidden window.
  const reading = Boolean(selected || selectedEdge || merchantSnapshot || merchantLoading || ask || chatBusy || showcase || chatResult);
  const styleWaits = rotating && Boolean(liveSnapshot) && !reading && drawnId === vizId && !viewport.reducedMotion;
  useEffect(() => {
    if (!styleWaits) return;
    const next = nextStyle(vizId);
    void sceneReady(VIZ_PROFILES.find((v) => v.id === next)!.formation);
    let timer = 0;
    const wait = () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => (document.hidden ? wait() : showStyle(next)), STYLE_TURN_MS);
    };
    const hold = (event: Event) => {
      // a pointer passing over holds nothing; one that presses or drags does
      if (event.type !== "pointermove" || (event as PointerEvent).buttons) wait();
    };
    for (const kind of HOLDS_STYLE) window.addEventListener(kind, hold, { capture: true, passive: true });
    wait();
    return () => {
      window.clearTimeout(timer);
      for (const kind of HOLDS_STYLE) window.removeEventListener(kind, hold, true);
    };
  }, [styleWaits, vizId]);

  const activeLayers = profile.layers.filter((l) => !mutedLayers.includes(l));
  const activeRels = profile.relationships.filter((r) => !mutedRels.includes(r));

  const { nodes, edges } = useMemo(() => {
    const keep = snapshot.graph_nodes.filter(
      (n) => activeLayers.includes(n.layer) && n.confidence >= minConfidence,
    );
    const ids = new Set(keep.map((n) => n.id));
    const keepEdges = snapshot.graph_edges.filter(
      (e) => ids.has(e.source) && ids.has(e.target) && activeRels.includes(e.relationship_type),
    );
    const sorted = [...keep].sort((a, b) => {
      if (sort === "label") return a.label.localeCompare(b.label);
      if (sort === "confidence") return b.confidence - a.confidence;
      if (sort === "sources") return b.source_count - a.source_count;
      return b.weight - a.weight;
    });
    return { nodes: sorted, edges: keepEdges };
  }, [snapshot, activeLayers.join(), activeRels.join(), minConfidence, sort]);

  const byId = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);
  const links = selected
    ? edges
        .filter((e) => e.source === selected.id || e.target === selected.id)
        .slice(0, 12)
        .map((e) => ({
          rel: e.relationship_type,
          other: byId.get(e.source === selected.id ? e.target : e.source)?.label ?? "—",
          conf: e.confidence,
        }))
    : [];


  const merchantState = merchantLoading
    ? "loading merchant neighborhood"
    : merchantError
      ? "neighborhood unavailable"
      : "merchant neighborhood";
  const githubMark = (
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 .7a11.3 11.3 0 0 0-3.57 22c.57.1.78-.25.78-.55v-2.1c-3.18.69-3.85-1.34-3.85-1.34-.52-1.32-1.27-1.67-1.27-1.67-1.04-.71.08-.7.08-.7 1.15.08 1.76 1.18 1.76 1.18 1.02 1.75 2.68 1.24 3.34.95.1-.74.4-1.24.73-1.53-2.54-.29-5.21-1.27-5.21-5.66 0-1.25.45-2.27 1.18-3.07-.12-.29-.51-1.45.11-3.03 0 0 .96-.31 3.13 1.17A10.9 10.9 0 0 1 12 6c.97 0 1.95.13 2.86.38 2.17-1.48 3.13-1.17 3.13-1.17.62 1.58.23 2.74.11 3.03.73.8 1.18 1.82 1.18 3.07 0 4.4-2.68 5.36-5.23 5.64.41.36.78 1.07.78 2.16v3.2c0 .3.2.66.79.55A11.3 11.3 0 0 0 12 .7Z" /></svg>
  );

  const filterFields = (
    <>
      <Field label="layers">
        <div className="flex flex-wrap gap-1">
          {profile.layers.map((l) => (
            <Chip
              key={l}
              on={activeLayers.includes(l)}
              color={theme.palette.layers[l]}
              onClick={() =>
                setMutedLayers((p) => (p.includes(l) ? p.filter((x) => x !== l) : [...p, l]))
              }
            >
              {l}
            </Chip>
          ))}
        </div>
      </Field>
      <Field label={`relationships · ${activeRels.length}/${profile.relationships.length}`}>
        <div className="flex flex-wrap gap-1">
          {profile.relationships.map((r) => (
            <Chip
              key={r}
              on={activeRels.includes(r)}
              onClick={() =>
                setMutedRels((p) => (p.includes(r) ? p.filter((x) => x !== r) : [...p, r]))
              }
            >
              {r.toLowerCase()}
            </Chip>
          ))}
        </div>
      </Field>
      <Field label={`confidence ≥ ${minConfidence.toFixed(2)}`}>
        <input
          type="range"
          min={0.6}
          max={0.99}
          step={0.01}
          value={minConfidence}
          onChange={(e) => setMinConfidence(Number(e.target.value))}
          className="h-[3px] w-full appearance-none bg-border accent-[color:var(--primary)]"
        />
      </Field>
      <Field label="sort">
        <div className="flex flex-wrap gap-1">
          {SORTS.map((s) => (
            <Chip key={s.id} on={sort === s.id} onClick={() => setSort(s.id)}>
              {s.name}
            </Chip>
          ))}
        </div>
      </Field>
      <Field label="reset">
        <button
          className="tag hover:text-foreground"
          onClick={() => {
            setMutedLayers([]);
            setMutedRels([]);
            setMinConfidence(0.6);
            setSort("weight");
          }}
        >
          restore defaults
        </button>
      </Field>
    </>
  );

  const findingItems = snapshot.findings.map((f) => (
    <li key={f.id} className="border-b border-border px-3 py-2.5 last:border-b-0">
      <div className="flex items-baseline justify-between">
        <span className={`tag ${STATUS[f.status]}`}>{f.status}</span>
        <span className="text-[9.5px] text-muted-foreground">
          {f.confidence.toFixed(2)}
        </span>
      </div>
      <p className="serif mt-1 text-[14px] leading-tight">{f.title}</p>
      <p className="finding-path mt-1 text-[9.5px] leading-relaxed text-muted-foreground">
        {f.graph_path.join("  ›  ")}
      </p>
    </li>
  ));

  const nodeDetails = selected && (
    <>
      <div className="border-b border-border px-3 py-2.5">
        <div className="flex items-center gap-2">
          <span className="h-3 w-[3px]" style={{ background: theme.palette.layers[selected.layer] }} />
          <span className="serif text-[17px] leading-none">{selected.label}</span>
        </div>
        <div className="facts mt-2 grid grid-cols-2 gap-y-1 text-[10px] text-muted-foreground">
          <span>layer · {selected.layer}</span>
          <span>scope · {selected.scope}</span>
          <span>conf · {selected.confidence.toFixed(2)}</span>
          <span>sources · {selected.source_count}</span>
          <span>privacy · {selected.privacy_state}</span>
          <span>centrality · {selected.weight.toFixed(1)}</span>
        </div>
      </div>
      <div className="tag border-b border-border px-3 py-2">relationships</div>
      {compact && !links.length && <p className="sheet-note">No relationships in this view.</p>}
      <ul className="max-h-[15rem] overflow-y-auto no-scrollbar">
        {links.map((l, i) => (
          <li
            key={i}
            className="rel-row flex items-baseline justify-between gap-2 border-b border-border px-3 py-1.5 last:border-b-0"
          >
            <span className="text-[9.5px] uppercase tracking-[0.14em] text-muted-foreground">
              {l.rel}
            </span>
            <span className="truncate text-[10.5px]">{l.other}</span>
            <span className="text-[9.5px] text-muted-foreground">{l.conf.toFixed(2)}</span>
          </li>
        ))}
      </ul>
    </>
  );

  const edgeDetails = selectedEdge && (
    <div className="space-y-2 px-3 py-3">
      <div className="serif text-[17px]">{selectedEdge.relationship_type}</div>
      <div className="facts grid grid-cols-2 gap-y-1 text-[10px] text-muted-foreground">
        <span>source · {byId.get(selectedEdge.source)?.label ?? selectedEdge.source}</span>
        <span>target · {byId.get(selectedEdge.target)?.label ?? selectedEdge.target}</span>
        <span>confidence · {selectedEdge.confidence.toFixed(2)}</span>
        <span>provenance · {selectedEdge.provenance_label}</span>
      </div>
    </div>
  );

  const answerCard = chatResult && (
    <section className="ask-answer pointer-events-auto" aria-live="polite">
      <div className="tag">
        {chatResult.answer.review_required
          ? "human review needed · clarification"
          : `verified response · ${chatResult.answer.verification_status}`}
      </div>
      <p className="ask-answer-text">{chatResult.answer.direct_answer ?? "Lunarbit abstained because the evidence was insufficient."}</p>
      {chatResult.answer.review_required && (
        <div className="ask-calculation">
          {chatResult.answer.review_reason === "clarification_required"
            ? <p>Please narrow the restaurant, platform, item, or time scope before Lunarbit reads the graph.</p>
            : <p>Lunarbit is waiting for a human clarification before continuing.</p>}
          <button className="ask-review-action" onClick={resumeReview} disabled={reviewBusy}>
            {reviewBusy ? "reviewing…" : "approve and continue"}
          </button>
        </div>
      )}
      {chatResult.answer.calculation && <p className="ask-calculation">{chatResult.answer.calculation}</p>}
      <div className="ask-meta">{chatResult.answer.citation_ids.length} citations · {graphFocusIds.length} focus nodes · turn {chatResult.turn_index}{chatResult.context_reused ? " · context reused" : ""}</div>
      {sessionHistory && sessionHistory.turns.length > 1 && <div className="ask-history">{sessionHistory.turns.slice(0, -1).map((turn) => <span key={turn.turn_index}>↳ {turn.question}{turn.review_required ? ` · review: ${turn.review_reason ?? "required"}` : ""}</span>)}</div>}
      {(streamCitations.length > 0 || chatResult.answer.citations.length > 0) && (
        <div className="ask-citations" aria-label="Evidence citations">
          {(streamCitations.length ? streamCitations : chatResult.answer.citations).slice(0, 6).map((citation) => <span key={citation.citation_id}>{citation.citation_id} · {(citation.authority_score * 100).toFixed(0)}%</span>)}
        </div>
      )}
    </section>
  );

  // the public answer: a reviewed synthetic scenario, or an abstention that says what Ask can answer
  const showcaseCard = showcase && (
    <section className="ask-answer pointer-events-auto" aria-live="polite">
      <div className="tag">{showcase.answer ? "verified · reviewed showcase" : "abstained · reviewed questions only"}</div>
      <p className="ask-answer-text">
        {showcase.answer?.direct_answer ?? "Lunarbit abstained: this public console answers only its reviewed showcase questions."}
      </p>
      {showcase.answer ? (
        <p className="ask-calculation">{showcase.answer.calculation}</p>
      ) : (
        <p className="ask-calculation">Try “did discounts offset delivery fees?” or “how did meal prices change over time?”</p>
      )}
      {/* a verified answer carries the reminder that its data is synthetic */}
      {showcase.answer && showcase.limitations[0] && <div className="ask-meta">{showcase.limitations[0]}</div>}
      {showcase.answer && showcase.answer.evidence.length > 0 && (
        <div className="ask-citations" aria-label="Evidence">
          {showcase.answer.evidence.slice(0, 4).map((card) => <span key={card.id}>{card.title}</span>)}
        </div>
      )}
    </section>
  );

  const lookOptions: Record<LookTool, Option[]> = {
    view: GRAPH_PROFILES.map((p) => ({ id: p.id, name: p.name, hint: p.scope })),
    style: VIZ_PROFILES.map((v) => ({ id: v.id, name: v.name, hint: v.hint })),
    theme: THEMES.map((t) => ({ id: t.id, name: t.name, hint: t.hint, swatches: Object.values(t.palette.layers) })),
  };
  const lookValue: Record<LookTool, string> = { view: profileId, style: vizId, theme: themeId };
  const lookName: Record<LookTool, string> = { view: profile.name, style: viz.name, theme: theme.name };
  const pickLook = (id: LookTool, value: string) => {
    stopRotating();
    if (id === "view") setProfileId(value);
    if (id === "theme") {
      styleTheme.current = null; // the reader's own pick outranks a style still on its way
      setThemeId(value);
    }
    if (id === "style") {
      showStyle(value);
    }
    // a view is a destination; styles and themes stay open so they can be compared
    if (id === "view") setTool(null);
  };
  // on desktop the mouse wheel over a look tool steps through its options
  const stepLook = (id: LookTool, delta: number) => {
    if (!delta) return;
    const list = lookOptions[id];
    const at = Math.max(0, list.findIndex((o) => o.id === lookValue[id]));
    pickLook(id, list[(at + (delta > 0 ? 1 : -1) + list.length) % list.length]!.id);
  };
  const toolTitle: Record<ToolId, string> = {
    view: `View · ${profile.name}${wide ? " · scroll to change" : ""}`,
    style: `Style · ${viz.name}${wide ? " · scroll to change" : ""}`,
    theme: `Theme · ${theme.name}${wide ? " · scroll to change" : ""}`,
    filters: `Filter and sort · ${nodes.length} nodes, ${edges.length} relationships`,
    findings: "Findings",
    metrics: "Metrics",
  };

  // One sheet at a time on compact screens; a picked node or relationship takes it over.
  const sheet: SheetId | null = compact ? (selected ? "node" : selectedEdge ? "edge" : tool) : null;
  const closeSheet = () => {
    if (selected) setSelected(null);
    else if (selectedEdge) setSelectedEdge(null);
    else setTool(null);
  };
  const pressTool = (id: ToolId) => {
    stopRotating();
    // the desktop keeps findings and metrics on plates beside the graph; their tools show or hide them
    if (wide && (id === "findings" || id === "metrics")) {
      setPlates((current) => ({ ...current, [id]: !current[id] }));
      return;
    }
    const showing = compact ? sheet === id : tool === id;
    if (compact) {
      setSelected(null);
      setSelectedEdge(null);
    }
    setTool(showing ? null : id);
  };

  // Escape closes whatever the toolbar opened; on desktop a click away does too.
  useEffect(() => {
    if (!tool && !(compact && (selected || selectedEdge))) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      if (compact) closeSheet();
      else setTool(null);
    };
    const onPointer = (event: PointerEvent) => {
      if (wide && tool && !(event.target as Element | null)?.closest?.("[data-toolbar]")) setTool(null);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onPointer);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onPointer);
    };
  }, [tool, wide, compact, selected, selectedEdge]);

  const findingsBody = shownInsights ? (
    <AnswerPanel insights={shownInsights} focus={insightFocus} />
  ) : findingItems.length ? (
    <ul>{findingItems}</ul>
  ) : (
    <p className="sheet-note">Findings appear when the live graph loads.</p>
  );
  const metricsBody = shownInsights ? (
    <LedgerPanel insights={shownInsights} />
  ) : (
    <>
      {snapshot.metrics.length ? (
        <dl className="metric-grid">
          {snapshot.metrics.map((m) => (
            <div key={m.label} className="metric-cell">
              <dt className="tag">{m.label}</dt>
              <dd>
                <span className="serif metric-value">{m.value}</span>
                <span className="metric-unit">{m.unit}</span>
              </dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="sheet-note">Metrics appear when the live graph loads.</p>
      )}
      <p className="sheet-note">{snapshot.disclosure}</p>
    </>
  );
  const toolBody = (id: ToolId): ReactNode =>
    isLook(id) ? (
      <OptionList label={id} value={lookValue[id]} options={lookOptions[id]} onPick={(value) => pickLook(id, value)} />
    ) : id === "filters" ? (
      filterFields
    ) : id === "findings" ? (
      findingsBody
    ) : (
      metricsBody
    );
  const sheets: Record<SheetId, { title: string; body: ReactNode }> = {
    view: { title: `view · ${profile.name}`, body: toolBody("view") },
    style: { title: `style · ${viz.name}`, body: toolBody("style") },
    theme: { title: `theme · ${theme.name}`, body: toolBody("theme") },
    filters: { title: "filter · sort", body: filterFields },
    findings: { title: shownInsights ? "findings · from the graph" : "findings · citation gated", body: findingsBody },
    metrics: { title: shownInsights ? "metrics · receipts to ledger" : "metrics", body: metricsBody },
    node: { title: `node · ${selected?.type ?? ""}`, body: nodeDetails },
    edge: { title: "relationship", body: edgeDetails },
  };
  const shown = sheet ? sheets[sheet] : null;

  // Compact screens show the deck whenever nothing else holds the space above the toolbar.
  const deckShown = Boolean(compact && shownInsights && !deckHidden && !shown && !showcase && !chatResult);
  // The nodes the open insight is about: the answer plate on desktop; the deck's tab or the findings sheet on compact screens.
  const answerPlateShown = wide && plates.findings && !selected && !selectedEdge;
  const compactFocus: InsightFocus | null = sheet === "findings" ? insightFocus : deckShown && deckTab !== "ledger" ? deckTab : null;
  const litIds = shownInsights
    ? litNodeIds(shownInsights, compact ? compactFocus : answerPlateShown ? insightFocus : null)
    : [];
  const insightDeck = deckShown && shownInsights && (
    <InsightMenu
      className="sheet insight-deck"
      label="Money insights"
      pages={deckPages(shownInsights)}
      page={deckTab}
      playing={turning === 0}
      onPage={setDeckTab}
      onHide={() => hideDeck(true)}
    />
  );

  // On desktop the look menus and the filters hang above their tool.
  const popover = (id: ToolId) => (
    <div className={`toolbar-popover${id === "filters" ? " toolbar-popover-wide" : ""}`} role="dialog" aria-label={toolTitle[id]}>
      <div className="toolbar-popover-head">
        <span className="tag">{isLook(id) ? id : "filter · sort"}</span>
        <span className="toolbar-popover-meta">{isLook(id) ? lookName[id] : `${nodes.length}n / ${edges.length}e`}</span>
      </div>
      <div className="toolbar-popover-body no-scrollbar">{toolBody(id)}</div>
    </div>
  );
  const toolSlot = (id: ToolId) => {
    const plate = wide && (id === "findings" || id === "metrics");
    const open = compact ? sheet === id : tool === id;
    return (
      <div key={id} className="toolbar-slot">
        <button
          type="button"
          className="toolbar-item"
          aria-label={id}
          title={toolTitle[id]}
          aria-expanded={plate ? undefined : open}
          aria-pressed={plate ? plates[id as "findings" | "metrics"] : undefined}
          aria-controls={compact ? "console-sheet" : undefined}
          onClick={() => pressTool(id)}
          onWheel={wide && isLook(id) ? (event) => stepLook(id, event.deltaY) : undefined}
        >
          <Icon name={id} />
        </button>
        {wide && open && !plate && popover(id)}
      </div>
    );
  };

  const toolbar = (
    <nav data-toolbar className="toolbar" aria-label="Console tools">
      {LOOK_TOOLS.map(toolSlot)}
      <span className="toolbar-rule" aria-hidden="true" />
      {READ_TOOLS.map(toolSlot)}
      <span className="toolbar-rule toolbar-rule-repo" aria-hidden="true" />
      <a className="toolbar-item toolbar-repo" href={LUNARBIT_PRODUCT_URL} target="_blank" rel="noreferrer" aria-label="Open Lunarbit on GitHub" title="Lunarbit on GitHub">
        {githubMark}
      </a>
    </nav>
  );

  const askPill = (
    <div data-dock="ask" className="ask-pill">
      <span className="ask-icon">
        <Icon name="ask" />
      </span>
      <input
        value={ask}
        onChange={(e) => setAsk(e.target.value)}
        onKeyDown={(e) => {
          if (e.key !== "Enter") return;
          e.preventDefault();
          submitAsk();
        }}
        aria-label="Ask Lunarbit"
        placeholder={
          PRIVATE_CHAT
            ? compact ? "reconcile fees for ORD-4821" : "reconcile delivery fees for ORD-4821"
            : compact ? "did discounts offset fees?" : "did discounts offset delivery fees?"
        }
      />
      {queryState && <span className="ask-status">{queryState}</span>}
      <button type="button" onClick={submitAsk} aria-label="Submit question" className="ask-send" disabled={!ask.trim() || chatBusy}>
        <Icon name="send" />
      </button>
    </div>
  );

  return (
    <main
      ref={stageRef}
      // the compact dock grows up to the header's measured bottom edge and no further
      style={{ ...theme.vars, ...(chrome.top !== undefined ? { "--header-bottom": `${chrome.top}px` } : null) } as CSSProperties}
      data-viewport-profile={viewport.profile}
      data-orientation={viewport.orientation}
      data-pointer={viewport.coarsePointer ? "coarse" : "fine"}
      data-reduced-motion={viewport.reducedMotion ? "true" : "false"}
      data-segmented={viewport.segmented ? "true" : "false"}
      className={`app-shell theme-${themeId} relative h-screen w-full overflow-hidden bg-background text-foreground`}
    >
      <GraphSurface
        nodes={nodes}
        edges={edges}
        palette={theme.palette}
        viz={viz}
        selectedId={selected?.id ?? null}
        litIds={litIds}
        onSelect={handleNodeSelect}
        onLinkSelect={handleEdgeSelect}
        onStyleDrawn={handleStyleDrawn}
        clear={chrome}
      />

      {/* Only an empty stage shows the failure: a graph already on screen stays usable. */}
      {!liveSnapshot && (apiState === "error" || (attempt > 0 && apiState === "loading")) && (
        <div role="alert" className="pointer-events-auto absolute inset-x-0 top-1/2 mx-auto w-[min(34rem,calc(100%-2rem))] -translate-y-1/2 border border-[color:var(--destructive)] bg-background p-5 text-center">
          <div className="tag text-[color:var(--destructive)]">live graph unavailable</div>
          <p className="serif mt-2 text-[18px]">The graph service did not answer.</p>
          <p className="mt-2 text-[10px] leading-relaxed text-muted-foreground">
            Lunarbit draws only the verified public projection, never stand-in data. Try again in a moment.
          </p>
          <button
            type="button"
            onClick={() => setAttempt((count) => count + 1)}
            disabled={apiState === "loading"}
            className="tag mt-4 min-h-11 border border-border px-4 hover:text-foreground disabled:cursor-wait disabled:opacity-55"
          >
            {apiState === "loading" ? "trying again…" : "try again"}
          </button>
        </div>
      )}

      {wide && (merchantSnapshot || merchantLoading || merchantError) && (
        <div ref={merchantStatusRef} className="merchant-neighborhood-status pointer-events-auto absolute left-1/2 top-[5.5rem] z-20 -translate-x-1/2">
          <div className="plate flex max-w-[min(32rem,calc(100vw-2rem))] items-center gap-3 px-3 py-2">
            <span className="tag">{merchantState}</span>
            {merchantSnapshot && !merchantLoading && <span className="text-[10px] text-muted-foreground">{nodes.length} nodes · {edges.length} relationships</span>}
            {(merchantSnapshot || merchantError) && (
              <button type="button" className="tag shrink-0 hover:text-foreground" onClick={clearMerchantNeighborhood}>
                {merchantSnapshot ? "overview" : "dismiss"}
              </button>
            )}
          </div>
        </div>
      )}

      {/* HDR pass: luminance lift, vignette, fine grain */}
      <div className="hdr pointer-events-none absolute inset-0" />
      <div className="grain pointer-events-none absolute inset-0" />

      {/* top bar: the wordmark; every control rides in the floating toolbar */}
      <header ref={headerRef} className="pointer-events-none absolute inset-x-0 top-0 flex flex-wrap items-start justify-between gap-2 p-4">
        <div className="brand-row pointer-events-auto flex items-baseline gap-2.5 px-1 pt-1">
          <h1 className="text-foreground">
            <a href={LUNARBIT_PRODUCT_URL} aria-label="Open Lunarbit project" className="lunarbit-mark-link">
              <Wordmark className="lunarbit-mark" />
            </a>
          </h1>
        </div>

        {compact && shownInsights && deckHidden && !(merchantSnapshot || merchantLoading || merchantError) && (
          <InsightStrip insights={shownInsights} onOpen={() => hideDeck(false)} />
        )}

        {compact && (merchantSnapshot || merchantLoading || merchantError) && (
          <div className="merchant-strip pointer-events-auto" role="status">
            <span className="tag">{merchantState}</span>
            {merchantSnapshot && !merchantLoading && <span className="merchant-strip-meta">{nodes.length}n / {edges.length}e</span>}
            {(merchantSnapshot || merchantError) && (
              <button type="button" className="merchant-strip-action tag" onClick={clearMerchantNeighborhood}>
                {merchantSnapshot ? "overview" : "dismiss"}
              </button>
            )}
          </div>
        )}
      </header>

      {wide && (
        <>
          {/* left: metrics ledger, once there are metrics to show */}
          {plates.metrics && shownInsights && (
            <div ref={ledgerRef} className="pointer-events-none absolute left-4 top-1/2 hidden -translate-y-1/2 lg:block">
              <InsightMenu
                className="plate insight-plate w-[17rem]"
                label="Ledger"
                pages={ledgerPages(shownInsights)}
                page={ledgerPage}
                playing={turning === 0}
                onPage={setLedgerPage}
                footer={<p className="insight-note">{shownInsights.disclosure}</p>}
              />
            </div>
          )}
          {plates.metrics && !shownInsights && snapshot.metrics.length > 0 && (
            <div ref={ledgerRef} className="pointer-events-none absolute left-4 top-1/2 hidden -translate-y-1/2 lg:block">
              <div className="pointer-events-auto plate w-[12.5rem]">
                {snapshot.metrics.map((m) => (
                  <div key={m.label} className="border-b border-border px-3 py-2 last:border-b-0">
                    <div className="tag">{m.label}</div>
                    <div className="mt-1 flex items-baseline gap-1.5">
                      <span className="serif text-[19px] leading-none">{m.value}</span>
                      <span className="text-[9.5px] text-muted-foreground">{m.unit}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* right: inspector / findings */}
          <div ref={inspectorRef} className="pointer-events-none absolute right-4 top-1/2 hidden w-[19rem] -translate-y-1/2 lg:block">
            {selected ? (
              <div className="pointer-events-auto plate">
                <div className="flex items-center justify-between border-b border-border px-3 py-2">
                  <span className="tag">node · {selected.type}</span>
                  <button className="tag hover:text-foreground" onClick={() => setSelected(null)}>
                    close
                  </button>
                </div>
                {nodeDetails}
              </div>
            ) : selectedEdge ? (
              <div className="pointer-events-auto plate">
                <div className="flex items-center justify-between border-b border-border px-3 py-2">
                  <span className="tag">relationship</span>
                  <button className="tag hover:text-foreground" onClick={() => setSelectedEdge(null)}>close</button>
                </div>
                {edgeDetails}
              </div>
            ) : plates.findings && shownInsights ? (
              <InsightMenu
                className="plate insight-plate"
                label="Findings from the graph"
                pages={answerPages(shownInsights)}
                page={insightFocus}
                playing={turning === 1}
                onPage={setInsightFocus}
                onHide={() => setPlates((current) => ({ ...current, findings: false }))}
              />
            ) : (
              plates.findings && findingItems.length > 0 && (
                <div className="pointer-events-auto plate">
                  <div className="flex items-center justify-between border-b border-border px-3 py-2">
                    <span className="tag">findings · citation gated</span>
                    <button className="tag hover:text-foreground" onClick={() => setPlates((current) => ({ ...current, findings: false }))}>
                      hide
                    </button>
                  </div>
                  <ul className="max-h-[24rem] overflow-y-auto no-scrollbar">{findingItems}</ul>
                </div>
              )
            )}
          </div>
        </>
      )}

      {/* bottom: the open sheet (compact), an answer, then the floating toolbar and the Ask pill */}
      <footer ref={dockRef} className="dock pointer-events-none absolute inset-x-0 bottom-0">
        {shown && (
          <section id="console-sheet" data-sheet={sheet} className="sheet" aria-label={shown.title}>
            <div className="sheet-head">
              <span className="tag">{shown.title}</span>
              <button type="button" className="sheet-close tag" onClick={closeSheet}>close</button>
            </div>
            <div className="sheet-body no-scrollbar">{shown.body}</div>
          </section>
        )}
        {PRIVATE_CHAT ? answerCard : showcaseCard}
        {insightDeck}
        <div className="dock-bar">
          {toolbar}
          {askPill}
        </div>
      </footer>

      <p className="pointer-events-none absolute bottom-4 left-4 hidden max-w-md text-[9px] leading-relaxed text-muted-foreground/70 2xl:block">
        {snapshot.disclosure}
      </p>
    </main>
  );
}
