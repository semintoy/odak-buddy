"""DENEY 2 - Tepki gecikmesi: pencere uzadikca model durum degisimine kac saniye gec tepki veriyor?

Kayitta etiket gecis anlari (hazirlik ve bolum sonu) atildigi icin gecis aninin gercek kaydi yok.
Taklit: tum kisilerin (her biri kendisini gormemis modelle) her oturumunda ARDISIK iki bolum uc uca eklenir (aradaki bosluk yok sayilir);
model gelistirme setiyle egitilir, yeni bolumun basindan itibaren tahminin yeni etikete gecip
en az 1 sn orada kalmasina kadar gecen sure olculur.

Kullanim: python egitim/deneyler/gecikme_deneyi.py
Cikti:    egitim/deneyler/sonuc_gecikme.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import egit_zaman as z  # noqa: E402  (canli modelle ayni hesap)

HZ = 5


def window_no_reset(X, w):
    """Ayni dizide bosluk/oturum sifirlamasi olmadan nedensel pencere (birlestirilmis bolumler icin)."""
    n = len(X)
    mean, std, diff = np.zeros_like(X), np.zeros_like(X), np.zeros_like(X)
    for i in range(n):
        a = max(0, i - w + 1)
        seg = X[a:i + 1]
        mean[i], std[i], diff[i] = seg.mean(0), seg.std(0), X[i] - X[a]
    return np.hstack([X, mean, std, diff])


def main():
    import csv
    with open(z.CSV, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    bolum = np.array([r["bolum"] for r in rows])
    X, y, kisi, oturum, t, test = z.load()
    dev = ~test
    res = {}
    for w, lab in ((1, "tek kare"), (5, "1 sn"), (10, "2 sn"), (25, "5 sn")):
        Xd = z.window_feats(X, oturum, t, w) if w > 1 else X
        # her kisi, kendisini GORMEMIS bir modelle: gelistirme kisileri 4 katli CV, test kisileri son model
        from sklearn.model_selection import GroupKFold
        di = np.where(dev)[0]
        plan = [(di[tr], set(kisi[di[te]])) for tr, te in GroupKFold(4).split(di, groups=kisi[di])]
        plan.append((di, set(kisi[test])))
        lags, never = [], 0
        for tr_idx, people in plan:
          m = z.rf().fit(Xd[tr_idx], y[tr_idx])
          for s in sorted(set(oturum[np.isin(kisi, list(people))])):
              idx = np.where(oturum == s)[0]
              segs = []
              for b in dict.fromkeys(bolum[idx]):
                  segs.append(idx[bolum[idx] == b])
              for a_idx, b_idx in zip(segs, segs[1:]):
                  if y[a_idx[0]] == y[b_idx[0]]:
                      continue
                  a_tail, b_head = a_idx[-30:], b_idx[:60]           # 6 sn once, 12 sn sonra
                  seq = X[np.concatenate([a_tail, b_head])]
                  F = window_no_reset(seq, w) if w > 1 else seq
                  p = m.predict(F)[len(a_tail):]
                  target = y[b_head[0]]
                  ok = p == target
                  hit = next((i for i in range(len(ok) - HZ) if ok[i:i + HZ].all()), None)
                  if hit is None:
                      never += 1
                  else:
                      lags.append(hit / HZ)
        res[lab] = {"gecis_sayisi": len(lags) + never, "medyan_gecikme_sn": float(np.median(lags)) if lags else None,
                    "ortalama_gecikme_sn": float(np.mean(lags)) if lags else None,
                    "yuzde90_gecikme_sn": float(np.percentile(lags, 90)) if lags else None, "12sn_icinde_gecemedi": never}
        print(f"{lab:9s} gecis {res[lab]['gecis_sayisi']:3d} | medyan {res[lab]['medyan_gecikme_sn']:.1f} sn | "
              f"ort {res[lab]['ortalama_gecikme_sn']:.1f} sn | %90 {res[lab]['yuzde90_gecikme_sn']:.1f} sn | gecemedi {never}", flush=True)
    (Path(__file__).resolve().parent / "sonuc_gecikme.json").write_text(json.dumps(res, indent=2, ensure_ascii=False),
                                                                       encoding="utf-8")


if __name__ == "__main__":
    main()
