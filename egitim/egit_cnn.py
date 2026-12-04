"""Model D: kucuk evrisimli sinir agi (MobileNetV3-Small, ImageNet on-egitimli) ile
ham kareden etiket tahmini. Transfer ogrenme: tum ag ince ayarlanir.

- Giris: kare 224x168 (4:3 korunur), RGB, ImageNet ortalama/std ile normalize.
- Veri artirma: yatay cevirme (etiketler yonden bagimsiz), parlaklik/kontrast/doygunluk
  degisimi, kucuk oteleme/olcekleme.
- Kayip: sinif agirlikli capraz entropi (+ 0,05 etiket yumusatma). AdamW, kosinus azalan ogrenme hizi.
- Degerlendirme: A/B/C ile AYNI bolme (egitim/bolme.py): gelistirme setinde 4 katli kisi bazinda
  capraz dogrulama, sonra gelistirme setinin tamamiyla egitilip ayrilmis TEST kisilerinde bir kez.
- Son model ONNX olarak disa aktarilir (Pi'de OpenCV DNN ile calisir).
- Bellek: kareler diskten gerektikce okunur (memmap), hepsi bir kerede RAM'e kopyalanmaz.

Once:  python egitim/veri_hazirla.py
Sonra: python egitim/egit_cnn.py   (19 kisiyle bu bilgisayarda ~1 saat)
"""
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torchvision
from torchvision.transforms import v2 as T

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "egitim"))
from bolme import split  # noqa: E402
from egit_klasik import metrics  # noqa: E402

VERI = ROOT / "egitim" / "veri"
SONUC = ROOT / "egitim" / "sonuclar"
MODEL = ROOT / "egitim" / "modeller"
EPOCHS, BATCH, LR = 8, 32, 5e-4
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
torch.set_num_threads(8)

AUG = T.Compose([
    T.RandomHorizontalFlip(),
    T.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.2),
    T.RandomAffine(degrees=5, translate=(0.05, 0.05), scale=(0.93, 1.07)),
])


def make_model():
    m = torchvision.models.mobilenet_v3_small(weights=torchvision.models.MobileNet_V3_Small_Weights.DEFAULT)
    m.classifier[3] = nn.Linear(m.classifier[3].in_features, 4)
    return m


def to_tensor(imgs_bgr):
    """uint8 (N,H,W,3) BGR -> float (N,3,H,W) RGB [0,1]."""
    return torch.from_numpy(imgs_bgr[..., ::-1].copy()).permute(0, 3, 1, 2).float() / 255


def train(X, idx, y_all, log=""):
    """X: tum kareler (memmap), idx: egitimde kullanilacak orneklerin indeksleri."""
    y = y_all[idx]
    model = make_model()
    counts = np.bincount(y, minlength=4)
    w = torch.tensor(len(y) / (4 * np.maximum(counts, 1)), dtype=torch.float32)
    loss_fn = nn.CrossEntropyLoss(weight=w, label_smoothing=0.05)
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
    steps = EPOCHS * int(np.ceil(len(y) / BATCH))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=LR, total_steps=steps, pct_start=0.15)
    yt = torch.from_numpy(y)
    for ep in range(EPOCHS):
        model.train()
        perm = np.random.permutation(len(y))
        tot, t0 = 0.0, time.time()
        for i in range(0, len(y), BATCH):
            b = np.sort(perm[i:i + BATCH])
            xb = AUG(to_tensor(np.asarray(X[idx[b]])))
            xb = (xb - MEAN) / STD
            opt.zero_grad()
            loss = loss_fn(model(xb), yt[b])
            loss.backward()
            opt.step()
            sched.step()
            tot += loss.item() * len(b)
        print(f"   {log} epoch {ep + 1}/{EPOCHS} kayip {tot / len(y):.3f} ({time.time() - t0:.0f} sn)", flush=True)
    return model.eval()


@torch.no_grad()
def predict(model, X, idx):
    out = []
    for i in range(0, len(idx), 64):
        xb = (to_tensor(np.asarray(X[idx[i:i + 64]])) - MEAN) / STD
        out.append(model(xb).argmax(1).numpy())
    return np.concatenate(out)


def main():
    SONUC.mkdir(parents=True, exist_ok=True)
    MODEL.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(0)
    np.random.seed(0)
    rows = list(csv.DictReader(open(VERI / "ornekler.csv", encoding="utf-8")))
    y = np.array([int(r["etiket"]) for r in rows]) - 1          # 0..3
    groups = np.array([r["kisi"] for r in rows])
    X = np.load(VERI / "goruntuler_D.npy", mmap_mode="r")
    dev, test, folds = split(groups)
    pred = np.zeros_like(y)
    t0 = time.time()
    for k, (tr, te) in enumerate(folds):
        m = train(X, tr, y, log=f"[kat {k + 1}]")
        pred[te] = predict(m, X, te)
        print(f"   D: kat {k + 1} dogruluk {(pred[te] == y[te]).mean():.3f}", flush=True)
    dev_idx, test_idx = np.where(dev)[0], np.where(test)[0]
    final = train(X, dev_idx, y, log="[son model: tum gelistirme seti]")
    pred[test_idx] = predict(final, X, test_idx)
    res = {"cv": metrics(y[dev] + 1, pred[dev] + 1, groups[dev]),
           "test": metrics(y[test] + 1, pred[test] + 1, groups[test]),
           "egitim_suresi_sn": time.time() - t0}
    torch.save(final.state_dict(), MODEL / "model_D.pt")
    dummy = torch.zeros(1, 3, X.shape[1], X.shape[2])
    torch.onnx.export(final, dummy, str(MODEL / "model_D.onnx"), input_names=["goruntu"],
                      output_names=["skor"], opset_version=17, dynamo=False)
    with torch.no_grad():
        t1 = time.perf_counter()
        for _ in range(30):
            final(dummy)
        res["tahmin_ms_torch"] = (time.perf_counter() - t1) / 30 * 1000
    np.save(SONUC / "tahminler_D.npy", pred + 1)
    with open(SONUC / "metrikler_D.json", "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)
    print(f"== D: CV dogruluk {res['cv']['dogruluk']:.3f} F1 {res['cv']['makro_f1']:.3f} | "
          f"TEST dogruluk {res['test']['dogruluk']:.3f} F1 {res['test']['makro_f1']:.3f}")


if __name__ == "__main__":
    main()
