import { describe, expect, it } from "vitest";
import { THEMES } from "./graph";
import { sceneColours } from "./scene";

const level = (table: Uint8ClampedArray, at: number) => [...table.slice(at * 4, at * 4 + 4)];
const light = ([r = 0, g = 0, b = 0]: number[]) => r * 0.299 + g * 0.587 + b * 0.114;

describe("sceneColours", () => {
  it("leaves the darkest parts of a picture clear and the brightest solid, in every theme", () => {
    for (const { name, palette } of THEMES) {
      const table = sceneColours(palette);
      expect(level(table, 0)[3], name).toBe(0);
      expect(level(table, 255)[3], name).toBe(255);
    }
  });

  it("shines on a dark theme and inks on a light one", () => {
    const of = (id: string) => sceneColours(THEMES.find((theme) => theme.id === id)!.palette);
    expect(light(level(of("event-horizon"), 255))).toBeGreaterThan(light(level(of("event-horizon"), 60)));
    expect(light(level(of("ivory-ledger"), 255))).toBeLessThan(light(level(of("ivory-ledger"), 60)));
  });
});
