import { existsSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

type Rules = Record<string, Record<string, string>>;

/** Netlify's _headers: a path line, then indented "Name: value" lines for that path. */
function netlifyRules(text: string): Rules {
  const rules: Rules = {};
  let path = "";
  for (const line of text.split("\n")) {
    if (!line.trim() || line.trim().startsWith("#")) continue;
    if (!/^\s/.test(line)) {
      path = line.trim();
      rules[path] = {};
      continue;
    }
    const at = line.indexOf(":");
    rules[path]![line.slice(0, at).trim()] = line.slice(at + 1).trim();
  }
  return rules;
}

function vercelRules(): Rules {
  const config = JSON.parse(readFileSync(new URL("./vercel.json", import.meta.url), "utf8")) as {
    headers: { source: string; headers: { key: string; value: string }[] }[];
  };
  return Object.fromEntries(
    config.headers.map((entry) => [
      entry.source.replace("(.*)", "*"),
      Object.fromEntries(entry.headers.map((header) => [header.key, header.value])),
    ]),
  );
}

describe("Netlify static security policy", () => {
  const file = new URL("./public/_headers", import.meta.url);

  it("ships in the build output, where Netlify reads it", () => {
    expect(existsSync(file)).toBe(true);
  });

  it("sends exactly the headers the Vercel policy sends, path for path", () => {
    expect(netlifyRules(readFileSync(file, "utf8"))).toEqual(vercelRules());
  });
});
