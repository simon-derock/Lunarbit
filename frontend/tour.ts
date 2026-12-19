// The cards' intro: on the first load they turn their own pages, one card at a time, and come to
// rest where they began. Anything the reader does ends it.
export const TOUR_STEP_MS = 2600;

/** The open page of every card, step by step, from each card's first page round to it again. */
export function tourSteps(cards: readonly (readonly string[])[]): string[][] {
  let open = cards.map((pages) => pages[0]!);
  const steps = [open];
  const rounds = Math.max(0, ...cards.map((pages) => pages.length));
  for (let round = 1; round <= rounds; round += 1) {
    cards.forEach((pages, card) => {
      if (pages.length < 2 || round > pages.length) return;
      open = open.map((page, at) => (at === card ? pages[round % pages.length]! : page));
      steps.push(open);
    });
  }
  return steps;
}
