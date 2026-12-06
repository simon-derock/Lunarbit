import { beforeEach, describe, expect, it, vi } from "vitest";
import handler from "./api/private/[...path]";
import { createPublicProxy } from "./api/_public-proxy";

function responseDouble() {
  const response = {
    end: vi.fn(),
    json: vi.fn(),
    setHeader: vi.fn(),
    status: vi.fn().mockReturnThis(),
    write: vi.fn(),
  };
  return response;
}

const SESSION = "session:00000000-0000-4000-8000-000000000001";

describe("Vercel private API proxy", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    process.env.LUNARBIT_API_URL = "https://api.example.test";
    process.env.LUNARBIT_PRIVATE_API_TOKEN = "server-secret";
    // a private deployment opts in; the public site never sets this
    process.env.LUNARBIT_PRIVATE_PROXY = "enabled";
    delete process.env.LUNARBIT_PROXY_SECRET;
  });

  it("injects the server token and streams an allowed request", async () => {
    const response = responseDouble();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response("event: done\ndata: {}\n\n", {
          status: 200,
          headers: { "content-type": "text/event-stream" },
        }),
      ),
    );

    await handler(
      {
        method: "POST",
        query: { path: "chat/stream" },
        body: { question: "How many orders?" },
        headers: { accept: "text/event-stream" },
      } as never,
      response as never,
    );

    expect(fetch).toHaveBeenCalledWith(
      new URL("https://api.example.test/v1/private/chat/stream"),
      expect.objectContaining({
        method: "POST",
        body: '{"question":"How many orders?"}',
        headers: expect.objectContaining({ Authorization: "Bearer server-secret" }),
      }),
    );
    expect(response.status).toHaveBeenCalledWith(200);
    expect(response.write).toHaveBeenCalled();
    expect(response.end).toHaveBeenCalled();
  });

  it("rejects traversal before contacting the upstream API", async () => {
    const response = responseDouble();
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    await handler(
      { method: "GET", query: { path: "../admin" }, headers: {} } as never,
      response as never,
    );

    // every refused private path looks like a route that does not exist
    expect(response.status).toHaveBeenCalledWith(404);
    expect(response.json).toHaveBeenCalledWith({ error: "not found" });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("rejects oversized bodies before contacting the upstream API", async () => {
    const response = responseDouble();
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    await handler(
      {
        method: "POST",
        query: { path: "chat/stream" },
        headers: { "content-length": String(64 * 1024 + 1) },
        body: {},
      } as never,
      response as never,
    );

    expect(response.status).toHaveBeenCalledWith(413);
    expect(response.json).toHaveBeenCalledWith({
      error: "request body exceeds the configured limit",
    });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("forwards the bounded HITL resume route with the server token", async () => {
    const response = responseDouble();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ turn_index: 2, answer: { status: "verified" } }), {
          status: 200,
          headers: { "content-type": "application/json" },
        }),
      ),
    );

    await handler(
      {
        method: "POST",
        query: { path: `chat/${encodeURIComponent(SESSION)}/review/resume` },
        body: { turn_index: 1, decision: "approved" },
        headers: { accept: "application/json" },
      } as never,
      response as never,
    );

    expect(fetch).toHaveBeenCalledWith(
      new URL(`https://api.example.test/v1/private/chat/${encodeURIComponent(SESSION)}/review/resume`),
      expect.objectContaining({
        method: "POST",
        headers: expect.objectContaining({ Authorization: "Bearer server-secret" }),
      }),
    );
    expect(response.status).toHaveBeenCalledWith(200);
  });
});

