"""Model A (kural), B (klasik goruntu isleme + SVM), B+K, C (MediaPipe + Random Forest), C+K.

Duzen (egitim/bolme.py):
  1. Gelistirme seti (test disi kisiler) uzerinde 4 katli KISI BAZINDA capraz dogrulama -> "cv"
  2. Her model gelistirme setinin tamamiyla egitilir -> ayrilmis TEST kisilerinde bir kez -> "test"
  3. Bu son model egitim/modeller/model_<ad>.joblib olarak kaydedilir.
+K: kisiye ozel kalibrasyon oznitelikleri (30 sn taramaya gore bagil acilar, ozellikler.features_K).

Once:  python egitim/veri_hazirla.py
Sonra: python egitim/egit_klasik.py          (hepsi)
       python egitim/egit_klasik.py B BK      (yalnizca secilenler: A B BK C CK)
"""
import csv
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "egitim"))
from bolme import split  # noqa: E402
from ozellikler import B_BLOCKS  # noqa: E402

VERI = ROOT / "egitim" / "veri"
SONUC = ROOT / "egitim" / "sonuclar"
MODEL = ROOT / "egitim" / "modeller"
LABELS = [1, 2, 3, 4]
NAMES = ["ODAKLI", "DIKKAT_DAGINIK", "DIKKAT_DAGINIK_ASAGI", "KISI_YOK"]
TO3 = {1: 1, 2: 2, 3: 2, 4: 3}    # 3 sinif: odakli / dikkat daginik / yok
NB, NC, NK = 2656, 969, 9         # B, C ve K oznitelik boyutlari


def cols(name):
    a, b = B_BLOCKS[name]
    return list(range(a, b))


def model_B(with_k=False):
    """Klasik oznitelikler: geometrik + YOLO (+K) olceklenir; HOG ve LBP olceklenip PCA ile
    sikistirilir (az ornek, cok boyut). Siniflandirici: RBF cekirdekli SVM."""
    geo = cols("geom") + cols("yolo") + (list(range(NB, NB + NK)) if with_k else [])
    pre = ColumnTransformer([
        ("geom", StandardScaler(), geo),
        ("hog_goz", Pipeline([("s", StandardScaler()), ("p", PCA(40, random_state=0))]), cols("hog_eyes")),
        ("hog_yuz", Pipeline([("s", StandardScaler()), ("p", PCA(40, random_state=0))]), cols("hog_face")),
        ("lbp", Pipeline([("s", StandardScaler()), ("p", PCA(20, random_state=0))]), cols("lbp")),
    ])
    return Pipeline([("oznitelik", pre),
                     ("svm", SVC(C=10, gamma="scale", kernel="rbf", class_weight="balanced",
                                 probability=True, random_state=0))])


def model_C(with_k=False):
    """MediaPipe olculeri (13) (+K 9) aynen; 956 boyutlu normalize landmark PCA ile 20 boyuta.
    Siniflandirici: Random Forest (100 agac; 50-400 arasi denendi, dogruluk ayni)."""
    scal = list(range(13)) + (list(range(NC, NC + NK)) if with_k else [])
    pre = ColumnTransformer([
        ("olcu", "passthrough", scal),
        ("landmark", PCA(20, random_state=0), list(range(13, NC))),
    ])
    return Pipeline([("oznitelik", pre),
                     ("rf", RandomForestClassifier(n_estimators=100, min_samples_leaf=2,
                                                   class_weight="balanced_subsample",
                                                   n_jobs=-1, random_state=0))])


def metrics(y, p, groups):
    y3, p3 = np.vectorize(TO3.get)(y), np.vectorize(TO3.get)(p)
    return {
        "n": int(len(y)),
        "dogruluk": float(accuracy_score(y, p)),
        "makro_f1": float(f1_score(y, p, average="macro", labels=LABELS)),
        "sinif_f1": dict(zip(NAMES, map(float, f1_score(y, p, average=None, labels=LABELS)))),
        "karisiklik": confusion_matrix(y, p, labels=LABELS).tolist(),
        "dogruluk_3sinif": float(accuracy_score(y3, p3)),
        "makro_f1_3sinif": float(f1_score(y3, p3, average="macro")),
        "kisi_dogruluk": {g: float(accuracy_score(y[groups == g], p[groups == g])) for g in np.unique(groups)},
    }


