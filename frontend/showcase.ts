/**
 * Which reviewed showcase answer a public question gets, for the static site, which has no API.
 *
 * It mirrors `_showcase_answer_key` in `src/lunarbit/api.py`; both are held to
 * `tests/fixtures/showcase_questions.json`. Everything else abstains, and the question never
 * leaves the browser. Python's casefold also folds a few ligatures that `toLowerCase` keeps;
 * such a question abstains here, which is the safe side.
 */
export type ShowcaseAnswerKey = "fee-offset" | "price-history";

export function showcaseAnswerKey(question: string): ShowcaseAnswerKey | null {
  const normalized = question.toLowerCase();
  const hasAny = (terms: readonly string[]) => terms.some((term) => normalized.includes(term));
  if (hasAny(["discount", "promotion"]) && hasAny(["fee", "delivery"])) return "fee-offset";
  if (
    hasAny(["price", "cost", "amount"]) &&
    hasAny(["change", "history", "historic", "year", "period", "comparable"])
  ) {
    return "price-history";
  }
  return null;
}
