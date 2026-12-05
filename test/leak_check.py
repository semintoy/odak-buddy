"""Leak and significance checks for the live model C2sn (13 measurements + time window, Random Forest).

Question: are the reported accuracies (C2sn 93.4% validation) real, or inflated by leakage or by an
evaluation setup that is easier than live use?

Checks
  1. Reproduce: same features, windows and person-grouped 4-fold CV as egitim/egit_zaman.py.
  2. Clean vs live-like windows. In the dataset every label change has a >= 3 s gap (setup time is not
     recorded, the tail is trimmed), and the window resets on gaps > 1 s. So no evaluated window ever
     contains two labels. Live, windows do straddle label changes. "live-like" scores the same models
     on windows that do not reset at label changes (reset only at a new session).
  3. Label-permutation test (leak test). Segment labels are shuffled within each person in the training
     folds; the model is scored on the true labels. With no leak it must fall to chance level.
  4. Per-person accuracy, bootstrap 95% CI over people, and paired Wilcoxon signed-rank tests between
     window sizes (one value per person, so people, not rows, are the unit).

Reads veri_seti_olculer/odak_buddy_veri_seti.csv only; writes nothing.
Run from the repo root:  python test/leak_check.py [--perm 20]
Needs numpy, scipy, scikit-learn (requirements.txt; scipy comes with scikit-learn).
"""
import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "veri_seti_olculer" / "odak_buddy_veri_seti.csv"
# Same 13 measurements, order and clipping as egitim/egit_zaman.py and the live canli.py.
F = ["yuz_var", "bakis_yaw", "bakis_pitch", "goz_yaw", "goz_pitch", "bas_yaw", "bas_pitch", "bas_roll",
     "goz_kirpma_sag", "goz_kirpma_sol", "gozle_asagi", "telefon_guveni", "katilimci_var"]
WINDOWS = {"single": 1, "1 s": 5, "2 s": 10, "5 s": 25}   # rows at 5 Hz
NO_PERSON = 4


