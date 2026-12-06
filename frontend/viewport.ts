import { useEffect, useState } from "react";

export type ViewportProfile = "phone" | "tablet" | "desktop";

export interface ViewportState {
  profile: ViewportProfile;
  width: number;
  height: number;
  orientation: "portrait" | "landscape";
  coarsePointer: boolean;
  reducedMotion: boolean;
  segmented: boolean;
}

function readViewport(): ViewportState {
  if (typeof window === "undefined") {
    return {
      profile: "desktop",
      width: 1280,
      height: 800,
      orientation: "landscape",
      coarsePointer: false,
      reducedMotion: false,
      segmented: false,
    };
  }

  const visual = window.visualViewport;
  const width = Math.round(visual?.width ?? window.innerWidth);
  const height = Math.round(visual?.height ?? window.innerHeight);
  const coarsePointer = window.matchMedia("(pointer: coarse)").matches;
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const segmented = window.matchMedia("(horizontal-viewport-segments: 2), (vertical-viewport-segments: 2)").matches;
  const shortestSide = Math.min(width, height);
  const profile: ViewportProfile = shortestSide < 600
    ? "phone"
    : width < 900 || (coarsePointer && width < 1200)
      ? "tablet"
      : "desktop";

  return {
    profile,
    width,
    height,
    orientation: width >= height ? "landscape" : "portrait",
    coarsePointer,
    reducedMotion,
    segmented,
  };
}

/**
 * Whether a media query matches, following changes. It reads the layout viewport as CSS does, so
 * a pinch zoom never flips the layout the way the visual viewport's width would.
 */
export function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(() => typeof window !== "undefined" && window.matchMedia(query).matches);

  useEffect(() => {
    const list = window.matchMedia(query);
    const update = () => setMatches(list.matches);
    update();
    list.addEventListener("change", update);
    return () => list.removeEventListener("change", update);
  }, [query]);

  return matches;
}

export function useViewportState(): ViewportState {
  const [state, setState] = useState(readViewport);

  useEffect(() => {
    const visual = window.visualViewport;
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const pointer = window.matchMedia("(pointer: coarse)");
    const segments = window.matchMedia("(horizontal-viewport-segments: 2), (vertical-viewport-segments: 2)");
    const update = () => setState(readViewport());

    window.addEventListener("resize", update, { passive: true });
    window.addEventListener("orientationchange", update, { passive: true });
    visual?.addEventListener("resize", update, { passive: true });
    visual?.addEventListener("scroll", update, { passive: true });
    motion.addEventListener("change", update);
    pointer.addEventListener("change", update);
    segments.addEventListener("change", update);
    return () => {
      window.removeEventListener("resize", update);
      window.removeEventListener("orientationchange", update);
      visual?.removeEventListener("resize", update);
      visual?.removeEventListener("scroll", update);
      motion.removeEventListener("change", update);
      pointer.removeEventListener("change", update);
      segments.removeEventListener("change", update);
    };
  }, []);

  return state;
}

/**
 * Report at most `limit` as the device pixel ratio. The graph library sizes its canvases (the one
 * drawn and its hidden hit map) from window.devicePixelRatio and has no setting for it; past 2x a
 * canvas holds more than twice the pixels of a 2x one, in memory and on every frame, for lines the
 * eye does not tell apart. CSS resolution queries are untouched.
 */
export function capDevicePixelRatio(limit: number): void {
  if (typeof window === "undefined") return;
  const native = Object.getOwnPropertyDescriptor(window, "devicePixelRatio");
  const read = native?.get;
  if (!read || !native.configurable) return;
  Object.defineProperty(window, "devicePixelRatio", {
    configurable: true,
    enumerable: native.enumerable,
    get: () => Math.min(limit, read.call(window) as number),
  });
}
