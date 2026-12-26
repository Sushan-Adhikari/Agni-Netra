import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { SIZE, boxes, fit, planes } from '../web/detect.js';

/** Model output with these guesses: [centre x, centre y, width, height, fire, smoke] in the 640 square. */
const output = guesses => { const n = guesses.length, o = new Float32Array(6 * n); guesses.forEach((g, i) => g.forEach((v, k) => { o[k * n + i] = v; })); return o; };
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-5, `${a} is not ${b}`);

test('a picture is scaled to fit and centred', () => {
  assert.deepEqual(fit(1280, 720), { w: 640, h: 360, x: 0, y: 140 });
  assert.deepEqual(fit(300, 600), { w: 320, h: 640, x: 160, y: 0 });
});
test('boxes come back as parts of the original picture', () => {
  const [b] = boxes(output([[320, 320, 320, 180, 0.9, 0]]), fit(1280, 720));
  assert.equal(b.kind, 'Fire');
  near(b.x, 0.25); near(b.y, 0.25); near(b.w, 0.5); near(b.h, 0.5);
});
test('of guesses that overlap the surest stays, but fire and smoke can overlap', () => {
  const found = boxes(output([[300, 300, 100, 100, 0.6, 0], [305, 300, 100, 100, 0.8, 0], [300, 300, 100, 100, 0, 0.7], [500, 500, 50, 50, 0.3, 0], [100, 100, 50, 50, 0.01, 0]]), fit(640, 640));
  assert.deepEqual(found.map(b => [b.kind, Math.round(b.score * 10)]), [['Fire', 8], ['Smoke', 7], ['Fire', 3]]);
});
test('a box that runs into the grey edge is cut off at the picture', () => {
  const [b] = boxes(output([[320, 140, 640, 100, 0, 0.5]]), fit(1280, 720));
  near(b.y, 0); near(b.x + b.w, 1);
});
test('colours are separated and scaled', () => {
  const p = new Uint8ClampedArray(SIZE * SIZE * 4); p.set([255, 51, 0, 255]);
  const out = planes(p), n = SIZE * SIZE;
  assert.equal(out.length, 3 * n); near(out[0], 1); near(out[n], 0.2); near(out[2 * n], 0);
});
test('every example has its photo and its source', () => {
  for (const e of JSON.parse(readFileSync('web/examples.json'))) { assert.ok(readFileSync(`web/photos/${e.name}.jpg`).length > 1e4); assert.match(e.page, /^https:\/\/commons\.wikimedia\.org\//); assert.match(e.licence, /^(Public domain|CC0)$/); }
});