def load():
    with open(CSV, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    X = np.array([[float(r[k] or 0) for k in F] for r in rows], np.float32)
    X[:, 1:8] = np.clip(X[:, 1:8], -90, 90)
    col = lambda k: np.array([r[k] for r in rows])
    return (X, col("etiket_no").astype(int), col("kisi"), col("oturum"), col("bolum"),
            col("zaman_sn").astype(float), col("test_kisisi") == "1")


def resets(oturum, t, at_gaps):
    """True where the window starts fresh. Training/egit_zaman: new session or gap > 1 s."""
    r = np.ones(len(t), bool)
    r[1:] = oturum[1:] != oturum[:-1]
    if at_gaps:
        r[1:] |= np.diff(t) > 1.0
    return r


def window_feats(X, reset, w):
    """[now, mean, std, now - oldest] over the last w rows (past only), as egit_zaman.window_feats."""
    mean, std, diff = np.zeros_like(X), np.zeros_like(X), np.zeros_like(X)
    start = 0
    for i in range(len(X)):
        if reset[i]:
            start = i
        seg = X[max(start, i - w + 1):i + 1]
        mean[i], std[i], diff[i] = seg.mean(0), seg.std(0), X[i] - seg[0]
    return np.hstack([X, mean, std, diff])


def rf():
    return RandomForestClassifier(n_estimators=100, min_samples_leaf=2, class_weight="balanced_subsample",
                                  n_jobs=-1, random_state=0)


def oof(Xtr, Xte_list, y_train, groups, idx, folds):
    """Out-of-fold predictions on idx rows; one fit per fold, scored on each test feature set."""
    preds = [np.zeros(len(y_train), int) for _ in Xte_list]
    for tr, te in folds:
        tr, te = idx[tr], idx[te]
        m = rf().fit(Xtr[tr], y_train[tr])
        for p, Xte in zip(preds, Xte_list):
            p[te] = m.predict(Xte[te])
    return preds


def per_person(y, pred, kisi, mask):
    people = sorted(set(kisi[mask]))
    return people, np.array([(pred[mask & (kisi == k)] == y[mask & (kisi == k)]).mean() for k in people])


def boot_ci(v, n=10000, seed=0):
    rng = np.random.default_rng(seed)
    means = rng.choice(v, (n, len(v))).mean(1)
    return np.percentile(means, [2.5, 97.5])


def shuffle_segments(y, kisi, bolum, rng):
    """Permute whole-segment labels within each person (keeps each person's label mix)."""
    ys = y.copy()
    for k in set(kisi):
        segs = sorted(set(bolum[kisi == k]))
        labs = [y[(kisi == k) & (bolum == s)][0] for s in segs]
        for s, lab in zip(segs, rng.permutation(labs)):
            ys[(kisi == k) & (bolum == s)] = lab
    return ys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--perm", type=int, default=20, help="label permutations for the leak test")
    a = ap.parse_args()

    X, y, kisi, oturum, bolum, t, test = load()
    dev = ~test
    idx = np.where(dev)[0]
    folds = list(GroupKFold(4).split(idx, groups=kisi[idx]))
    r_clean, r_live = resets(oturum, t, True), resets(oturum, t, False)

    ch = (oturum[1:] == oturum[:-1]) & (y[1:] != y[:-1])
    gaps = np.diff(t)[ch]
    print(f"Data: {len(y)} rows, {len(set(kisi))} people, {len(set(zip(kisi, bolum)))} segments; "
          f"dev {dev.sum()} rows / {len(set(kisi[dev]))} people")
    print(f"Label changes inside a session: {ch.sum()}, gap min {gaps.min():.1f} s, "
          f"changes with gap <= 1 s: {(gaps <= 1).sum()}  -> clean windows never mix two labels\n")

    # 1 + 2: clean vs live-like, per window size
    acc = {}
    print("== 1-2. Person-grouped 4-fold CV on dev people (model trained on clean windows, as shipped)")
    print(f"{'window':8} {'clean':>7} {'live-like':>10} {'live, no KISI_YOK':>18} {'per-person mean [95% CI]':>28}")
    for name, w in WINDOWS.items():
        Xc, Xl = window_feats(X, r_clean, w), window_feats(X, r_live, w)
        pc, pl = oof(Xc, [Xc, Xl], y, kisi, idx, folds)
        _, ac = per_person(y, pc, kisi, dev)
        _, al = per_person(y, pl, kisi, dev)
        acc[name] = {"clean": ac, "live": al}
        nk = dev & (y != NO_PERSON)
        lo, hi = boot_ci(al)
        print(f"{name:8} {(pc[dev] == y[dev]).mean():7.3f} {(pl[dev] == y[dev]).mean():10.3f} "
              f"{(pl[nk] == y[nk]).mean():18.3f} {al.mean():12.3f} [{lo:.3f}, {hi:.3f}]")

    # 4: Wilcoxon between window sizes, paired by person
    people, _ = per_person(y, y, kisi, dev)
    print(f"\n== 4. Paired Wilcoxon signed-rank, one accuracy per dev person (n={len(people)})")
    for setting in ("clean", "live"):
        for a_, b_ in (("single", "1 s"), ("1 s", "2 s"), ("2 s", "5 s")):
            d = acc[b_][setting] - acc[a_][setting]
            p = wilcoxon(acc[b_][setting], acc[a_][setting], zero_method="zsplit").pvalue
            print(f"  {setting:5} {b_:>6} vs {a_:6}: mean diff {d.mean() * 100:+5.1f} pts, "
                  f"better/worse/same {(d > 0).sum()}/{(d < 0).sum()}/{(d == 0).sum()}, p = {p:.4f}")
    print("\n  per-person live-like accuracy:")
    print("  " + " ".join(f"{k:>5}" for k in ["win"] + people))
    for name in WINDOWS:
        print("  " + f"{name:>5} " + " ".join(f"{v:5.2f}" for v in acc[name]["live"]))

    # 3: permutation leak test on the shipped setup (2 s, clean)
    print(f"\n== 3. Leak test: segment labels shuffled within person in training, {a.perm} permutations (2 s)")
    X2 = window_feats(X, r_clean, WINDOWS["2 s"])
    real = (oof(X2, [X2], y, kisi, idx, folds)[0][dev] == y[dev]).mean()
    rng = np.random.default_rng(0)
    null = []
    for i in range(a.perm):
        ys = shuffle_segments(y, kisi, bolum, rng)
        null.append((oof(X2, [X2], ys, kisi, idx, folds)[0][dev] == y[dev]).mean())
    null = np.array(null)
    maj = np.bincount(y[dev]).max() / dev.sum()
    print(f"  real labels {real:.3f} | shuffled: mean {null.mean():.3f}, max {null.max():.3f} "
          f"| majority-class share {maj:.3f} | permutation p = {(1 + (null >= real).sum()) / (1 + a.perm):.3f}")

    # Held-out test people, for completeness
    print("\n== Held-out test people (final model trained on all dev people)")
    for name in ("1 s", "2 s"):
        w = WINDOWS[name]
        Xc, Xl = window_feats(X, r_clean, w), window_feats(X, r_live, w)
        m = rf().fit(Xc[dev], y[dev])
        for setting, Xe in (("clean", Xc), ("live", Xl)):
            pr = m.predict(Xe[test])
            ppl, v = per_person(y[test], pr, kisi[test], np.ones(test.sum(), bool))
            print(f"  {name} {setting:5}: {(pr == y[test]).mean():.3f}  "
                  + ", ".join(f"{k} {x:.2f}" for k, x in zip(ppl, v)))


if __name__ == "__main__":
    main()
