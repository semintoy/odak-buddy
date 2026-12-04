"""FOTOGRAFSIZ veri setiyle (veri_seti_olculer/odak_buddy_veri_seti.csv) model egitimi ornegi.

Yalnizca olcumler kullanilir (bakis/bas acilari, goz skorlari, YOLO telefon/katilimci).
Bolme: sabit test kisileri (test_kisisi = 1) ayri; kalan kisilerde 4 katli KISI BAZINDA capraz dogrulama.

Kullanim (proje klasorunde):  python egitim/egit_csv.py
Gerekenler: numpy, scikit-learn
"""
import csv
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "veri_seti_olculer" / "odak_buddy_veri_seti.csv"
OZNITELIK = ["yuz_var", "bakis_yaw", "bakis_pitch", "goz_yaw", "goz_pitch", "bas_yaw", "bas_pitch", "bas_roll",
             "goz_kirpma_sag", "goz_kirpma_sol", "gozle_asagi", "telefon_guveni", "katilimci_var"]
ETIKETLER = ["ODAKLI", "DIKKAT", "ASAGI", "YOK"]


def model():
    return RandomForestClassifier(n_estimators=100, min_samples_leaf=2, class_weight="balanced_subsample",
                                  n_jobs=-1, random_state=0)


def main():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
    X = np.array([[float(r[k] or 0) for k in OZNITELIK] for r in rows], np.float32)
    X[:, 1:8] = np.clip(X[:, 1:8], -90, 90)          # bas cok donunce fiziksel olmayan acilar -> kirp
    y = np.array([int(r["etiket_no"]) for r in rows])
    kisi = np.array([r["kisi"] for r in rows])
    test = np.array([r["test_kisisi"] == "1" for r in rows])
    dev = ~test
    print(f"gelistirme: {len(set(kisi[dev]))} kisi, {dev.sum()} satir | test: {sorted(set(kisi[test]))}, {test.sum()} satir")

    # 1) dogrulama: 4 katli kisi bazinda
    pred = np.zeros_like(y)
    idx = np.where(dev)[0]
    for k, (tr, te) in enumerate(GroupKFold(4).split(idx, groups=kisi[idx])):
        tr, te = idx[tr], idx[te]
        pred[te] = model().fit(X[tr], y[tr]).predict(X[te])
        print(f"  kat {k + 1}: dogrulama kisileri {sorted(set(kisi[te]))} dogruluk {accuracy_score(y[te], pred[te]):.3f}")
    print(f"DOGRULAMA: dogruluk {accuracy_score(y[dev], pred[dev]):.3f}  makro F1 {f1_score(y[dev], pred[dev], average='macro'):.3f}")

    # 2) son model: tum gelistirme seti -> test bir kez
    m = model().fit(X[dev], y[dev])
    pt = m.predict(X[test])
    print(f"TEST     : dogruluk {accuracy_score(y[test], pt):.3f}  makro F1 {f1_score(y[test], pt, average='macro'):.3f}")
    print("karisiklik matrisi (test; satir gercek, sutun tahmin):", ETIKETLER)
    print(confusion_matrix(y[test], pt, labels=[1, 2, 3, 4]))
    print("oznitelik onemleri:")
    for n, v in sorted(zip(OZNITELIK, m.feature_importances_), key=lambda t: -t[1]):
        print(f"  {n:16s} {v:.3f}")


if __name__ == "__main__":
    main()
