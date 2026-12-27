<img src="web/logo.svg" width="80" alt="">

# Agni Netra

A camera that watches a forest and sends a text message when it sees fire or smoke. The name is Nepali for "eye of fire".

**[Try it on photos or with your camera](https://sushan-adhikari.github.io/Agni-Netra/)**

![The page: a photo of a wildfire with a box around the smoke, and a slider for how sure it has to be](docs/app.webp)

Made in May 2024 by Sushan Adhikari, Phiroj Kumar Sah ([phirojshah](https://github.com/phirojshah)) and Mahesh Parajuli. In 2026 I tested the model on photos from elsewhere, fixed the program for the Raspberry Pi and added the web page.

## How to use it

Pick one of the photos, or use your own photo or camera. The slider sets how sure the model must be before a message is sent. Move it to see how many fires are missed and how many alarms are false at each setting. Everything runs in your browser, and your pictures stay there.

**[How it works](https://sushan-adhikari.github.io/Agni-Netra/how.html)** shows how 8,400 guesses become one box, how to choose the limit, how we trained the model and where it fails.

## How the device works

```mermaid
flowchart LR
  camera[Camera] --> pi["Raspberry Pi<br>YOLOv8m on every picture"]
  pi -- "sure enough in 3 pictures running<br>GET /firedetected over Wi-Fi" --> esp[ESP32]
  esp -- "AT commands" --> a9g[A9G phone module]
  a9g -- "text message" --> ranger[Forest ranger]
```

| The parts | Messages it sent in May 2024 | First test on a laptop |
|---|---|---|
| ![Wiring](docs/wiring.jpg) | ![Text messages](docs/message.jpg) | ![A detected flame](docs/laptop-test.jpg) |

The coordinates in the message are fixed in the firmware. We did not finish reading them from GPS.

## How good is it?

On our own validation photos it looked good. On photos from another collection it does not.

| | Our validation set, 1,062 photos | [D-Fire](https://github.com/gaiasd/DFireDataset) test set, 4,306 photos |
|---|---|---|
| Average precision, fire (at 0.5 overlap) | 0.929 | 0.313 |
| Average precision, smoke | 0.821 | 0.240 |

What that means for alarms, on D-Fire:

| Message sent from | Photos with fire or smoke noticed | False alarms on other photos |
|---|---|---|
| 25% sure | 67.7% | 29.2% |
| 50% sure | 34.0% | 10.3% |
| 65% sure, our choice in 2024 | 14.8% | 2.9% |

So it is a prototype, not something to rely on. The first column comes from the training notebook in [`legacy/`](legacy/Agni_Netra.ipynb), the others from [`evaluation/results.json`](evaluation/results.json). I could not check whether our training photos also appear in D-Fire. If some do, the real results are lower still.

## Run it

**The web page** needs only Python:

```sh
git clone https://github.com/Sushan-Adhikari/Agni-Netra
cd Agni-Netra
make serve            # http://localhost:8000
```

**The device program** runs on a Raspberry Pi or a laptop, with a camera or a video:

```sh
pip install opencv-python ultralytics==8.4.260
export ALERT_PHONE=+977XXXXXXXXXX DEVICE_URL=http://192.168.1.50   # leave out to only print alarms
python device/agni_netra.py --show
```

For the ESP32, put your Wi-Fi name and password into [`device/firmware.ino`](device/firmware.ino) and upload it with the Arduino IDE.

**The tests** need Node 20 and Python 3. `make evaluate` repeats the D-Fire measurement (600 MB download, `pip install -r requirements.txt`).

```sh
make test
```

## Train a better model

[Open the training notebook in Colab](https://colab.research.google.com/github/Sushan-Adhikari/Agni-Netra/blob/main/tools/train.ipynb), choose a GPU and run all cells. It trains on the training part of D-Fire, tests once on the test part and prints both models side by side. I have not run it to the end yet.

## What was wrong with the 2024 program

- It could not start as committed, because a file it imports was missing.
- It called `/fire detected`, but the firmware listens to `/firedetected`.
- One picture was enough for an alarm. Now three in a row are needed, and then it stays quiet for a minute.
- The README said YOLOv8n. The trained model is YOLOv8m, with 25.8 million parameters.

The program, notebook and helpers from 2024 are in [`legacy/`](legacy). Keys and phone numbers in them are masked.

## Folders

| | |
|---|---|
| `device/` | Raspberry Pi program and ESP32 firmware |
| `web/` | The page. `model.onnx` is the 2024 model with 8-bit weights |
| `evaluation/` | Test on D-Fire, with the results for every photo |
| `tools/` | Export for the web, and training |

## Licences

The model was trained with [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics), which is under AGPL-3.0, so the same licence applies to the model and to programs that use it. The example photos are listed with their authors in [`web/photos/credits.json`](web/photos/credits.json). D-Fire: P. V. A. B. de Venâncio, A. C. Lisboa, A. V. Barbosa, *Neural Computing and Applications*, 2022.
