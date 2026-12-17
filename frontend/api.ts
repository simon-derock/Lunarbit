import type { Finding, GraphEdge, GraphNode, LayerId, Metric, Snapshot } from "./graph";
import { showcaseAnswerKey } from "./showcase";

// Same-origin proxy is the safe local/network default. A loopback URL would
// resolve on the visitor's device and breaks phones or another laptop on LAN.
const API_BASE = import.meta.env.VITE_LUNARBIT_API_URL ?? "";

function publicApiUrl(path: string): string {
  return API_BASE ? `${API_BASE}${path}` : `/api/public${path}`;
}

/**
 * A static build reads files exported from the graph (scripts/export_public_site.py) instead of
 * calling an API; read at call time so tests can switch it, and inlined by Vite in a build.
 */
function staticData(): boolean {
  return import.meta.env.VITE_LUNARBIT_STATIC_DATA === "enabled";
}

async function fetchWithRetry(input: RequestInfo | URL, init?: RequestInit, attempts = 3): Promise<Response> {
  let lastError: unknown;
  for (let attempt = 0; attempt < attempts; attempt += 1) {
    try {
      const response = await fetch(input, init);
      // a refusal (4xx) would only be refused again; server and network failures get another try
      if (response.ok || response.status < 500 || attempt === attempts - 1) return response;
      lastError = new Error(`request failed: ${response.status}`);
    } catch (error) {
      lastError = error;
      if (error instanceof DOMException && error.name === "AbortError") throw error;
      if (attempt === attempts - 1) throw error;
    }
    await new Promise((resolve) => window.setTimeout(resolve, 400 * (attempt + 1)));
  }
  throw lastError instanceof Error ? lastError : new Error("request failed");
}

export interface PublicSnapshotPayload {
  mode: string;
  disclosure: string;
  metrics: { label: string; value: string; detail?: string | null }[];
  sample_questions: string[];
  nodes: {
    id: string;
    label: string;
    title: string;
    subtitle: string;
    properties: Record<string, string | number | boolean | null>;
  }[];
  edges: {
    id: string;
    source: string;
    target: string;
    relationship: string;
    properties: Record<string, string | number | boolean | null>;
  }[];
}

export interface PublicQueryPlanPayload {
  intent: string;
  selected_tools: string[];
  actions: string[];
  action_budget: number;
  maximum_depth: number;
  candidate_paths_per_step: number;
  verification_required: boolean;
}

export interface StreamAnswer {
  status: string;
  direct_answer: string | null;
  calculation: string | null;
  fact_count: number;
  citation_ids: string[];
  citations: { citation_id: string; chunk_node_id: string; source_node_id: string; authority_score: number; supports_claim_ids: string[]; quality_flags: string[] }[];
  verification_status: string;
  limitations: string[];
  abstention_reason: string | null;
  review_required: boolean;
  review_reason: string | null;
}

export interface ChatStreamResult {
  session_id: string;
  turn_index: number;
  context_reused: boolean;
  answer: StreamAnswer;
}

export interface SessionHistory {
  session_id: string;
  turns: {
    turn_index: number;
    question: string;
    status: string;
    review_required: boolean;
    review_reason: string | null;
  }[];
}

export function parseSseFrame(frame: string): { event: string; data: Record<string, unknown> } | null {
  const event = frame.match(/^event:\s*(\S+)/m)?.[1];
  const raw = frame.match(/^data:\s*(.*)$/m)?.[1];
  if (!event || !raw) return null;
  const data = JSON.parse(raw) as Record<string, unknown>;
  return { event, data };
}

export async function fetchSessionHistory(sessionId: string): Promise<SessionHistory> {
  const response = await fetchWithRetry(`/api/private/chat/${encodeURIComponent(sessionId)}/history`);
  if (!response.ok) throw new Error(`history request failed: ${response.status}`);
  return (await response.json()) as SessionHistory;
}

