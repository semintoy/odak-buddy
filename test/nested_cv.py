"""Nested cross-validation: how much does choosing the window size on the same people inflate the score?

The window (single / 1 s / 2 s / 5 s) was chosen by looking at cross-validation scores of the same 13 dev
people that the reported accuracy comes from. Picking the best of several options on the same data
flatters the winner. Nested CV removes that:

  outer loop: split dev people into k groups; one group is held out
    inner loop: on the remaining people only, cross-validate every window and pick the best
    train the picked window on all remaining people, score it on the held-out group

The held-out people never influence the choice, so the pooled outer score is an honest estimate of
"choose a window by CV, then deploy it". Compared with the best non-nested score on the same outer
folds, the difference is the selection optimism. Person splits are repeated with different seeds,
because with 13 people the result depends on who lands in which fold.

Selection rule: highest accuracy. Two criteria: clean windows (as the window was originally chosen) and
live-like windows (no reset at label changes; see leak_check.py).

Reads veri_seti_olculer/odak_buddy_veri_seti.csv only; writes nothing.
Run from the repo root:  python test/nested_cv.py [--repeats 5]
"""
import argparse

import numpy as np

from leak_check import WINDOWS, load, resets, rf, window_feats


def person_folds(people, k, rng):
    """Random split of people into k groups (GroupKFold with a seed, works on any scikit-learn)."""
    return np.array_split(rng.permutation(people), k)


def acc(m, Xe, y, mask):
    return (m.predict(Xe[mask]) == y[mask]).mean()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=5, help="random person splits")
    ap.add_argument("--outer", type=int, default=4)
    ap.add_argument("--inner", type=int, default=3)
    a = ap.parse_args()

    X, y, kisi, oturum, _, t, test = load()
    dev = ~test
    people = np.array(sorted(set(kisi[dev])))
    names = list(WINDOWS)
    feats = {s: {n: window_feats(X, resets(oturum, t, s == "clean"), w) for n, w in WINDOWS.items()}
             for s in ("clean", "live")}
    Xfit = feats["clean"]   # models are always trained on clean windows, as the shipped model is

    print(f"{len(people)} dev people, outer {a.outer} x inner {a.inner} person folds, {a.repeats} repeats\n")
    rows = []   # per repeat: non-nested per window, nested per criterion
    for r in range(a.repeats):
        rng = np.random.default_rng(r)
        outer = person_folds(people, a.outer, rng)
        correct = {s: {n: 0 for n in names} for s in ("clean", "live")}     # non-nested, pooled
        nested = {crit: {s: 0 for s in ("clean", "live")} for crit in ("clean", "live")}
        picks = {crit: [] for crit in ("clean", "live")}
        total = 0
        for held in outer:
            te = dev & np.isin(kisi, held)
            tr_people = np.setdiff1d(people, held)
            tr = dev & np.isin(kisi, tr_people)
            total += te.sum()

            # inner CV on training people only -> score of each window under each criterion
            inner_score = {crit: {n: 0.0 for n in names} for crit in ("clean", "live")}
            for ih in person_folds(tr_people, a.inner, rng):
                ite = tr & np.isin(kisi, ih)
                itr = tr & ~np.isin(kisi, ih)
                for n in names:
                    m = rf().fit(Xfit[n][itr], y[itr])
                    for crit in ("clean", "live"):
                        inner_score[crit][n] += acc(m, feats[crit][n], y, ite) * ite.sum()

            chosen = {crit: max(names, key=lambda k: inner_score[crit][k]) for crit in ("clean", "live")}
            for crit in chosen:
                picks[crit].append(chosen[crit])

            # outer fits: every window on all training people (gives both non-nested and nested scores)
            for n in names:
                m = rf().fit(Xfit[n][tr], y[tr])
                score = {s: acc(m, feats[s][n], y, te) * te.sum() for s in ("clean", "live")}
                for s in ("clean", "live"):
                    correct[s][n] += score[s]
                    for crit in ("clean", "live"):
                        if chosen[crit] == n:
                            nested[crit][s] += score[s]

        non = {s: {n: correct[s][n] / total for n in names} for s in correct}
        nes = {c: {s: nested[c][s] / total for s in nested[c]} for c in nested}
        rows.append((non, nes))
        print(f"repeat {r}: picked by clean CV {picks['clean']}, by live CV {picks['live']}")
        for s in ("clean", "live"):
            best = max(names, key=lambda k: non[s][k])
            print(f"  {s:5} non-nested " + "  ".join(f"{n} {non[s][n]:.3f}" for n in names)
                  + f"  | best-of-4 {non[s][best]:.3f} ({best})")
        print(f"  nested, chosen by clean CV: clean {nes['clean']['clean']:.3f}  live {nes['clean']['live']:.3f}")
        print(f"  nested, chosen by live CV : clean {nes['live']['clean']:.3f}  live {nes['live']['live']:.3f}\n")

    def stat(v):
        v = np.array(v)
        return f"{v.mean():.3f} (range {v.min():.3f}-{v.max():.3f})"

    print("== Summary over repeats (pooled accuracy on held-out dev people)")
    for s in ("clean", "live"):
        print(f"  scored {s}:")
        for n in names:
            print(f"    fixed {n:6}                 {stat([non[s][n] for non, _ in rows])}")
        print(f"    best-of-4 (optimistic)       {stat([max(non[s].values()) for non, _ in rows])}")
        for c in ("clean", "live"):
            print(f"    nested, chosen by {c:5} CV   {stat([nes[c][s] for _, nes in rows])}")
        opt = [max(non[s].values()) - nes["clean"][s] for non, nes in rows]
        print(f"    selection optimism (best-of-4 - nested by clean CV): "
              f"{np.mean(opt) * 100:+.1f} pts (range {min(opt) * 100:+.1f} to {max(opt) * 100:+.1f})")


if __name__ == "__main__":
    main()