describe("Vercel private API proxy on the public site", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    process.env.LUNARBIT_API_URL = "https://api.example.test";
    process.env.LUNARBIT_PRIVATE_API_TOKEN = "server-secret";
    process.env.LUNARBIT_PRIVATE_PROXY = "enabled";
  });

  const call = async (method: string, path: string, url?: string) => {
    const response = responseDouble();
    const fetchMock = vi.fn().mockResolvedValue(new Response("{}", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await handler({ method, query: { path }, body: {}, headers: {}, url } as never, response as never);
    return { response, fetchMock };
  };

  it("stays closed unless a private deployment enables it", async () => {
    delete process.env.LUNARBIT_PRIVATE_PROXY;
    const { response, fetchMock } = await call("POST", "chat/stream");
    expect(response.status).toHaveBeenCalledWith(404);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("forwards only the routes the console uses, each with its own method", async () => {
    const refused: Array<[string, string]> = [
      ["POST", "retrieval"],
      ["POST", "answers"],
      ["GET", "chat/stream"],
      ["POST", `chat/${SESSION}/history`],
      ["GET", "chat/session:test/history"],
      ["GET", `chat/${SESSION}/history/extra`],
      ["GET", `chat/${SESSION}/review/resume`],
      ["GET", "chat/%2e%2e/%2e%2e/public/snapshot"],
      ["GET", "chat/%252e%252e/history"],
      ["GET", `chat/${SESSION}%2Fhistory`],
    ];
    for (const [method, path] of refused) {
      const { response, fetchMock } = await call(method, path);
      expect(response.status, `${method} ${path}`).toHaveBeenCalledWith(404);
      expect(fetchMock, `${method} ${path}`).not.toHaveBeenCalled();
    }
    const { fetchMock } = await call("GET", `chat/${SESSION}/history`);
    expect(fetchMock).toHaveBeenCalledWith(
      new URL(`https://api.example.test/v1/private/chat/${encodeURIComponent(SESSION)}/history`),
      expect.anything(),
    );
  });

  it("never forwards the visitor's query string", async () => {
    const { fetchMock } = await call("POST", "chat/stream", "/api/private/chat/stream?debug=1&limit=9999");
    expect(String(fetchMock.mock.calls[0]?.[0])).toBe("https://api.example.test/v1/private/chat/stream");
  });
});

describe("Visitor identity for the API's rate limits", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    process.env.LUNARBIT_API_URL = "https://api.example.test";
    delete process.env.LUNARBIT_PROXY_SECRET;
  });

  const forward = async (headers: Record<string, string>) => {
    const response = responseDouble();
    const fetchMock = vi.fn().mockResolvedValue(new Response("{}", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await createPublicProxy("public")(
      { method: "GET", query: { path: "snapshot" }, headers } as never,
      response as never,
    );
    return (fetchMock.mock.calls[0]?.[1] as RequestInit).headers as Record<string, string>;
  };

  it("names the visitor to the API, signed with the shared proxy secret", async () => {
    process.env.LUNARBIT_PROXY_SECRET = "proxy-secret-proxy-secret-proxy-se";
    const sent = await forward({ "x-real-ip": "203.0.113.9", "x-forwarded-for": "198.51.100.7, 10.0.0.1" });
    expect(sent["X-Lunarbit-Client-IP"]).toBe("203.0.113.9");
    expect(sent["X-Lunarbit-Proxy-Secret"]).toBe("proxy-secret-proxy-secret-proxy-se");
  });

  it("falls back to the first forwarded address and drops anything that is not an address", async () => {
    process.env.LUNARBIT_PROXY_SECRET = "proxy-secret-proxy-secret-proxy-se";
    expect((await forward({ "x-forwarded-for": "198.51.100.7, 10.0.0.1" }))["X-Lunarbit-Client-IP"]).toBe(
      "198.51.100.7",
    );
    expect((await forward({ "x-real-ip": "evil\r\nX-Injected: 1" }))["X-Lunarbit-Client-IP"]).toBeUndefined();
  });

  it("sends no identity headers without a configured secret", async () => {
    const sent = await forward({ "x-real-ip": "203.0.113.9" });
    expect(sent["X-Lunarbit-Client-IP"]).toBeUndefined();
    expect(sent["X-Lunarbit-Proxy-Secret"]).toBeUndefined();
  });
});

describe("Vercel public API proxies", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    process.env.LUNARBIT_API_URL = "https://api.example.test";
  });

  it("forwards the public snapshot without private credentials", async () => {
    const response = responseDouble();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response('{"mode":"neo4j_navigation_projection"}', {
          status: 200,
          headers: { "content-type": "application/json" },
        }),
      ),
    );

    await createPublicProxy("public")(
      { method: "GET", query: { path: "snapshot" }, headers: {} } as never,
      response as never,
    );

    expect(fetch).toHaveBeenCalledWith(
      new URL("https://api.example.test/v1/public/snapshot"),
      expect.objectContaining({
        method: "GET",
        headers: { Accept: "application/json" },
      }),
    );
    expect(response.status).toHaveBeenCalledWith(200);
  });

  it("forwards query plans without an authorization header", async () => {
    const response = responseDouble();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response('{"intent":"financial_aggregation"}', {
          status: 200,
          headers: { "content-type": "application/json" },
        }),
      ),
    );

    await createPublicProxy("query")(
      {
        method: "POST",
        query: { path: "plan" },
        body: { question: "How much did I spend?" },
        headers: { accept: "application/json" },
      } as never,
      response as never,
    );

    expect(fetch).toHaveBeenCalledWith(
      new URL("https://api.example.test/v1/query/plan"),
      expect.objectContaining({
        method: "POST",
        body: '{"question":"How much did I spend?"}',
        headers: expect.not.objectContaining({ Authorization: expect.anything() }),
      }),
    );
  });

  it("never forwards the visitor's query string", async () => {
    const response = responseDouble();
    const fetchMock = vi.fn().mockResolvedValue(new Response("{}", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await createPublicProxy("public")(
      { method: "GET", query: { path: "snapshot" }, headers: {}, url: "/api/public/snapshot?limit=999999" } as never,
      response as never,
    );
    expect(String(fetchMock.mock.calls[0]?.[0])).toBe("https://api.example.test/v1/public/snapshot");
  });

  it("rejects an unlisted public route before contacting the upstream API", async () => {
    const response = responseDouble();
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    await createPublicProxy("public")(
      { method: "GET", query: { path: "future-admin" }, headers: {} } as never,
      response as never,
    );

    expect(response.status).toHaveBeenCalledWith(400);
    expect(response.json).toHaveBeenCalledWith({ error: "invalid public API path" });
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
