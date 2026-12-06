// Shared pieces of the same-origin API proxies. Files starting with an underscore are not routes.

export interface PublicProxyRequest {
  method?: string;
  query: Record<string, string | string[] | undefined>;
  body?: unknown;
  headers: Record<string, string | undefined>;
  url?: string;
}

export interface PublicProxyResponse {
  status(code: number): PublicProxyResponse;
  json(body: unknown): void;
  setHeader(name: string, value: string): void;
  write(chunk: Uint8Array): void;
  end(): void;
}

const ALLOWED_METHODS = new Set(["GET", "POST"]);
export const MAX_REQUEST_BYTES = 64 * 1024;

export function reject(response: PublicProxyResponse, status: number, message: string): void {
  response.status(status).json({ error: message });
}

/**
 * The route's path segments, decoded once. A segment that still holds a separator, a dot-segment
 * or another escape after that one decode is refused: `%2e%2e`, `%252e` and `%2F` would otherwise
 * become `..` or `/` again in the upstream URL.
 */
export function routeSegments(request: PublicProxyRequest): string[] | null {
  const raw = request.query.path;
  const parts = (Array.isArray(raw) ? raw.join("/") : raw ?? "").split("/");
  const segments: string[] = [];
  for (const part of parts) {
    let segment: string;
    try {
      segment = decodeURIComponent(part);
    } catch {
      return null;
    }
    if (segment === "." || segment === ".." || !/^[A-Za-z0-9._~:-]+$/.test(segment)) return null;
    segments.push(segment);
  }
  return segments;
}

const ADDRESS = /^[0-9A-Fa-f.:]{2,45}$/;

/**
 * Who is asking, for the API's per-visitor rate limits. Every request reaches the API from the
 * proxy, so the proxy names the visitor and signs the claim with a secret the API shares; the
 * hosting edge sets these request headers itself. Without the secret nothing is sent.
 */
export function visitorHeaders(request: PublicProxyRequest): Record<string, string> {
  const secret = process.env.LUNARBIT_PROXY_SECRET;
  if (!secret) return {};
  const forwarded = request.headers["x-forwarded-for"]?.split(",")[0];
  const address = (request.headers["x-real-ip"] ?? forwarded ?? "").trim();
  if (!ADDRESS.test(address)) return {};
  return { "X-Lunarbit-Client-IP": address, "X-Lunarbit-Proxy-Secret": secret };
}

/** Send the upstream answer on as it arrives, so streamed answers stream. */
export async function relay(upstream: globalThis.Response, response: PublicProxyResponse): Promise<void> {
  response.status(upstream.status);
  response.setHeader("Cache-Control", "no-store");
  response.setHeader("Content-Type", upstream.headers.get("content-type") ?? "application/json");
  if (!upstream.body) {
    response.end();
    return;
  }
  const reader = upstream.body.getReader();
  try {
    while (true) {
      const chunk = await reader.read();
      if (chunk.done) break;
      response.write(Buffer.from(chunk.value));
    }
  } finally {
    reader.releaseLock();
    response.end();
  }
}

/** The API origin, or null when it is missing or not plain HTTP(S). */
export function apiOrigin(): string | null {
  const origin = process.env.LUNARBIT_API_URL?.replace(/\/$/, "");
  if (!origin) return null;
  try {
    return ["http:", "https:"].includes(new URL(origin).protocol) ? origin : null;
  } catch {
    return null;
  }
}

function allowedPath(namespace: "public" | "query", segments: string[]): boolean {
  if (namespace === "query") return segments.length === 1 && segments[0] === "plan";
  if (segments.length === 1) return segments[0] === "snapshot" || segments[0] === "showcase-answer";
  return (
    segments.length === 3 &&
    segments[0] === "merchant" &&
    /^pub:node:[a-j]{12}$/.test(segments[1]) &&
    segments[2] === "neighborhood"
  );
}

export function createPublicProxy(namespace: "public" | "query") {
  return async function handler(
    request: PublicProxyRequest,
    response: PublicProxyResponse,
  ): Promise<void> {
    if (!ALLOWED_METHODS.has(request.method ?? "")) {
      response.setHeader("Allow", "GET, POST");
      reject(response, 405, "method not allowed");
      return;
    }
    const contentLength = Number(request.headers["content-length"] ?? 0);
    if (Number.isFinite(contentLength) && contentLength > MAX_REQUEST_BYTES) {
      reject(response, 413, "request body exceeds the configured limit");
      return;
    }

    const origin = apiOrigin();
    if (!origin) {
      reject(response, 503, "public API proxy is not configured");
      return;
    }
    const segments = routeSegments(request);
    if (!segments || !allowedPath(namespace, segments)) {
      reject(response, 400, "invalid public API path");
      return;
    }

    // the visitor's query string is never passed on: no public route takes one
    const target = new URL(`/v1/${namespace}/${segments.map(encodeURIComponent).join("/")}`, origin);
    const body = request.method === "POST" ? JSON.stringify(request.body ?? {}) : undefined;
    let upstream: globalThis.Response;
    try {
      upstream = await fetch(target, {
        method: request.method,
        headers: {
          Accept: request.headers.accept ?? "application/json",
          ...(body ? { "Content-Type": "application/json" } : {}),
          ...visitorHeaders(request),
        },
        body,
      });
    } catch {
      reject(response, 502, "public API is unavailable");
      return;
    }
    await relay(upstream, response);
  };
}
