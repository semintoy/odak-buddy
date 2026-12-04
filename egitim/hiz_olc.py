"""Her modelin bir kare icin UCTAN UCA suresini olcer (oznitelik cikarma + tahmin), tek is parcacigi.
MediaPipe suresi ayrica olculur (A, B, C hepsi MediaPipe ciktisini kullanir).

Kullanim: python egitim/hiz_olc.py   (egitim bittikten sonra; bilgisayar bosken olcun)
Cikti:    egitim/sonuclar/hiz.json
"""
import csv
import json
import sys
import time
from pathlib import Path

import cv2
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "egitim"))
import config  # noqa: E402
from ozellikler import C_SCALARS, features_B, features_C, stack_B  # noqa: E402

N = 60
cv2.setNumThreads(1)


def ms(fn, items):
    fn(items[0])   # isinma
    t = time.perf_counter()
    for it in items:
        fn(it)
    return (time.perf_counter() - t) / len(items) * 1000


def main():
    rows = [r for r in csv.DictReader(open(ROOT / "egitim/veri/ornekler.csv", encoding="utf-8")) if r["yuz"] == "1"]
    rows = rows[:: max(1, len(rows) // N)][:N]
    frames = [cv2.imread(str(ROOT / r["dosya"])) for r in rows]
    lms = [np.load(ROOT / r["dosya"].replace(".jpg", ".npy")) for r in rows]
    res = {}

    from focus_detector import FocusDetector
    det = FocusDetector(use_yolo=False)
    k = [0]

    def mp(fr):
        k[0] += 1
        det.process(fr, k[0] * 33)
    res["mediapipe_ms"] = ms(mp, frames)
    det.close()

    mB = joblib.load(ROOT / "egitim/modeller/model_B.joblib")
    res["B_oznitelik_ms"] = ms(lambda i: features_B(frames[i], lms[i]), list(range(len(frames))))
    XB = np.stack([stack_B(features_B(f, l)) for f, l in zip(frames, lms)])
    res["B_tahmin_ms"] = ms(lambda i: mB.predict(XB[i][None]), list(range(len(XB))))

    mC = joblib.load(ROOT / "egitim/modeller/model_C.joblib")
    for step in mC.named_steps.values():
        if hasattr(step, "n_jobs"):
            step.n_jobs = 1
    XC = np.stack([features_C([0.0] * len(C_SCALARS), l) for l in lms])
    res["C_oznitelik_ms"] = ms(lambda i: features_C([0.0] * len(C_SCALARS), lms[i]), list(range(len(lms))))
    res["C_tahmin_ms"] = ms(lambda i: mC.predict(XC[i][None]), list(range(len(XC))))

    onnx_p = ROOT / "egitim/modeller/model_D.onnx"
    if onnx_p.exists():
        net = cv2.dnn.readNetFromONNX(str(onnx_p))
        mean = np.array([0.485, 0.456, 0.406]) * 255
        std = np.array([0.229, 0.224, 0.225])

        def d(fr):
            img = cv2.resize(fr, (224, 168), interpolation=cv2.INTER_AREA)
            # (x - ortalama*255) / 255 = x/255 - ortalama ; sonra std'ye bol (egitimdeki on isleme)
            blob = cv2.dnn.blobFromImage(img, 1 / 255.0, swapRB=True, mean=mean) / std.reshape(1, 3, 1, 1)
            net.setInput(blob.astype(np.float32))
            net.forward()
        res["D_onnx_opencv_ms"] = ms(d, frames)

    from phone_detector import OnnxYolo
    yolo = OnnxYolo(config.YOLO_ONNX_PATH, config.YOLO_IMGSZ)
    res["yolo_onnx_opencv_ms"] = ms(lambda fr: yolo.predict(fr, 0.3, [0, 67]), frames[:20])
    res["not"] = "Intel i7-7700HQ, tek is parcacigi (cv2.setNumThreads(1)); Raspberry Pi 5'te ~2-4 kat yavas beklenir."
    (ROOT / "egitim/sonuclar/hiz.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    for k_, v in res.items():
        print(f"{k_:22s} {v if isinstance(v, str) else f'{v:.1f} ms'}")


if __name__ == "__main__":
    main()
