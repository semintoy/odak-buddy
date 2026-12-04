"""DENEY 3 - Elle turetilmis, anlamli landmark olculeri C modeline bir sey katar mi?

Ham 478 nokta C'ye katki vermedi (yuz sekli kisiye ozgu). Burada noktalardan dikkatle ilgili olabilecek
az sayida olcu turetilir ve ayni bolmeyle (egitim/bolme.py) denenir:
  yuz_x, yuz_y     : yuzun goruntudeki konumu (telefona egilince yuz asagi kayar)
  yuz_boyu         : goz arasi mesafe / goruntu genisligi (kameraya yaklasma / uzaklasma)
  yuz_oran         : alin-cene mesafesi / goz arasi (bas asagi egilince yuz dikeyde kisalir)
  ear_sag, ear_sol : goz acikligi orani (asagi bakinca goz kapagi iner)
  iris_v_sag/sol   : irisin her gozde ayri dikey konumu
  agiz             : agiz acikligi (esneme / konusma)
Veri: egitim/veri/ornekler.csv + kayitli .npy landmark dosyalari (SALT OKUNUR).
Kullanim: python egitim/deneyler/landmark_deneyi.py   Cikti: egitim/deneyler/sonuc_landmark.json
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "egitim"))
from bolme import split  # noqa: E402
from ozellikler import C_SCALARS, EAR_L, EAR_R  # noqa: E402

OUT = Path(__file__).resolve().parent
ADLAR = ["yuz_x", "yuz_y", "yuz_boyu", "yuz_oran", "ear_sag", "ear_sol", "iris_v_sag", "iris_v_sol", "agiz"]
EYE_A = (33, 133, list(range(468, 473)))
EYE_B = (362, 263, list(range(473, 478)))


def ear(p, idx):
    p1, p2, p3, p4, p5, p6 = (p[i] for i in idx)
    return (np.linalg.norm(p2 - p6) + np.linalg.norm(p3 - p5)) / (2 * np.linalg.norm(p1 - p4) + 1e-6)


def iris_v(p, c1, c2, iris):
    a, b = p[c1], p[c2]
    w = np.linalg.norm(b - a) + 1e-6
    axis = (b - a) / w
    perp = np.array([-axis[1], axis[0]])
    return float((p[iris].mean(0) - (a + b) / 2) @ perp / w)


def landmark_olculeri(lm, shape=(480, 640)):
    """lm: 478x3 normalize (0-1). Piksel olcegine cevrilir ki oranlar dogru olsun."""
    if lm is None:
        return np.zeros(len(ADLAR), np.float32)
    h, w = shape
    p = lm[:, :2] * np.array([w, h], np.float32)
    goz_arasi = np.linalg.norm(p[list(EYE_A[:2])].mean(0) - p[list(EYE_B[:2])].mean(0)) + 1e-6
    return np.array([
        lm[:, 0].mean(), lm[:, 1].mean(),
        goz_arasi / w,
        np.linalg.norm(p[10] - p[152]) / goz_arasi,
        ear(p, EAR_R), ear(p, EAR_L),
        iris_v(p, *EYE_A), iris_v(p, *EYE_B),
        np.linalg.norm(p[13] - p[14]) / (np.linalg.norm(p[78] - p[308]) + 1e-6),
    ], np.float32)


def rf():
    return RandomForestClassifier(n_estimators=100, min_samples_leaf=2, class_weight="balanced_subsample",
                                  n_jobs=-1, random_state=0)


def evaluate(X, y, groups, dev, test, folds):
    cv = np.zeros_like(y)
    for tr, te in folds:
        cv[te] = rf().fit(X[tr], y[tr]).predict(X[te])
    m = rf().fit(X[dev], y[dev])
    pt = m.predict(X[test])
    return {"cv_dogruluk": float(accuracy_score(y[dev], cv[dev])),
            "cv_makro_f1": float(f1_score(y[dev], cv[dev], average="macro")),
            "test_dogruluk": float(accuracy_score(y[test], pt)),
            "kisi_cv": {g: float(accuracy_score(y[dev][groups[dev] == g], cv[dev][groups[dev] == g]))
                        for g in sorted(set(groups[dev]))}}, m


def yuz_boyu_orani(yb, y, groups):
    """Her kiside DIKKAT ve ASAGI karelerinde yuz boyu, kisinin ODAKLI ortancasina gore (veri hatasi mi kontrolu)."""
    out = {}
    for k in sorted(set(groups)):
        m = (groups == k) & (yb > 0)
        base = np.median(yb[m & (y == 1)])
        out[k] = {ad: float(np.median(yb[m & (y == c)]) / base) for c, ad in ((2, "DIKKAT"), (3, "ASAGI"))
                  if (m & (y == c)).any()}
    return out


def zaman_penceresiyle():
    """2 sn pencere (C2sn) + landmark olculeri. Landmark yalnizca fotografli karelerde (yarim saniyede bir) kayitli:
    o kareler icin pencere olcum veri setinden hesaplanir. Hepsi ayni fotografli karelerde karsilastirilir."""
    from sklearn.model_selection import GroupKFold
    import egit_zaman as z
    X, y, kisi, oturum, t, test = z.load()
    Xw = z.window_feats(X, oturum, t, z.PENCERE)
    img = []   # her olcum satirinin fotografi (veri_seti_disa_aktar.py ile ayni filtre ve sira)
    for o in dict.fromkeys(oturum):
        with open(ROOT / "logs" / o / "labels.csv", encoding="utf-8") as fh:
            img += [(o, r.get("image_file", ""), r["face_present"]) for r in csv.DictReader(fh)
                    if r.get("gecerli", "1") == "1" and r.get("elle_etiket")]
    assert len(img) == len(y)
    foto = np.array([bool(f) and (ROOT / "logs" / o / f).exists() for o, f, _ in img])
    L = np.zeros((len(y), len(ADLAR)), np.float32)
    for i in np.where(foto)[0]:
        o, f, fp = img[i]
        p = (ROOT / "logs" / o / f).with_suffix(".npy")
        if fp == "1" and p.exists():
            L[i] = landmark_olculeri(np.load(p))
    out = {}
    for ad, F in (("[foto] tek kare 13 olcum", X), ("[foto] tek kare 13 + landmark", np.hstack([X, L])),
                  ("[foto] 2 sn pencere (C2sn)", Xw), ("[foto] 2 sn pencere + landmark (C2snL)", np.hstack([Xw, L]))):
        idx = np.where(foto & ~test)[0]
        cv = np.zeros_like(y)
        for tr, te in GroupKFold(4).split(idx, groups=kisi[idx]):
            cv[idx[te]] = rf().fit(F[idx[tr]], y[idx[tr]]).predict(F[idx[te]])
        ti = np.where(foto & test)[0]
        pt = rf().fit(F[idx], y[idx]).predict(F[ti])
        out[ad] = {"cv_dogruluk": float(accuracy_score(y[idx], cv[idx])),
                   "cv_makro_f1": float(f1_score(y[idx], cv[idx], average="macro")),
                   "test_dogruluk": float(accuracy_score(y[ti], pt)), "n": int(foto.sum())}
    return out


def main():
    with open(ROOT / "egitim/veri/ornekler.csv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    y = np.array([int(r["etiket"]) for r in rows])
    groups = np.array([r["kisi"] for r in rows])
    dev, test, folds = split(groups)
    X13 = np.load(ROOT / "egitim/veri/ozellikler_C.npy")[:, :13]
    L = []
    for r in rows:
        npy = (ROOT / r["dosya"]).with_suffix(".npy")
        L.append(landmark_olculeri(np.load(npy) if (r["yuz"] == "1" and npy.exists()) else None))
    L = np.array(L)
    res = {}
    res["13 olcum (temel)"], _ = evaluate(X13, y, groups, dev, test, folds)
    res["13 olcum + 9 landmark olcusu"], m = evaluate(np.hstack([X13, L]), y, groups, dev, test, folds)
    for i, ad in enumerate(ADLAR):   # her olcuyu tek basina ekleyince
        res[f"13 olcum + {ad}"], _ = evaluate(np.hstack([X13, L[:, i:i + 1]]), y, groups, dev, test, folds)
    imp = dict(zip(C_SCALARS + ADLAR, map(float, m.feature_importances_)))
    res["onem_sirasi"] = dict(sorted(imp.items(), key=lambda kv: -kv[1]))
    res["yuz_boyu_odakliya_gore"] = yuz_boyu_orani(L[:, 2], y, groups)
    res.update(zaman_penceresiyle())
    for k, v in res.items():
        if "cv_dogruluk" in v:
            print(f"{k:38s} dogrulama {v['cv_dogruluk']:.3f}  F1 {v['cv_makro_f1']:.3f} | test {v['test_dogruluk']:.3f}")
    print("onem:", ", ".join(f"{k} {v:.3f}" for k, v in list(res["onem_sirasi"].items())[:12]))
    (OUT / "sonuc_landmark.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
