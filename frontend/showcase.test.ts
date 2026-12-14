import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { showcaseAnswerKey } from "./showcase";

// The same table tests/test_showcase_parity.py checks against the API's own rule.
const cases = JSON.parse(
  readFileSync(new URL("../tests/fixtures/showcase_questions.json", import.meta.url), "utf8"),
) as { question: string; key: string | null }[];

describe("static showcase matching", () => {
  it.each(cases)("matches the API for %j", ({ question, key }) => {
    expect(showcaseAnswerKey(question)).toBe(key);
  });
});