export async function resumeReviewedChat(
  sessionId: string,
  turnIndex: number,
): Promise<ChatStreamResult> {
  const response = await fetchWithRetry(
    `/api/private/chat/${encodeURIComponent(sessionId)}/review/resume`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ turn_index: turnIndex, decision: "approved" }),
    },
    1,
  );
  if (!response.ok) throw new Error(`review resume failed: ${response.status}`);
  return (await response.json()) as ChatStreamResult;
}

export async function streamPrivateChat(
  question: string,
  onStage: (stage: string) => void,
  onCitation: (citation: StreamAnswer["citations"][number]) => void,
  onGraphFocus: (nodeIds: string[]) => void,
  sessionId?: string,
  signal?: AbortSignal,
): Promise<ChatStreamResult> {
  // A POST stream is deliberately never retried: replaying it could duplicate a turn.
  const response = await fetchWithRetry("/api/private/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, ...(sessionId ? { session_id: sessionId } : {}) }),
    signal,
  }, 1);
  if (!response.ok || !response.body) throw new Error(`chat stream failed: ${response.status}`);
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let result: ChatStreamResult | null = null;
  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value ?? new Uint8Array(), { stream: !done });
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";
    for (const frame of frames) {
      const parsed = parseSseFrame(frame);
      if (!parsed) continue;
      const { event, data: payload } = parsed;
      if (event === "thinking") onStage(String(payload.stage ?? "thinking"));
      if (event === "calculation") onStage("calculation");
      if (event === "citation") onCitation(payload as unknown as StreamAnswer["citations"][number]);
      if (event === "graph_focus") onGraphFocus(Array.isArray(payload.node_ids) ? payload.node_ids.map(String) : []);
      if (event === "answer") result = payload as unknown as ChatStreamResult;
      if (event === "error") throw new Error(String(payload.detail ?? payload.code ?? "chat failed"));
    }
    if (done) break;
  }
  if (!result) throw new Error("chat stream ended without an answer");
  return result;
}

export async function fetchPublicSnapshot(signal?: AbortSignal): Promise<PublicSnapshotPayload> {
  const url = staticData() ? "/data/snapshot.json" : publicApiUrl("/snapshot");
  const response = await fetchWithRetry(url, { signal });
  if (!response.ok) throw new Error(`snapshot request failed: ${response.status}`);
  return (await response.json()) as PublicSnapshotPayload;
}

/** Money insights computed by code from the graph (src/lunarbit/public_insights.py). */
export interface PublicInsightsPayload {
  disclosure: string;
  pipeline: { label: string; count: number }[];
  orders: { platform: string; order_type: string; orders: number }[];
  total_orders: number;
  restaurants: number;
  outlets: number;
  ranked_orders: number;
  checks: number;
  exact_checks: number;
  conflicting_checks: number;
  algorithm_version: string;
  ranking: { public_id: string; name: string; orders: number; sources: number }[];
  bill: {
    public_id: string;
    merchant: string;
    platform: string;
    currency: string;
    checks: { formula: string; calculated: string; stated: string; gap: string; status: string }[];
  } | null;
}

export async function fetchPublicInsights(signal?: AbortSignal): Promise<PublicInsightsPayload> {
  const url = staticData() ? "/data/insights.json" : publicApiUrl("/insights");
  const response = await fetchWithRetry(url, { signal });
  if (!response.ok) throw new Error(`insights request failed: ${response.status}`);
  return (await response.json()) as PublicInsightsPayload;
}

export interface PublicShowcaseAnswerPayload {
  status: "verified" | "abstained";
  answer: {
    status: string;
    direct_answer: string;
    calculation: string;
    confidence_scope: string;
    graph_path: string[];
    evidence: { id: string; title: string; authority: string; truth_scope: string; disclosure: string }[];
    limitations: string[];
  } | null;
  limitations: string[];
}

/**
 * Ask the reviewed public showcase. It answers its reviewed synthetic scenarios and abstains on
 * anything else, without touching private retrieval: the public site's Ask never reaches the
 * private chat.
 */