def save(name, res):
    with open(SONUC / f"metrikler_{name}.json", "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)


def evaluate(name, make, X, y, groups, dev, test, folds):
    t0 = time.time()
    cv_pred = np.zeros_like(y)
    for i, (tr, te) in enumerate(folds):
        cv_pred[te] = make().fit(X[tr], y[tr]).predict(X[te])
        print(f"   {name}: kat {i + 1} dogruluk {accuracy_score(y[te], cv_pred[te]):.3f}", flush=True)
    final = make().fit(X[dev], y[dev])
    for step in final.named_steps.values():          # canli kullanim: tek ornek, paralel is yok
        if hasattr(step, "n_jobs"):
            step.n_jobs = 1
    test_pred = final.predict(X[test])
    res = {"cv": metrics(y[dev], cv_pred[dev], groups[dev]),
           "test": metrics(y[test], test_pred, groups[test]),
           "egitim_suresi_sn": time.time() - t0}
    joblib.dump(final, MODEL / f"model_{name}.joblib", compress=3)
    pred = np.zeros_like(y)
    pred[dev], pred[test] = cv_pred[dev], test_pred
    np.save(SONUC / f"tahminler_{name}.npy", pred)
    save(name, res)
    print(f"== {name}: CV dogruluk {res['cv']['dogruluk']:.3f} F1 {res['cv']['makro_f1']:.3f} | "
          f"TEST dogruluk {res['test']['dogruluk']:.3f} F1 {res['test']['makro_f1']:.3f}", flush=True)


def main():
    secim = [a.upper() for a in sys.argv[1:]] or ["A", "B", "BK", "C", "CK"]
    SONUC.mkdir(parents=True, exist_ok=True)
    MODEL.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(VERI / "ornekler.csv", encoding="utf-8")))
    y = np.array([int(r["etiket"]) for r in rows])
    groups = np.array([r["kisi"] for r in rows])
    dev, test, folds = split(groups)
    np.save(SONUC / "gercek.npy", y)
    np.save(SONUC / "kisiler.npy", groups)
    print(f"gelistirme: {sorted(set(groups[dev]))} ({dev.sum()} ornek) | TEST: {sorted(set(groups[test]))} ({test.sum()} ornek)")

    if "A" in secim:   # kural tabanli sistemin kayit sirasindaki karari (egitim yok)
        evaluate_A(rows, y, groups, dev, test)
    XB, XC = np.load(VERI / "ozellikler_B.npy"), np.load(VERI / "ozellikler_C.npy")
    KB, KC = np.load(VERI / "ozellikler_KB.npy"), np.load(VERI / "ozellikler_KC.npy")
    adaylar = {"B": (model_B, XB), "BK": (lambda: model_B(True), np.hstack([XB, KB])),
               "C": (model_C, XC), "CK": (lambda: model_C(True), np.hstack([XC, KC]))}
    for ad, (make, X) in adaylar.items():
        if ad in secim:
            evaluate(ad, make, X, y, groups, dev, test, folds)


def evaluate_A(rows, y, groups, dev, test):
    a = np.array([int(r["kural_tahmin"]) for r in rows])
    np.save(SONUC / "tahminler_A.npy", a)
    resA = {"cv": metrics(y[dev], a[dev], groups[dev]), "test": metrics(y[test], a[test], groups[test])}
    save("A", resA)
    print(f"== A: CV dogruluk {resA['cv']['dogruluk']:.3f} | TEST dogruluk {resA['test']['dogruluk']:.3f}")


if __name__ == "__main__":
    main()
