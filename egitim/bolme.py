"""Egitim / test bolmesi (kisi bazinda).

- TEST seti: kisilerin ~%20'si (16 kiside 3 kisi) EN BASTA ayrilir ve egitim sirasinda hic
  kullanilmaz. Secim sabit tohumla (seed 42) rastgele yapilir ve egitim/veri/test_kisileri.json
  dosyasina yazilir; dosya varsa her zaman ayni kisiler kullanilir (yeni kisiler egitime girer).
- GELISTIRME (egitim) seti: kalan kisiler. Modeller burada 4 katli kisi bazinda capraz dogrulama
  (GroupKFold) ile karsilastirilir; model secimi bu sonuclara gore yapilir.
- Son olarak her model gelistirme setinin tamamiyla egitilip test setinde BIR KEZ olculur.
"""
import json
import random
from pathlib import Path

import numpy as np
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parent.parent
TEST_FILE = ROOT / "egitim" / "veri" / "test_kisileri.json"
TEST_FRAC, SEED, N_FOLDS = 0.20, 42, 4


def test_people(all_people):
    if TEST_FILE.exists():
        return json.loads(TEST_FILE.read_text(encoding="utf-8"))["test_kisileri"]
    people = sorted(all_people)
    n = max(1, round(len(people) * TEST_FRAC))
    chosen = sorted(random.Random(SEED).sample(people, n))
    TEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    TEST_FILE.write_text(json.dumps({"test_kisileri": chosen, "secim": f"seed {SEED}, %{int(TEST_FRAC * 100)}",
                                     "tum_kisiler": people}, ensure_ascii=False, indent=2), encoding="utf-8")
    return chosen


def split(groups):
    """groups: her ornegin kisi kodu. Donus: (dev_maskesi, test_maskesi, dev icinde katlar)."""
    groups = np.asarray(groups)
    test = np.isin(groups, test_people(set(groups)))
    dev = ~test
    dev_idx = np.where(dev)[0]
    folds = [(dev_idx[tr], dev_idx[te]) for tr, te in
             GroupKFold(n_splits=N_FOLDS).split(dev_idx, groups=groups[dev_idx])]
    return dev, test, folds
