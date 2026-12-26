"""Trains a new model on D-Fire. Meant for a computer with a real graphics card; tools/train.ipynb runs it on Google Colab.

    python tools/train.py --data data/dfire --runs runs

The best epoch is picked on the validation pictures. The test part of D-Fire is only used afterwards, by evaluation/evaluate.py.
"""
import argparse
import pathlib

import torch
from ultralytics import YOLO

if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--data", type=pathlib.Path, default="data/dfire")
    args.add_argument("--runs", type=pathlib.Path, default="runs")
    args.add_argument("--start", default="yolov8s.pt", help="pretrained weights to start from")
    args.add_argument("--epochs", type=int, default=80)
    args.add_argument("--size", type=int, default=640)
    args.add_argument("--batch", type=int, default=64)
    args.add_argument("--device", default="0" if torch.cuda.is_available() else "cpu")
    args = args.parse_args()
    last = args.runs.resolve() / "dfire/weights/last.pt"
    try:
        unfinished = last.exists() and torch.load(last, map_location="cpu", weights_only=False)["epoch"] >= 0
    except Exception:
        unfinished = False
    if unfinished:
        print("Continuing the run that was interrupted")
        YOLO(last).train(resume=True)
    else:
        YOLO(args.start).train(data=str((args.data / "data.yaml").resolve()), epochs=args.epochs, patience=15, imgsz=args.size, batch=args.batch, device=args.device, workers=8, seed=0, project=str(args.runs.resolve()), name="dfire", exist_ok=True)
