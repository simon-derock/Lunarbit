// Server-side proxy for the private chat. The bearer token stays in the server runtime.
//
// Private chat answers from personal records, so the public site leaves this proxy closed: it
// exists only where a private, access-controlled deployment sets LUNARBIT_PRIVATE_PROXY=enabled.
// Even then it forwards just the three routes the console uses, each with its own method. Every
// refused request gets the same 404, so the proxy reveals nothing about what lies behind it.
import {
  MAX_REQUEST_BYTES,
  apiOrigin,
  reject,
  relay,
  routeSegments,
  visitorHeaders,
  type PublicProxyRequest as VercelRequest,
  type PublicProxyResponse as VercelResponse,
} from "../_public-proxy";

const SESSION = /^session:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

function consoleRoute(method: string, segments: string[]): boolean {
  const [area, session, ...rest] = segments;
  if (area !== "chat" || !session) return false;
  if (segments.length === 2) return session === "stream" && method === "POST";
  if (!SESSION.test(session)) return false;
  if (rest.length === 1 && rest[0] === "history") return method === "GET";
  return rest.length === 2 && rest[0] === "review" && rest[1] === "resume" && method === "POST";
}

export default async function handler(request: VercelRequest, response: VercelResponse): Promise<void> {
  const segments = routeSegments(request);
  if (
    process.env.LUNARBIT_PRIVATE_PROXY !== "enabled" ||
    !segments ||
    !consoleRoute(request.method ?? "", segments)
  ) {
    reject(response, 404, "not found");
    return;
  }
  const contentLength = Number(request.headers["content-length"] ?? 0);
  if (Number.isFinite(contentLength) && contentLength > MAX_REQUEST_BYTES) {
    reject(response, 413, "request body exceeds the configured limit");
    return;
  }
  const origin = apiOrigin();
  const token = process.env.LUNARBIT_PRIVATE_API_TOKEN;
  if (!origin || !token) {
    reject(response, 503, "private API proxy is not configured");
    return;
  }

  // the visitor's query string is never passed on: no console route takes one
  const target = new URL(`/v1/private/${segments.map(encodeURIComponent).join("/")}`, origin);
  const body = request.method === "POST" ? JSON.stringify(request.body ?? {}) : undefined;
  let upstream: globalThis.Response;
  try {
    upstream = await fetch(target, {
      method: request.method,
      headers: {
        Accept: request.headers.accept ?? "application/json",
        ...(body ? { "Content-Type": "application/json" } : {}),
        ...visitorHeaders(request),
        Authorization: `Bearer ${token}`,
      },
      body,
    });
  } catch {
    reject(response, 502, "private API is unavailable");
    return;
  }
  await relay(upstream, response);
}
