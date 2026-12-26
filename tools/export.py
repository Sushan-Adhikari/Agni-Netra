"""Makes what the web page needs from finalmodel.pt and the evaluation:
web/model.onnx (weights as 8-bit integers, 26 MB instead of 104), web/examples.json and web/scores.json."""
import json
import pathlib
import shutil
import sys

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


def shrink(source, target):
    """One scale per output channel. The weights become ordinary floats again when the model is loaded."""
    model = onnx.load(source)
    graph = model.graph
    weights = {n.input[1] for n in graph.node if n.op_type == "Conv"}
    keep, first = [], []
    for w in graph.initializer:
        a = numpy_helper.to_array(w)
        if w.name not in weights or a.size < 1024:
            keep.append(w)
            continue
        scale = np.abs(a).reshape(len(a), -1).max(1)
        scale = (np.where(scale == 0, 1, scale) / 127).astype(np.float32).reshape(-1, *[1] * (a.ndim - 1))
        keep += [numpy_helper.from_array(np.round(a / scale).astype(np.int8), w.name + "_q"), numpy_helper.from_array(scale, w.name + "_s")]
        first += [helper.make_node("Cast", [w.name + "_q"], [w.name + "_f"], to=TensorProto.FLOAT), helper.make_node("Mul", [w.name + "_f", w.name + "_s"], [w.name])]
    nodes = first + list(graph.node)
    del graph.initializer[:], graph.node[:]
    graph.initializer.extend(keep)
    graph.node.extend(nodes)
    onnx.checker.check_model(model)
    onnx.save(model, target)


def examples():
    """The example photos with what the original model finds in them, so that they show at once."""
    from ultralytics import YOLO
    credits, model, out = json.loads((WEB / "photos/credits.json").read_text()), YOLO(ROOT / "finalmodel.pt"), []
    for name, about in credits.items():
        r = model.predict(WEB / f"photos/{name}.jpg", conf=0.05, iou=0.5, device="cpu", verbose=False)[0]
        out.append({"name": name, **about, "boxes": [{"kind": model.names[int(c)], "score": round(float(s), 3), "x": round(float(b[0]), 4), "y": round(float(b[1]), 4), "w": round(float(b[2] - b[0]), 4), "h": round(float(b[3] - b[1]), 4)} for c, s, b in zip(r.boxes.cls, r.boxes.conf, r.boxes.xyxyn)]})
    (WEB / "examples.json").write_text(json.dumps(out, indent=1) + "\n")


def scores():
    """For every setting of the slider: how many images with and without fire or smoke would raise the alarm."""
    images = json.loads((ROOT / "evaluation/per_image.json").read_text())
    real = np.array([i["Fire"][0] or i["Smoke"][0] for i in images])
    sure = np.array([max(i["Fire"][1], i["Smoke"][1]) for i in images])
    curve = {t: [round(float((sure[real] >= t / 100).mean()), 4), round(float((sure[~real] >= t / 100).mean()), 4)] for t in range(5, 96, 5)}
    (WEB / "scores.json").write_text(json.dumps({"with": int(real.sum()), "without": int((~real).sum()), "curve": curve}) + "\n")


if __name__ == "__main__":
    if "--model" in sys.argv:
        from ultralytics import YOLO
        made = YOLO(ROOT / "finalmodel.pt").export(format="onnx", imgsz=640, opset=17, simplify=True)
        shrink(made, WEB / "model.onnx")
        pathlib.Path(made).unlink()
    examples()
    scores()