export async function fetchShowcaseAnswer(question: string, signal?: AbortSignal): Promise<PublicShowcaseAnswerPayload> {
  if (staticData()) {
    // the static site matches the question here and fetches that reviewed answer as a file
    const response = await fetchWithRetry(`/data/showcase/${showcaseAnswerKey(question) ?? "abstained"}.json`, { signal });
    if (!response.ok) throw new Error(`showcase request failed: ${response.status}`);
    return (await response.json()) as PublicShowcaseAnswerPayload;
  }
  const response = await fetchWithRetry(publicApiUrl("/showcase-answer"), {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ question }),
    signal,
  });
  if (!response.ok) throw new Error(`showcase request failed: ${response.status}`);
  return (await response.json()) as PublicShowcaseAnswerPayload;
}

/**
 * Fetch the reviewed public neighborhood for one canonical merchant alias.
 *
 * The alias is the opaque `pub:*` identifier already present in the snapshot;
 * no private Neo4j identifier is ever sent to the browser or exposed in the
 * URL. The endpoint returns the same graph DTO as the overview projection so
 * the renderer can switch frames without a second data model.
 */
export async function fetchPublicMerchantNeighborhood(
  merchantId: string,
  signal?: AbortSignal,
): Promise<PublicSnapshotPayload> {
  if (!/^pub:node:[a-j]{12}$/.test(merchantId)) {
    throw new Error("invalid public merchant identifier");
  }
  const url = staticData()
    ? `/data/merchant/${merchantId.slice("pub:node:".length)}.json`
    : publicApiUrl(`/merchant/${encodeURIComponent(merchantId)}/neighborhood`);
  const response = await fetchWithRetry(url, { signal });
  if (!response.ok) throw new Error(`merchant neighborhood request failed: ${response.status}`);
  return (await response.json()) as PublicSnapshotPayload;
}

export async function fetchQueryPlan(question: string): Promise<PublicQueryPlanPayload> {
  const url = API_BASE ? `${API_BASE}/v1/query/plan` : "/api/query/plan";
  const response = await fetchWithRetry(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!response.ok) throw new Error(`query plan request failed: ${response.status}`);
  return (await response.json()) as PublicQueryPlanPayload;
}

const LAYER_BY_LABEL: Record<string, LayerId> = {
  Platform: "commerce",
  Order: "commerce",
  Merchant: "commerce",
  Item: "product",
  MoneyComponent: "financial",
  Evidence: "evidence",
  Reconciliation: "financial",
};

function layerFor(label: string): LayerId {
  return LAYER_BY_LABEL[label] ?? "intelligence";
}

export function mapPublicSnapshot(payload: PublicSnapshotPayload): Snapshot {
  const graph_nodes: GraphNode[] = payload.nodes.map((node, index) => {
    const layer = layerFor(node.label);
    const confidence = Number(node.properties.confidence ?? 0.95);
    return {
      id: node.id,
      type: node.label,
      layer,
      label: node.title,
      weight: 2 + Math.min(8, Number(node.properties.weight ?? 2)),
      source_count: Number(node.properties.source_count ?? 1),
      confidence: Number.isFinite(confidence) ? confidence : 0.95,
      privacy_state: "public",
      scope: node.subtitle || `public-${index + 1}`,
    };
  });
  const graph_edges: GraphEdge[] = payload.edges.map((edge) => ({
    id: edge.id,
    source: edge.source,
    target: edge.target,
    relationship_type: edge.relationship,
    confidence: Number(edge.properties.confidence ?? 0.95),
    provenance_label: "public projection",
  }));
  const metrics: Metric[] = payload.metrics.map((metric) => ({
    label: metric.label,
    value: metric.value,
    unit: metric.detail ?? "aggregate",
    scope: payload.mode,
  }));
  const findings: Finding[] = payload.sample_questions.slice(0, 6).map((question, index) => ({
    id: `public-question-${index + 1}`,
    title: question,
    confidence: 0.95,
    status: "verified",
    graph_path: graph_nodes.slice(index, index + 3).map((node) => node.label),
  }));
  return { metrics, graph_nodes, graph_edges, findings, disclosure: payload.disclosure };
}
