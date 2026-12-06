import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

describe("Vercel static security policy", () => {
  it("declares browser hardening headers without routing overrides", () => {
    const config = JSON.parse(readFileSync(new URL("./vercel.json", import.meta.url), "utf8")) as {
      headers?: Array<{ headers?: Array<{ key?: string }> }>;
      rewrites?: unknown;
    };
    const keys = config.headers?.flatMap((entry) => entry.headers?.map((header) => header.key) ?? []) ?? [];

    expect(keys).toEqual(
      expect.arrayContaining([
        "Content-Security-Policy",
        "Permissions-Policy",
        "Referrer-Policy",
        "X-Content-Type-Options",
        "X-Frame-Options",
      ]),
    );
    expect(config.rewrites).toBeUndefined();
  });

  it("keeps the site on HTTPS, in its own window, and talking only to itself", () => {
    const config = JSON.parse(readFileSync(new URL("./vercel.json", import.meta.url), "utf8")) as {
      headers: Array<{ source: string; headers: Array<{ key: string; value: string }> }>;
    };
    const site = config.headers.find((entry) => entry.source === "/(.*)")!;
    const header = (key: string) => site.headers.find((item) => item.key === key)?.value ?? "";
    expect(header("Strict-Transport-Security")).toMatch(/max-age=(\d{8,})/);
    expect(header("Cross-Origin-Opener-Policy")).toBe("same-origin");
    expect(header("Cross-Origin-Resource-Policy")).toBe("same-origin");
    const csp = Object.fromEntries(
      header("Content-Security-Policy")
        .split(";")
        .map((rule) => rule.trim().split(/\s+/))
        .map(([name, ...values]) => [name, values.join(" ")]),
    );
    // a wildcard here would let injected script post data anywhere
    expect(csp["connect-src"]).toBe("'self'");
    expect(csp["worker-src"]).toBe("'self'");
    expect(csp["form-action"]).toBe("'none'");
    expect(csp["script-src"]).toBe("'self'");
  });

  it("caches fingerprinted assets for a year and builds the site explicitly", () => {
    const config = JSON.parse(readFileSync(new URL("./vercel.json", import.meta.url), "utf8")) as {
      framework?: string;
      installCommand?: string;
      buildCommand?: string;
      outputDirectory?: string;
      headers: Array<{ source: string; headers: Array<{ key: string; value: string }> }>;
    };
    const assets = config.headers.find((entry) => entry.source === "/assets/(.*)");
    expect(assets?.headers.find((item) => item.key === "Cache-Control")?.value).toBe(
      "public, max-age=31536000, immutable",
    );
    expect(config.framework).toBe("vite");
    expect(config.installCommand).toBe("npm ci");
    expect(config.buildCommand).toBe("npm run build");
    expect(config.outputDirectory).toBe("dist");
    const pkg = JSON.parse(readFileSync(new URL("./package.json", import.meta.url), "utf8")) as {
      engines?: { node?: string };
    };
    expect(pkg.engines?.node).toBe("22.x");
  });

  it("publishes no source maps", async () => {
    const { default: config } = await import("./vite.config");
    const resolved = typeof config === "function" ? config({ mode: "production", command: "build" }) : config;
    expect((await resolved).build?.sourcemap ?? false).toBe(false);
  });

  it("ships same-origin public, query, and private proxy handlers", () => {
    const routes = [
      ["./api/private/[...path].ts", "Authorization"],
      ["./api/public/[...path].ts", "createPublicProxy"],
      ["./api/query/[...path].ts", "createPublicProxy"],
    ] as const;
    for (const [route, marker] of routes) {
      expect(readFileSync(new URL(route, import.meta.url), "utf8")).toContain(marker);
    }
  });
});
