"""Modellerin (A, B, B+K, C, C+K, D) sonuclarini karsilastirir: tablolar, karisiklik matrisleri, grafikler.

Kullanim: python egitim/sonuc_raporu.py
Cikti:    egitim/sonuclar/ozet.md, karsilastirma.png, karisiklik_matrisleri.png, kisi_dogruluk.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "egitim" / "sonuclar"
MODELS = {"A": "A. Kurallar", "B": "B. Klasik GI + SVM", "BK": "B+K (kalibrasyonlu)",
          "C": "C. MediaPipe + RF", "CK": "C+K (kalibrasyonlu)", "D": "D. CNN (MobileNetV3)"}
SHORT = ["ODAKLI", "DIKKAT", "ASAGI", "YOK"]
plt.rcParams["font.family"] = "DejaVu Sans"


def e2e_ms(k, hiz):
    """Bir kare icin uctan uca sure: A/B/C once MediaPipe'a ihtiyac duyar, D duymaz."""
    if not hiz:
        return float("nan")
    mp = hiz.get("mediapipe_ms", 0)
    b = mp + hiz.get("B_oznitelik_ms", 0) + hiz.get("B_tahmin_ms", 0)
    c = mp + hiz.get("C_oznitelik_ms", 0) + hiz.get("C_tahmin_ms", 0)
    return {"A": mp, "B": b, "BK": b, "C": c, "CK": c, "D": hiz.get("D_onnx_opencv_ms", float("nan"))}[k]


def load():
    out = {}
    for k in MODELS:
        p = S / f"metrikler_{k}.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            if "cv" in d and d["cv"].get("n", 0) > 1000:   # tamamlanmamis (deneme) egitimleri gosterme
                out[k] = d
    return out


def table(m, part, hiz):
    lines = [f"| Model | Dogruluk | Makro F1 | ODAKLI F1 | DIKKAT F1 | ASAGI F1 | YOK F1 | 3 sinif dogruluk | ms/kare |",
             "|---|---|---|---|---|---|---|---|---|"]
    for k, d in m.items():
        r = d[part]
        lines.append(f"| {MODELS[k]} | {r['dogruluk']:.3f} | {r['makro_f1']:.3f} | " +
                     " | ".join(f"{v:.3f}" for v in r["sinif_f1"].values()) +
                     f" | {r['dogruluk_3sinif']:.3f} | {e2e_ms(k, hiz):.1f} |")
    return lines


def main():
    m = load()
    keys = list(m)
    hp = S / "hiz.json"
    hiz = json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else {}
    tk = json.loads((ROOT / "egitim/veri/test_kisileri.json").read_text(encoding="utf-8"))["test_kisileri"]
    first = m[keys[0]]
    lines = [f"## Dogrulama: gelistirme seti, 4 katli kisi bazinda capraz dogrulama ({first['cv']['n']} ornek)", ""]
    lines += table(m, "cv", hiz)
    lines += ["", f"## Test: ayrilmis kisiler {', '.join(tk)} ({first['test']['n']} ornek), gelistirme setiyle egitilen son model", ""]
    lines += table(m, "test", hiz)
    people = sorted(set(first["cv"]["kisi_dogruluk"]) | set(first["test"]["kisi_dogruluk"]))
    lines += ["", "## Kisi bazinda dogruluk (kisi egitimde yokken; * = test kisisi)", "",
              "| Model | " + " | ".join(p + ("*" if p in tk else "") for p in people) + " |",
              "|---|" + "---|" * len(people)]
    for k in keys:
        acc = {**m[k]["cv"]["kisi_dogruluk"], **m[k]["test"]["kisi_dogruluk"]}
        lines.append(f"| {MODELS[k]} | " + " | ".join(f"{acc[p]:.2f}" for p in people) + " |")
    (S / "ozet.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))

    # --- karsilastirma ---
    fig, ax = plt.subplots(figsize=(9, 4), dpi=150)
    x = np.arange(len(keys))
    for i, (name, part, key) in enumerate([("Dogrulama dogruluk", "cv", "dogruluk"),
                                           ("Dogrulama makro F1", "cv", "makro_f1"),
                                           ("Test dogruluk", "test", "dogruluk")]):
        vals = [m[k][part][key] for k in keys]
        bars = ax.bar(x + (i - 1) * 0.26, vals, 0.26, label=name)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.005, f"{v:.2f}", ha="center", fontsize=6.5)
    ax.set_xticks(x, [MODELS[k] for k in keys], fontsize=7)
    ax.set_ylim(0.5, 1.04)
    ax.set_ylabel("skor")
    ax.set_title("Model karsilastirmasi (kisi bazinda; test = hic gorulmemis 3 kisi)")
    ax.legend(fontsize=7, loc="lower right")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(S / "karsilastirma.png")
    plt.close(fig)

    # --- karisiklik matrisleri (dogrulama) ---
    n = len(keys)
    fig, axs = plt.subplots(2, (n + 1) // 2, figsize=(4 * ((n + 1) // 2), 7.6), dpi=150)
    for ax in axs.ravel()[n:]:
        ax.axis("off")
    for ax, k in zip(axs.ravel(), keys):
        cm = np.array(m[k]["cv"]["karisiklik"], float)
        cmn = cm / np.maximum(cm.sum(1, keepdims=True), 1)
        ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
        for i in range(4):
            for j in range(4):
                ax.text(j, i, f"{cmn[i, j]:.2f}\n({int(cm[i, j])})", ha="center", va="center", fontsize=7,
                        color="white" if cmn[i, j] > 0.6 else "black")
        ax.set_xticks(range(4), SHORT, fontsize=7)
        ax.set_yticks(range(4), SHORT, fontsize=7)
        ax.set_xlabel("tahmin", fontsize=8)
        ax.set_ylabel("gercek", fontsize=8)
        ax.set_title(MODELS[k], fontsize=9)
    plt.tight_layout()
    fig.savefig(S / "karisiklik_matrisleri.png")
    plt.close(fig)

    # --- kisi bazinda ---
    fig, ax = plt.subplots(figsize=(11, 3.8), dpi=150)
    xp = np.arange(len(people))
    w = 0.8 / len(keys)
    for i, k in enumerate(keys):
        acc = {**m[k]["cv"]["kisi_dogruluk"], **m[k]["test"]["kisi_dogruluk"]}
        ax.bar(xp + (i - (len(keys) - 1) / 2) * w, [acc[p] for p in people], w, label=MODELS[k])
    ax.set_xticks(xp, [p + ("*" if p in tk else "") for p in people], fontsize=8)
    ax.set_ylim(0.3, 1.04)
    ax.set_ylabel("dogruluk")
    ax.set_title("Her kisi icin dogruluk (kisi egitimde yokken; * = test kisisi)")
    ax.legend(fontsize=6.5, ncol=3)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(S / "kisi_dogruluk.png")
    plt.close(fig)
    print("\ngrafikler:", S)


if __name__ == "__main__":
    main()
