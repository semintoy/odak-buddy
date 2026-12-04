"""DENEY 4 - En iyi model (C2snL: 2 sn pencere + 9 landmark olcusu) nerede yaniliyor?

Fotografli 5.722 karede, kisi bazinda 4 katli dogrulama tahminleri uzerinden:
  - karisiklik matrisi, kisi bazinda dogruluk
  - hata orani bolumun basindan gecen sureye gore (gecis anlarinda mi?)
  - en cok hata yapilan kareler listesi (elle bakmak icin: egitim/deneyler/hatali_kareler.csv)
Ayrica birkac iyilestirme denemesi (pencere uzunlugu, model turu).
Veri SALT OKUNUR.  Kullanim: python egitim/deneyler/hata_analizi.py
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "egitim"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import egit_zaman as z  # noqa: E402
from landmark_deneyi import ADLAR, landmark_olculeri  # noqa: E402

OUT = Path(__file__).resolve().parent
KISA = ["ODAKLI", "DIKKAT", "ASAGI", "YOK"]


def veri():
    X, y, kisi, oturum, t, test = z.load()
    img = []
    for o in dict.fromkeys(oturum):
        with open(ROOT / "logs" / o / "labels.csv", encoding="utf-8") as fh:
            img += [(o, r.get("image_file", ""), r["face_present"], r.get("gorev_no", "")) for r in csv.DictReader(fh)
                    if r.get("gecerli", "1") == "1" and r.get("elle_etiket")]
    foto = np.array([bool(f) and (ROOT / "logs" / o / f).exists() for o, f, _, _ in img])
    L = np.zeros((len(y), len(ADLAR)), np.float32)
    for i in np.where(foto)[0]:
        o, f, fp, _ = img[i]
        p = (ROOT / "logs" / o / f).with_suffix(".npy")
        if fp == "1" and p.exists():
            L[i] = landmark_olculeri(np.load(p))
    # bolumun basindan gecen sure (ayni oturum + ayni bolum no)
    bolum = np.array([f"{o}|{g}" for o, _, _, g in img])
    bas = {}
    for i, b in enumerate(bolum):
        bas.setdefault(b, t[i])
    gecen = np.array([t[i] - bas[b] for i, b in enumerate(bolum)])
    return X, y, kisi, oturum, t, test, foto, L, gecen, img


def cv_tahmin(F, y, kisi, idx, make):
    p = np.zeros_like(y)
    for tr, te in GroupKFold(4).split(idx, groups=kisi[idx]):
        p[idx[te]] = make().fit(F[idx[tr]], y[idx[tr]]).predict(F[idx[te]])
    return p


def rf(n=100, leaf=2):
    return lambda: RandomForestClassifier(n_estimators=n, min_samples_leaf=leaf, class_weight="balanced_subsample",
                                          n_jobs=-1, random_state=0)


def hgb():
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.06, class_weight="balanced", random_state=0)


def main():
    X, y, kisi, oturum, t, test, foto, L, gecen, img = veri()
    idx = np.where(foto & ~test)[0]
    Xw2 = z.window_feats(X, oturum, t, 10)
    F = np.hstack([Xw2, L])
    p = cv_tahmin(F, y, kisi, idx, rf())
    yy, pp = y[idx], p[idx]
    res = {"C2snL_dogrulama": float(accuracy_score(yy, pp)),
           "karisiklik": confusion_matrix(yy, pp, labels=[1, 2, 3, 4]).tolist(),
           "kisi": {k: float(accuracy_score(yy[kisi[idx] == k], pp[kisi[idx] == k])) for k in sorted(set(kisi[idx]))}}
    print(f"C2snL dogrulama {res['C2snL_dogrulama']:.3f}")
    print("karisiklik (satir gercek, sutun tahmin):", KISA)
    for ad, row in zip(KISA, res["karisiklik"]):
        print(f"   {ad:7s}", row)
    print("kisi:", ", ".join(f"{k} %{v * 100:.0f}" for k, v in res["kisi"].items()))
    g = gecen[idx]
    res["bolum_basina_gore_hata"] = {}
    for a, b in ((0, 2), (2, 4), (4, 8), (8, 1e9)):
        m = (g >= a) & (g < b)
        res["bolum_basina_gore_hata"][f"{a}-{b if b < 1e9 else '...'} sn"] = [float((yy[m] != pp[m]).mean()), int(m.sum())]
    print("bolum basindan gecen sureye gore hata orani:",
          ", ".join(f"{k}: %{v[0] * 100:.1f} ({v[1]} kare)" for k, v in res["bolum_basina_gore_hata"].items()))
    hatalar = [i for i in idx if y[i] != p[i]]
    hk = {}
    for i in hatalar:
        hk[kisi[i]] = hk.get(kisi[i], 0) + 1
    res["hata_payi_kisi"] = dict(sorted(hk.items(), key=lambda kv: -kv[1]))
    print("hatalarin kisilere dagilimi:", res["hata_payi_kisi"], f"(toplam {len(hatalar)})")
    with open(OUT / "hatali_kareler.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["kisi", "oturum", "foto", "gercek", "tahmin", "bolum_basindan_sn"])
        for i in hatalar:
            w.writerow([kisi[i], img[i][0], img[i][1], KISA[y[i] - 1], KISA[p[i] - 1], f"{gecen[i]:.1f}"])

    print("\n-- iyilestirme denemeleri (ayni kareler, dogrulama) --")
    den = {}
    for ad, Fd, make in (
            ("pencere 3 sn + landmark, RF", np.hstack([z.window_feats(X, oturum, t, 15), L]), rf()),
            ("pencere 2 sn + landmark, RF 300 agac yaprak 1", F, rf(300, 1)),
            ("pencere 2 sn + landmark, gradyan artirma", F, hgb),
            ("pencere 1+3 sn + landmark, RF", np.hstack([z.window_feats(X, oturum, t, 5),
                                                         z.window_feats(X, oturum, t, 15)[:, 13:], L]), rf())):
        pd_ = cv_tahmin(Fd, y, kisi, idx, make)
        den[ad] = {"dogruluk": float(accuracy_score(y[idx], pd_[idx])),
                   "makro_f1": float(f1_score(y[idx], pd_[idx], average="macro"))}
        print(f"{ad:45s} {den[ad]['dogruluk']:.3f}  F1 {den[ad]['makro_f1']:.3f}", flush=True)
    res["denemeler"] = den
    (OUT / "sonuc_hata_analizi.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
