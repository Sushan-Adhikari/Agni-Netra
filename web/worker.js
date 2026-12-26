// Runs the model away from the page, so that the page stays responsive.
import * as ort from 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.23.2/dist/ort.webgpu.min.mjs';
import { SIZE, fit, planes, boxes } from './detect.js';

ort.env.wasm.wasmPaths = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.23.2/dist/';
const canvas = new OffscreenCanvas(SIZE, SIZE), pen = canvas.getContext('2d', { willReadFrequently: true });
let session = null, where = '';

async function load() {
  const reply = await fetch('model.onnx');
  if (!reply.ok) throw new Error('the model could not be downloaded');
  const total = Number(reply.headers.get('content-length')) || 26243343, parts = [], reader = reply.body.getReader();
  for (let got = 0, r; !(r = await reader.read()).done;) { parts.push(r.value); got += r.value.length; postMessage({ progress: Math.min(1, got / total) }); }
  const bytes = new Uint8Array(await new Blob(parts).arrayBuffer());
  postMessage({ progress: 1 });
  try {
    if (!await navigator.gpu?.requestAdapter()) throw new Error('no WebGPU');
    session = await ort.InferenceSession.create(bytes, { executionProviders: ['webgpu'] });
    where = 'graphics card';
  } catch {
    session = await ort.InferenceSession.create(bytes, { executionProviders: ['wasm'] });
    where = 'processor';
  }
}

let loading = null;
onmessage = async ({ data: { id, picture } }) => {
  try {
    await (loading ??= load());
    const place = fit(picture.width, picture.height);
    pen.fillStyle = 'rgb(114,114,114)'; pen.fillRect(0, 0, SIZE, SIZE);
    pen.drawImage(picture, place.x, place.y, place.w, place.h);
    picture.close();
    const input = new ort.Tensor('float32', planes(pen.getImageData(0, 0, SIZE, SIZE).data), [1, 3, SIZE, SIZE]), start = performance.now();
    const result = await session.run({ [session.inputNames[0]]: input }), output = result[session.outputNames[0]];
    postMessage({ id, boxes: boxes(output.data, place), time: performance.now() - start, where });
  } catch (error) {
    loading = session ? loading : null;
    postMessage({ id, error: `The detector could not start. Check your connection and try again. (${error.message})` });
  }
};
