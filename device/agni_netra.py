"""Watches a camera and asks the ESP32 to send a text message when it sees fire or smoke.

    export ALERT_PHONE=+977XXXXXXXXXX DEVICE_URL=http://192.168.1.50
    python device/agni_netra.py                  # the camera
    python device/agni_netra.py --source clip.mp4 --show
"""
import argparse
import datetime
import os
import pathlib
import urllib.parse
import urllib.request

NAMES = {0: "Fire", 1: "Smoke"}


class Alarm:
    """Decides when to send a message: a sure enough sighting, in a few pictures running, and then quiet for a while."""

    def __init__(self, limit=0.5, frames=3, quiet=60):
        self.limit, self.frames, self.quiet = limit, frames, quiet
        self.running, self.last = 0, None

    def see(self, scores, now):
        self.running = self.running + 1 if max(scores, default=0) >= self.limit else 0
        if self.running < self.frames or (self.last is not None and now - self.last < self.quiet):
            return False
        self.last, self.running = now, 0
        return True


def request_url(device, phone, note):
    """What the firmware listens for: GET /firedetected?number=...&data=... The number has to keep its plus sign."""
    return f"{device.rstrip('/')}/firedetected?number={urllib.parse.quote(phone, safe='+')}&data={urllib.parse.quote(note, safe=':')}"


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--source", default="0", help="camera number, video or picture")
    args.add_argument("--limit", type=float, default=0.5)
    args.add_argument("--show", action="store_true", help="open a window with the boxes")
    args = args.parse_args()

    import cv2
    from ultralytics import YOLO

    root = pathlib.Path(__file__).resolve().parent.parent
    seen = root / "seen"
    seen.mkdir(exist_ok=True)
    model, alarm = YOLO(root / "finalmodel.pt"), Alarm(limit=args.limit)
    phone, device = os.environ.get("ALERT_PHONE"), os.environ.get("DEVICE_URL")
    if not (phone and device):
        print("ALERT_PHONE and DEVICE_URL are not set, so alarms are only printed.")
    camera = cv2.VideoCapture(int(args.source) if args.source.isdigit() else args.source)
    while True:
        ok, frame = camera.read()
        if not ok:
            break
        result = model(frame, conf=0.25, verbose=False)[0]
        now = datetime.datetime.now()
        if alarm.see([float(s) for s in result.boxes.conf], now.timestamp()):
            what = max(zip(result.boxes.conf, result.boxes.cls))
            note = f"{NAMES[int(what[1])]}_{float(what[0]) * 100:.0f}_percent_at_{now:%H:%M}"  # no spaces: the ESP32 sends it as it arrives
            cv2.imwrite(str(seen / f"{now:%Y%m%d-%H%M%S}.jpg"), result.plot())
            print("ALARM", note, flush=True)
            if phone and device:
                try:
                    urllib.request.urlopen(request_url(device, phone, note), timeout=5).close()
                except OSError as problem:
                    print("The message could not be sent:", problem, flush=True)
        if args.show:
            cv2.imshow("Agni Netra", result.plot())
            if cv2.waitKey(1) == 27:
                break
    camera.release()


if __name__ == "__main__":
    main()
