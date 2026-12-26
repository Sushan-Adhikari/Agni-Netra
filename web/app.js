const $ = id => document.getElementById(id);
const [examples, scores] = await Promise.all(['examples.json', 'scores.json'].map(async f => (await fetch(f)).json()));
let now = null, worker = null, stream = null, asked = 0;
const waiting = new Map(), percent = x => `${Math.round(x * 100)}%`, limit = () => $('limit').value / 100;

/* ---- showing ---- */

function draw() {
  const { boxes, about, width, height, time, where, error } = now, box = $('frame'), scale = Math.min(box.clientWidth / width, box.clientHeight / height) || 0;
  Object.assign($('marks').style, { width: `${width * scale}px`, height: `${height * scale}px` });
  // boxes that are nearly sure enough are shown dashed
  $('marks').replaceChildren(...(boxes ?? []).filter(b => b.score >= Math.min(limit(), 0.25)).sort((a, b) => a.score - b.score).map(b => {
    const mark = document.createElement('div'), text = document.createElement('span');
    mark.className = `mark ${b.kind}${b.score < limit() ? ' low' : ''}${b.y * height * scale < 28 ? ' top' : ''}`;
    for (const [k, v] of [['left', b.x], ['top', b.y], ['width', b.w], ['height', b.h]]) mark.style[k] = `${v * 100}%`;
    text.textContent = `${b.kind} ${percent(b.score)}`; mark.append(text);
    return mark;
  }));
  const best = boxes?.reduce((a, b) => (b.score > (a?.score ?? 0) ? b : a), null), sent = best && best.score >= limit();
  $('verdict').textContent = error ? 'That did not work' : !boxes ? 'Looking' : sent ? `${best.kind}: a message is sent` : 'No message';
  $('detail').textContent = error ? error : !boxes ? '' : [
    sent ? `It is ${percent(best.score)} sure.` : best && best.score >= 0.1 ? `It thinks there may be ${best.kind.toLowerCase()}, but is only ${percent(best.score)} sure.` : 'It sees no fire or smoke.',
    about && about.real && !sent ? 'This is a real fire, so it missed it.' : about && !about.real && sent ? 'There is no fire here, so this is a false alarm.' : '',
    time ? `That took ${time < 950 ? `${Math.round(time / 10) * 10} ms` : `${(time / 1000).toFixed(1)} s`} on your ${where}.` : ''].filter(Boolean).join(' ');
  $('limitText').textContent = percent(limit());
  const [noticed, wrong] = scores.curve[$('limit').value], of10 = x => (x < 0.095 ? `${Math.round(x * 100)} in 100` : `${Math.round(x * 10)} in 10`);
  $('trade').textContent = `On ${(scores.with + scores.without).toLocaleString('en')} photos from a different collection, this setting notices ${of10(noticed)} of those with fire or smoke, and raises a false alarm on ${of10(wrong)} of the others.`;
}
function caption(about) {
  if (!about) return $('caption').replaceChildren();
  const a = Object.assign(document.createElement('a'), { href: about.page, textContent: about.by });
  $('caption').replaceChildren(`${about.label}. Photo by `, a, `, ${about.licence === 'CC0' ? 'CC0' : 'public domain'}`);
}
function press(name) { for (const b of $('strip').children) b.setAttribute('aria-pressed', b.dataset.name === name); }
async function example(e) {
  stop(); press(e.name);
  $('photo').src = `photos/${e.name}.jpg`; $('photo').alt = e.label;
  await $('photo').decode();
  now = { boxes: e.boxes, about: e, width: $('photo').naturalWidth, height: $('photo').naturalHeight };
  caption(e); draw();
}

/* ---- looking at a new picture ---- */

function look(picture) {
  if (!worker) {
    worker = new Worker('worker.js', { type: 'module' });
    worker.onmessage = ({ data }) => {
      if (data.progress !== undefined) { $('progress').hidden = data.progress === 1; $('progress').value = data.progress; $('note').textContent = data.progress < 1 ? `Downloading the model, ${percent(data.progress)}` : 'Your pictures stay on your device.'; return; }
      waiting.get(data.id)?.(data); waiting.delete(data.id);
    };
    worker.onerror = () => { for (const done of waiting.values()) done({ error: 'The detector could not start. Check your connection and try again.' }); waiting.clear(); worker = null; };
  }
  const id = ++asked;
  return new Promise(done => { waiting.set(id, done); worker.postMessage({ id, picture }, [picture]); });
}

$('file').onchange = async () => {
  const file = $('file').files[0];
  $('file').value = '';
  if (!file) return;
  stop(); press(); caption();
  let picture;
  try { picture = await createImageBitmap(file); } catch { now = { ...now, boxes: null, about: null, error: 'This file is not a picture that the browser can open.' }; return draw(); }
  URL.revokeObjectURL($('photo').src);
  $('photo').src = URL.createObjectURL(file); $('photo').alt = 'Your photo';
  const mine = now = { width: picture.width, height: picture.height };
  draw();
  const answer = await look(picture);
  if (now === mine) { now = { ...mine, ...answer }; draw(); }
};

function stop() {
  stream?.getTracks().forEach(t => t.stop());
  stream = null;
  $('video').hidden = true; $('photo').hidden = false; $('camera').textContent = 'Use the camera';
}
$('camera').onclick = async () => {
  if (stream) return example(examples[0]);
  try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } }); }
  catch { now = { ...now, boxes: null, about: null, error: 'The camera is not available. Allow it in the browser, or use a photo.' }; return draw(); }
  const mine = stream, video = $('video');
  press(); caption(); $('photo').hidden = true; video.hidden = false; $('camera').textContent = 'Stop the camera';
  video.srcObject = mine;
  await video.play();
  now = { width: video.videoWidth, height: video.videoHeight };
  draw();
  while (stream === mine) {
    const answer = await look(await createImageBitmap(video));
    if (stream !== mine) return;
    now = { width: video.videoWidth, height: video.videoHeight, ...answer };
    draw();
    if (answer.error) return;
    await new Promise(requestAnimationFrame);
  }
};

$('limit').oninput = draw;
addEventListener('resize', () => now && draw());
$('strip').append(...examples.map(e => {
  const b = document.createElement('button'), i = Object.assign(new Image(), { src: `photos/${e.name}.jpg`, alt: e.label });
  b.dataset.name = e.name; b.onclick = () => example(e); b.append(i);
  return b;
}));
example(examples[0]);
