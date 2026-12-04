"""Model C2sn: 13 MediaPipe/YOLO olcumu + son 2 saniye (zaman penceresi), Random Forest.

Canli sistemde ekrandaki yuzu bu model belirler (Modeller/C2sn_Zaman_Penceresi/canli.py).

Veri : veri_seti_olculer/odak_buddy_veri_seti.csv (fotografsiz olcumler, saniyede 5 satir;
       once `python veri_seti_disa_aktar.py`). Veri setini sadece OKUR.
Bolme: ayni test kisileri (egitim/bolme.py), kalan kisilerde 4 katli kisi bazinda capraz dogrulama.

Her satir icin oznitelik = [simdi, son 10 satirin ortalamasi, std'si, simdi - en eski]
(10 satir = 2 sn). Yalnizca gecmis kullanilir; ayni oturumda 1 sn'den uzun boslukta pencere sifirlanir.

Kullanim: python egitim/egit_zaman.py
Cikti   : egitim/modeller/model_C2sn.joblib, egitim/sonuclar/metrikler_C2sn.json
"""
import csv
import json
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold

from egit_klasik import metrics

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "veri_seti_olculer" / "odak_buddy_veri_seti.csv"
MODEL = ROOT / "egitim" / "modeller"
SONUC = ROOT / "egitim" / "sonuclar"
F = ["yuz_var", "bakis_yaw", "bakis_pitch", "goz_yaw", "goz_pitch", "bas_yaw", "bas_pitch", "bas_roll",
     "goz_kirpma_sag", "goz_kirpma_sol", "gozle_asagi", "telefon_guveni", "katilimci_var"]
PENCERE = 10   # satir = 2 sn (saniyede 5 satir)
HZ = 5


def load():
    with open(CSV, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    X = np.array([[float(r[k] or 0) for k in F] for r in rows], np.float32)
    X[:, 1:8] = np.clip(X[:, 1:8], -90, 90)
    y = np.array([int(r["etiket_no"]) for r in rows])
    kisi = np.array([r["kisi"] for r in rows])
    oturum = np.array([r["oturum"] for r in rows])
    t = np.array([float(r["zaman_sn"]) for r in rows])
    test = np.array([r["test_kisisi"] == "1" for r in rows])
    return X, y, kisi, oturum, t, test


def window_feats(X, oturum, t, w):
    """Her satir icin [simdi, son w satirin ortalamasi, std'si, simdi - en eski]. Yalnizca gecmis."""
    mean, std, diff = np.zeros_like(X), np.zeros_like(X), np.zeros_like(X)
    start = 0
    for i in range(len(X)):
        if i == 0 or oturum[i] != oturum[i - 1] or t[i] - t[i - 1] > 1.0:
            start = i
        seg = X[max(start, i - w + 1):i + 1]
        mean[i], std[i] = seg.mean(0), seg.std(0)
        diff[i] = X[i] - seg[0]
    return np.hstack([X, mean, std, diff])


def rf():
    return RandomForestClassifier(n_estimators=100, min_samples_leaf=2, class_weight="balanced_subsample",
                                  n_jobs=2, random_state=0)


def main():
    t0 = time.time()
    X, y, kisi, oturum, t, test = load()
    dev = ~test
    Xw = window_feats(X, oturum, t, PENCERE)
    idx = np.where(dev)[0]
    cv_pred = np.zeros_like(y)
    for k, (tr, te) in enumerate(GroupKFold(4).split(idx, groups=kisi[idx])):
        tr, te = idx[tr], idx[te]
        cv_pred[te] = rf().fit(Xw[tr], y[tr]).predict(Xw[te])
        print(f"   C2sn: kat {k + 1} dogruluk {(cv_pred[te] == y[te]).mean():.3f}", flush=True)
    final = rf().fit(Xw[dev], y[dev])
    final.n_jobs = 1   # canli kullanim: tek ornek
    test_pred = final.predict(Xw[test])
    res = {"cv": metrics(y[dev], cv_pred[dev], kisi[dev]), "test": metrics(y[test], test_pred, kisi[test]),
           "egitim_suresi_sn": time.time() - t0,
           "not": "Fotografsiz olcum veri setinin tum satirlarinda (saniyede 5); B/C/D fotografli 5722 ornekte olculdu."}
    MODEL.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": final, "oznitelikler": F, "pencere_satir": PENCERE, "hz": HZ}, MODEL / "model_C2sn.joblib",
                compress=3)
    (SONUC / "metrikler_C2sn.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"== C2sn: CV dogruluk {res['cv']['dogruluk']:.3f} F1 {res['cv']['makro_f1']:.3f} | "
          f"TEST dogruluk {res['test']['dogruluk']:.3f} F1 {res['test']['makro_f1']:.3f}")


if __name__ == "__main__":
    main()
