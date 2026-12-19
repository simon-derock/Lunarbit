// The pictures some styles set their nodes into. Each is one brightness channel, so it takes the
// colours of whichever theme is on; it is fetched only when its style is picked or comes next.
import { useEffect, useMemo, useState } from "react";
import { isScene, type Formation, type Palette, type SceneId } from "./graph";
import collider from "./scenes/collider.webp";
import dyson from "./scenes/dyson.webp";
import singularity from "./scenes/singularity.webp";

const FILES: Record<SceneId, string> = { singularity, dyson, collider };
/** Half the picture's width in graph units; scripts/render_scenes.py places the nodes to match. */
export const SCENE_HALF_WIDTH = 640;
/** How long a style change waits for its picture before it goes ahead without it. */
const PATIENCE_MS = 4000;

const pictures = new Map<SceneId, ImageData>();
const loading = new Map<SceneId, Promise<void>>();

async function load(id: SceneId): Promise<void> {
  const image = new Image();
  image.src = FILES[id];
  await image.decode();
  const canvas = document.createElement("canvas");
  canvas.width = image.naturalWidth;
  canvas.height = image.naturalHeight;
  const pen = canvas.getContext("2d", { willReadFrequently: true })!;
  pen.drawImage(image, 0, 0);
  pictures.set(id, pen.getImageData(0, 0, canvas.width, canvas.height));
}

function fetchScene(id: SceneId): Promise<void> {
  let pending = loading.get(id);
  if (!pending) {
    // a failed load is forgotten, so picking the style again retries it
    pending = load(id).catch(() => void loading.delete(id));
    loading.set(id, pending);
  }
  return pending;
}

/** Resolves when a formation is ready to draw: at once unless it needs a picture. */
export function sceneReady(formation: Formation): Promise<void> | null {
  if (!isScene(formation) || pictures.has(formation)) return null;
  return Promise.race([fetchScene(formation), new Promise<void>((done) => setTimeout(done, PATIENCE_MS))]);
}

const channels = (hex: string) => [16, 8, 0].map((shift) => (parseInt(hex.slice(1), 16) >> shift) & 255);
const luminance = (hex: string) => {
  const [r = 0, g = 0, b = 0] = channels(hex);
  return r * 0.299 + g * 0.587 + b * 0.114;
};

/**
 * RGBA for each of the 256 brightness levels: from nothing, through the theme's colours from the
 * one nearest its ground to the one furthest from it.
 */
export function sceneColours(palette: Pick<Palette, "paper" | "chroma">): Uint8ClampedArray {
  const dark = luminance(palette.paper) < 102;
  const ramp = [...palette.chroma].sort((a, b) => (dark ? 1 : -1) * (luminance(a) - luminance(b))).map(channels);
  const table = new Uint8ClampedArray(256 * 4);
  for (let level = 0; level < 256; level += 1) {
    const at = (level / 255) * (ramp.length - 1);
    const from = Math.min(ramp.length - 2, Math.floor(at));
    for (let c = 0; c < 3; c += 1) table[level * 4 + c] = ramp[from]![c]! + (ramp[from + 1]![c]! - ramp[from]![c]!) * (at - from);
    table[level * 4 + 3] = Math.min(255, level * 2.6);
  }
  return table;
}

function tint(picture: ImageData, palette: Palette): HTMLCanvasElement {
  const { width, height, data } = picture;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const pen = canvas.getContext("2d")!;
  const out = pen.createImageData(width, height);
  // one 32-bit write per pixel keeps a theme change under a few frames
  const table = new Uint32Array(sceneColours(palette).buffer);
  const pixels = new Uint32Array(out.data.buffer);
  for (let i = 0; i < pixels.length; i += 1) pixels[i] = table[data[i * 4]!]!;
  pen.putImageData(out, 0, 0);
  return canvas;
}

/** The picture under a formation in the theme's colours; null without one, or until it loads. */
export function useScene(formation: Formation, palette: Palette): HTMLCanvasElement | null {
  const [, arrived] = useState(0);
  const id = isScene(formation) ? formation : null;
  const picture = id ? pictures.get(id) : undefined;
  useEffect(() => {
    if (!id || picture) return;
    let live = true;
    void fetchScene(id).then(() => {
      if (live && pictures.has(id)) arrived((count) => count + 1);
    });
    return () => {
      live = false;
    };
  }, [id, picture]);
  return useMemo(() => (picture ? tint(picture, palette) : null), [picture, palette]);
}
