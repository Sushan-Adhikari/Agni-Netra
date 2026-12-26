"""Turns the training part of D-Fire (17,221 pictures) into a folder that YOLO can train on.

    python tools/prepare_training.py data/dfire

D-Fire has many nearly identical pictures from the same camera, numbered one after the other. One tenth is kept back for
validation in blocks of 100 numbers, not picture by picture, so that neighbours do not end up on both sides.
"""
import concurrent.futures
import hashlib
import io
import json
import pathlib
import sys
import urllib.request

import pyarrow.parquet as pq
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = "https://huggingface.co/datasets/badsaarow/d-fire/resolve/{revision}/data/train-{n:05d}-of-00009.parquet"
OURS = {"0": "1", "1": "0"}  # D-Fire: 0 smoke, 1 fire. Ours: 0 fire, 1 smoke


def side(stem):
    return "val" if int(hashlib.sha256(stem[:-2].encode()).hexdigest(), 16) % 10 == 0 else "train"


def relabel(text):
    lines = [line.split() for line in text.splitlines() if line.strip()]
    return "".join(" ".join([OURS[kind], *box]) + "\n" for kind, *box in lines)


def piece(n, out, revision):
    path, mark = out / f"train-{n}.parquet", out / f"train-{n}.done"
    if mark.exists():
        return
    urllib.request.urlretrieve(SOURCE.format(revision=revision, n=n), path)
    count = 0
    for batch in pq.ParquetFile(path).iter_batches(32):
        for row in batch.to_pylist():
            stem = pathlib.Path(row["filename"]).stem
            picture = Image.open(io.BytesIO(row["image"]["bytes"])).convert("RGB")
            picture.thumbnail((640, 640), Image.BILINEAR)
            picture.save(out / "images" / side(stem) / f"{stem}.jpg", quality=92)
            (out / "labels" / side(stem) / f"{stem}.txt").write_text(relabel(row["label"]))
            count += 1
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    path.unlink()
    mark.write_text(digest)
    print(f"piece {n}: {count} pictures, {digest}", flush=True)


def main():
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "data/dfire")
    for kind in ("images", "labels"):
        for part in ("train", "val"):
            (out / kind / part).mkdir(parents=True, exist_ok=True)
    revision = json.loads((ROOT / "evaluation/data.json").read_text())["revision"]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda n: piece(n, out, revision), range(9)))
    (out / "data.yaml").write_text(f"path: {out.resolve()}\ntrain: images/train\nval: images/val\nnames: {{0: Fire, 1: Smoke}}\n")
    print({part: len(list((out / "images" / part).iterdir())) for part in ("train", "val")})


if __name__ == "__main__":
    main()
