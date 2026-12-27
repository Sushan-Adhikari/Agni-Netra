import { surest } from './detect.js';

const $ = id => document.getElementById(id), percent = x => `${Math.round(x * 100)}%`;
const [{ photo, guesses, learning }, { curve }, examples] = await Promise.all(['how.json', 'scores.json', 'examples.json'].map(async f => (await fetch(f)).json()));
const about = examples.find(e => e.name === photo);
Object.assign($('credit'), { textContent: `${about.by}, ${about.licence}`, href: about.page });

/* many guesses, one fire */
$('guesses').append(...guesses.map(g => { const i = document.createElement('i'); i.title = `${g.kind}, ${percent(g.score)} sure`; for (const [k, v] of [['left', g.x], ['top', g.y], ['width', g.w], ['height', g.h]]) i.style[k] = `${v * 100}%`; return i; }));
function thin() {
  const same = $('same').value / 100, kept = surest(guesses, same);
  $('same-out').textContent = percent(same);
  [...$('guesses').children].forEach((b, i) => { b.className = kept.includes(guesses[i]) ? guesses[i].kind : 'gone'; });
  $('same-say').textContent = kept.length === guesses.length ? `All ${guesses.length} guesses are kept. Move the slider to the left.` : `${kept.length} of ${guesses.length} ${kept.length === 1 ? 'is' : 'are'} kept.`;
}
$('same').oninput = thin;
thin();

/* the trade between missed fires and false alarms */
const line = points => points.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('');
const limits = Object.keys(curve).map(Number), x = v => 44 + (v - 5) / 90 * 380, y = v => 290 - v * 270;
$('curve').innerHTML = [0, 0.25, 0.5, 0.75, 1].map(v => `<path class="grid" d="M44 ${y(v)}H424"/><text class="right" x="38" y="${y(v) + 5}">${v * 100}%</text>`).join('')
  + [5, 25, 50, 75, 95].map(v => `<text x="${x(v)}" y="312">${v}%</text>`).join('')
  + `<path class="fires" d="${line(limits.map(l => [x(l), y(curve[l][0])]))}"/><path class="wolf" d="${line(limits.map(l => [x(l), y(curve[l][1])]))}"/><text class="left b" x="74" y="44">Fires noticed</text><text class="left b" x="52" y="266">False alarms</text><path class="now" id="now"/><circle class="fires-dot" id="a" r="7"/><circle class="wolf-dot" id="b" r="7"/>`;
function trade() {
  const l = +$('limit').value, [found, wrong] = curve[l];
  $('limit-out').textContent = `${l}%`;
  $('now').setAttribute('d', `M${x(l)} 20V290`);
  for (const [id, v] of [['a', found], ['b', wrong]]) { $(id).setAttribute('cx', x(l)); $(id).setAttribute('cy', y(v)); }
  const share = v => `${(v * 100).toFixed(v < 0.1 ? 1 : 0)}%`;
  $('trade').textContent = `It notices ${share(found)} of the photos with fire or smoke, and gives a false alarm on ${share(wrong)} of the others.${l === 65 ? ' This was our choice in 2024.' : ''}`;
}
$('limit').oninput = trade;
trade();

/* learning */
const lx = i => 44 + i / 24 * 370, ly = v => 262 - (v - 0.5) / 0.5 * 245;
$('learning').innerHTML = [0.5, 0.6, 0.7, 0.8, 0.9, 1].map(v => `<path class="grid" style="stroke-width:1" d="M44 ${ly(v)}H424"/><text class="right" x="38" y="${ly(v) + 5}">${v.toFixed(1)}</text>`).join('')
  + `<path d="${line(learning.map((v, i) => [lx(i), ly(v)]))}"/>` + learning.map((v, i) => `<circle cx="${lx(i)}" cy="${ly(v)}" r="4.5"><title>Round ${i + 1}: ${v.toFixed(3)}</title></circle>`).join('')
  + [1, 5, 10, 15, 20, 25].map(n => `<text x="${lx(n - 1)}" y="286">${n}</text>`).join('') + `<text class="b" x="${lx(23) - 10}" y="${ly(0.875) - 14}">0.875</text>`;
