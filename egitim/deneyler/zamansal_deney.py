"""DENEY 1 - Zaman bilgisi: tek kare yerine son 1-2 saniyenin olcumleri.

Veri: veri_seti_olculer/odak_buddy_veri_seti.csv (SALT OKUNUR; fotografsiz olcumler, 5 Hz).
Bolme: sabit test kisileri ayri, kalan kisilerde 4 katli kisi bazinda capraz dogrulama (egitim/bolme ile ayni kisiler).

Pencere oznitelikleri NEDENSELDIR (yalnizca gecmis kareler; canli sistemde de hesaplanabilir) ve ayni
oturum icinde, 1 sn'den buyuk zaman bosluklarinda sifirlanir (gecersiz/ silinmis kisimlar atlanmaz).

Kullanim: python egitim/deneyler/zamansal_deney.py
Cikti:    egitim/deneyler/sonuc_zamansal.json (1-2 sn) ve sonuc_zamansal_ek.json (3-5 sn, birlesik)
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GroupKFold

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent))
from egit_zaman import F, load, rf, window_feats   # noqa: E402  (canli modelle ayni hesap)


def smooth_preds(p, oturum, t, w):
    """Tahminlerin son w satirdaki cogunluk oyu (canli sistemdeki yumusatmanin karsiligi)."""
    out = p.copy()
    start = 0
    for i in range(len(p)):
        if i == 0 or oturum[i] != oturum[i - 1] or t[i] - t[i - 1] > 1.0:
            start = i
        seg = p[max(start, i - w + 1):i + 1]
        out[i] = np.bincount(seg).argmax()
    return out


def hgb():
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, class_weight="balanced", random_state=0)


def evaluate(name, make, X, y, kisi, dev, test, oturum, t, smooth=0):
    idx = np.where(dev)[0]
    pred = np.zeros_like(y)
    for tr, te in GroupKFold(4).split(idx, groups=kisi[idx]):
        tr, te = idx[tr], idx[te]
        pred[te] = make().fit(X[tr], y[tr]).predict(X[te])
    pt_all = np.zeros_like(y)
    pt_all[test] = make().fit(X[dev], y[dev]).predict(X[test])
    if smooth:
        pred = smooth_preds(pred, oturum, t, smooth)
        pt_all = smooth_preds(pt_all, oturum, t, smooth)
    r = {"cv_dogruluk": accuracy_score(y[dev], pred[dev]), "cv_makro_f1": f1_score(y[dev], pred[dev], average="macro"),
         "test_dogruluk": accuracy_score(y[test], pt_all[test]), "test_makro_f1": f1_score(y[test], pt_all[test], average="macro")}
    print(f"{name:45s} CV {r['cv_dogruluk']:.3f} / F1 {r['cv_makro_f1']:.3f} | TEST {r['test_dogruluk']:.3f} / F1 {r['test_makro_f1']:.3f}", flush=True)
    return r


def main():
    X, y, kisi, oturum, t, test = load()
    dev = ~test
    res = {}
    t0 = time.time()
    res["tek kare, RF (temel)"] = evaluate("tek kare, RF (temel)", rf, X, y, kisi, dev, test, oturum, t)
    res["tek kare, RF + 1 sn cogunluk oyu"] = evaluate("tek kare, RF + 1 sn cogunluk oyu", rf, X, y, kisi, dev, test, oturum, t, smooth=5)
    for w, lab in ((5, "1 sn"), (10, "2 sn")):
        Xw = window_feats(X, oturum, t, w)
        res[f"pencere {lab}, RF"] = evaluate(f"pencere {lab}, RF", rf, Xw, y, kisi, dev, test, oturum, t)
        res[f"pencere {lab}, gradyan artirma"] = evaluate(f"pencere {lab}, gradyan artirma", hgb, Xw, y, kisi, dev, test, oturum, t)
        res[f"pencere {lab}, RF + 1 sn cogunluk oyu"] = evaluate(f"pencere {lab}, RF + 1 sn cogunluk oyu", rf, Xw, y, kisi, dev, test, oturum, t, smooth=5)
    res["tek kare, gradyan artirma"] = evaluate("tek kare, gradyan artirma", hgb, X, y, kisi, dev, test, oturum, t)
    (OUT / "sonuc_zamansal.json").write_text(json.dumps({"sonuclar": res, "sure_sn": time.time() - t0,
                                                         "satir": int(len(y))}, indent=2, ensure_ascii=False), encoding="utf-8")
    # daha uzun pencereler (dogruluk artar ama tepki gecikir: gecikme_deneyi.py)
    ek = {}
    for w, lab in ((15, "3 sn"), (25, "5 sn")):
        ek[f"pencere {lab}, RF"] = evaluate(f"pencere {lab}, RF", rf, window_feats(X, oturum, t, w), y, kisi, dev, test, oturum, t)
    birlesik = np.hstack([window_feats(X, oturum, t, 5), window_feats(X, oturum, t, 10)[:, len(F):],
                          window_feats(X, oturum, t, 25)[:, len(F):]])
    ek["pencereler 1+2+5 sn, RF"] = evaluate("pencereler 1+2+5 sn, RF", rf, birlesik, y, kisi, dev, test, oturum, t)
    (OUT / "sonuc_zamansal_ek.json").write_text(json.dumps(ek, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
