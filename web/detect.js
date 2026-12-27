// What happens before and after the model: fitting a picture into a square, and picking the boxes.
export const SIZE = 640, NAMES = ['Fire', 'Smoke'];

/** Where a picture goes in the square the model expects: scaled to fit, centred, grey around it. */
export function fit(width, height) {
  const scale = SIZE / Math.max(width, height), w = Math.round(width * scale), h = Math.round(height * scale);
  return { w, h, x: Math.floor((SIZE - w) / 2), y: Math.floor((SIZE - h) / 2) };
}

/** RGBA pixels to the model's input: red, green and blue one after the other, from 0 to 1. */
export function planes(pixels) {
  const n = SIZE * SIZE, out = new Float32Array(3 * n);
  for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) out[c * n + i] = pixels[4 * i + c] / 255;
  return out;
}

/** How much two boxes cover the same place: the shared area divided by the area of both together. */
export const overlap = (a, b) => {
  const w = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x), h = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
  if (w <= 0 || h <= 0) return 0;
  return w * h / (a.w * a.h + b.w * b.h - w * h);
};

/** The model's 8,400 guesses to boxes, as fractions of the picture. Of guesses that overlap a lot, the surest is kept. */
export function boxes(output, place, { least = 0.05, same = 0.5 } = {}) {
  const n = output.length / 6, found = [];
  for (let i = 0; i < n; i++) for (let kind = 0; kind < 2; kind++) {
    const score = output[(4 + kind) * n + i];
    if (score < least) continue;
    const [cx, cy, w, h] = [0, 1, 2, 3].map(k => output[k * n + i]);
    const cut = v => Math.min(1, Math.max(0, v));
    const x = cut((cx - w / 2 - place.x) / place.w), y = cut((cy - h / 2 - place.y) / place.h);
    found.push({ kind: NAMES[kind], score, x, y, w: cut((cx + w / 2 - place.x) / place.w) - x, h: cut((cy + h / 2 - place.y) / place.h) - y });
  }
  return surest(found, same);
}

/** Goes from the surest guess to the least sure one, and drops every guess that covers nearly the same place as a surer one. */
export function surest(found, same) {
  const kept = [];
  for (const b of [...found].sort((a, b) => b.score - a.score)) if (!kept.some(k => k.kind === b.kind && overlap(k, b) > same)) kept.push(b);
  return kept;
}
