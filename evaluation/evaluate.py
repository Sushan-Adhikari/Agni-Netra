"""Measures the trained model on the test part of D-Fire, a public dataset put together by other people.

    python evaluation/evaluate.py            # downloads 600 MB, then takes about ten minutes on a laptop

D-Fire: P. V. A. B. de Venancio, A. C. Lisboa, A. V. Barbosa, Neural Computing and Applications, 2022.
"""
import argparse
import hashlib
import io
import json
import pathlib
import time
import urllib.request

import numpy as np
import pyarrow.parquet as pq
import torch
from PIL import Image
from ultralytics import YOLO

HERE = pathlib.Path(__file__).parent
SOURCE = "https://huggingface.co/datasets/badsaarow/d-fire/resolve/{revision}/data/test-{n:05d}-of-00003.parquet"
OURS = {"Fire": 0, "Smoke": 1}
DFIRE = {0: OURS["Smoke"], 1: OURS["Fire"]}  # D-Fire numbers them the other way round


def overlap(a, b):
    """Intersection over union of every box in a with every box in b (x1, y1, x2, y2)."""
    low, high = np.maximum(a[:, None, :2], b[None, :, :2]), np.minimum(a[:, None, 2:], b[None, :, 2:])
    inner = np.clip(high - low, 0, None).prod(2)
    area = lambda x: (x[:, 2:] - x[:, :2]).prod(1)
    return inner / np.maximum(area(a)[:, None] + area(b)[None] - inner, 1e-9)


def average_precision(found, total):
    """found: (score, correct) for every detection. Area under the precision envelope, over all points."""
    if not total or not len(found):
        return 0.0
    found = found[np.argsort(-found[:, 0], kind="stable")]
    right = np.cumsum(found[:, 1])
    recall, precision = right / total, right / np.arange(1, len(found) + 1)
    precision = np.maximum.accumulate(precision[::-1])[::-1]
    return float(np.sum(np.diff(np.concatenate([[0], recall])) * precision))


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--model", default=HERE.parent / "finalmodel.pt")
    args.add_argument("--name", default="", help="added to the names of the result files, such as -2026")
    args.add_argument("--data", type=pathlib.Path, default=HERE / "data")
    args.add_argument("--limit", type=int, default=0, help="images per file, for a quick look")
    args = args.parse_args()
    pinned = json.loads((HERE / "data.json").read_text())
    args.data.mkdir(parents=True, exist_ok=True)
    model = YOLO(args.model)
    device = "mps" if torch.backends.mps.is_available() else 0 if torch.cuda.is_available() else "cpu"
    found, totals, images, start = {0: [], 1: []}, {0: 0, 1: 0}, [], time.time()
    for n in range(3):
        path = args.data / f"test-{n}.parquet"
        if not path.exists():
            urllib.request.urlretrieve(SOURCE.format(revision=pinned["revision"], n=n), path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if pinned["sha256"][n] and digest != pinned["sha256"][n]:
            raise SystemExit(f"{path} is not the expected file: {digest}")
        print(path.name, digest, flush=True)
        table, done = pq.ParquetFile(path), 0
        for batch in table.iter_batches(16):
            rows = batch.to_pylist()[: args.limit - done if args.limit else None]
            if not rows:
                break
            done += len(rows)
            pictures = [Image.open(io.BytesIO(r["image"]["bytes"])).convert("RGB") for r in rows]
            for row, picture, result in zip(rows, pictures, model.predict(pictures, imgsz=640, conf=0.001, iou=0.7, device=device, verbose=False)):
                w, h = picture.size
                truth = np.array([[float(x) for x in line.split()] for line in row["label"].splitlines() if line.strip()]).reshape(-1, 5)
                kinds = np.array([DFIRE[int(k)] for k in truth[:, 0]], int)
                boxes = np.stack([(truth[:, 1] - truth[:, 3] / 2) * w, (truth[:, 2] - truth[:, 4] / 2) * h, (truth[:, 1] + truth[:, 3] / 2) * w, (truth[:, 2] + truth[:, 4] / 2) * h], 1)
                seen, scores, classes = (x.cpu().numpy() for x in (result.boxes.xyxy, result.boxes.conf, result.boxes.cls))
                summary = {"file": row["filename"]}
                for name, c in OURS.items():
                    real, mine = boxes[kinds == c], np.flatnonzero(classes == c)
                    totals[c] += len(real)
                    taken, match = set(), overlap(seen[mine], real) if len(real) else None
                    for k, i in enumerate(mine):  # best score first; each real box can be found once
                        best = max((j for j in range(len(real)) if j not in taken), key=lambda j: match[k, j], default=None)
                        right = best is not None and match[k, best] >= 0.5
                        if right:
                            taken.add(best)
                        found[c].append((float(scores[i]), right))
                    summary[name] = [bool(len(real)), round(float(scores[mine].max(initial=0)), 4)]
                images.append(summary)
        print(f"{len(images)} images, {time.time() - start:.0f} s", flush=True)

    results = {"images": len(images), "average precision at 0.5 overlap": {name: round(average_precision(np.array(found[c]), totals[c]), 3) for name, c in OURS.items()}, "boxes": {name: totals[c] for name, c in OURS.items()}, "alarm per image": {}}
    for limit in (0.25, 0.5, 0.65):
        actual = np.array([i["Fire"][0] or i["Smoke"][0] for i in images])
        alarm = np.array([max(i["Fire"][1], i["Smoke"][1]) >= limit for i in images])
        flames = np.array([i["Fire"][0] for i in images])
        results["alarm per image"][str(limit)] = {"fires and smoke noticed": round(float(alarm[actual].mean()), 3), "images with flames noticed": round(float(alarm[flames].mean()), 3), "false alarms on images without either": round(float(alarm[~actual].mean()), 3)}
    results["images with fire or smoke"] = int(actual.sum())
    print(json.dumps(results, indent=1))
    if not args.limit:
        (HERE / f"results{args.name}.json").write_text(json.dumps(results, indent=1) + "\n")
        (HERE / f"per_image{args.name}.json").write_text("[\n" + ",\n".join(json.dumps(i) for i in images) + "\n]\n")


if __name__ == "__main__":
    main()
