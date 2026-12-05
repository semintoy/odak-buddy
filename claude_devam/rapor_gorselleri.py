"""Rapor icin sekilleri uretir -> claude_devam/rapor_gorseller/
Kullanim (proje klasorunde): python claude_devam/rapor_gorselleri.py   (yalniz akis semalari: --diyagram)
Ornek kare: logs_deneme/session_20261202_151524 (ilk test) kullanilir.
"""
import glob
import sys
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "rapor_gorseller"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT))
plt.rcParams["font.family"] = "DejaVu Sans"


def _box(ax, x, y, w, h, text, color, size=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=color, ec="#333", lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size,
            fontweight="bold" if bold else "normal")


def _arrow(ax, x1, y1, x2, y2, text="", dashed=False):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="->", lw=1.4, color="#333", ls="--" if dashed else "-"))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, text, ha="center", fontsize=7.5, color="#555")


def genel_akis():
    """Projenin tamami: veri toplama -> kalite kontrol -> egitim -> degerlendirme -> canli sistem."""
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=150)
    ax.set_xlim(0, 11); ax.set_ylim(0, 6.2); ax.axis("off")
    lanes = [(4.25, "1. VERİ SETİ ÇEKME (laptop)", "#dde8f5"),
             (2.15, "2. MODEL ÖĞRENME (laptop)", "#fff2cc"),
             (0.05, "3. CANLI SİSTEM (laptop / Raspberry Pi)", "#e2f0d9")]
    for y, title, col in lanes:
        ax.add_patch(FancyBboxPatch((0.05, y), 10.9, 1.9, boxstyle="round,pad=0.02", fc=col, ec="none", alpha=0.45))
        ax.text(0.2, y + 1.72, title, fontsize=9, fontweight="bold", color="#333")
    w, h = 1.85, 1.05
    # 1. veri seti
    y = 4.45
    _box(ax, 0.25, y, w, h, "30 sn kalibrasyon\nekran + klavye\ntaranır", "white")
    _box(ax, 2.4, y, w, h, "Etiket paneli\nkişi .1. .2. .3. .4.\nile etiketler", "white")
    _box(ax, 4.55, y, w, h, "Kayıt\nölçümler (5/sn) +\nfotoğraf + 478 nokta", "white")
    _box(ax, 6.7, y, w, h, "Kalite kontrol\n.9. silme, kare inceleme,\nLaplacian netlik", "white")
    _box(ax, 8.85, y, 1.95, h, "Veri seti\n19 kişi, 19.186 satır,\n6.604 fotoğraf", "#bcd3ee", bold=True)
    for x in (2.1, 4.25, 6.4, 8.55):
        _arrow(ax, x, y + h / 2, x + 0.3, y + h / 2)
    # 2. egitim
    y = 2.35
    _box(ax, 0.25, y, w, h, "Kişi bazında bölme\n3 test kişisi ayrı,\n16 kişide 4 katlı", "white")
    _box(ax, 2.4, y, w, h, "Öznitelikler\nklasik GI (B), MediaPipe\n(C), ham kare (D)", "white")
    _box(ax, 4.55, y, w, h, "Eğitim\nA kurallar, B SVM, C RF,\nD CNN, C2sn RF", "white")
    _box(ax, 6.7, y, w, h, "Değerlendirme\ndoğruluk, makro F1,\nkarışıklık matrisi", "white")
    _box(ax, 8.85, y, 1.95, h, "En iyi model: C2sn\nson 2 sn + RF\ndoğrulama %93,1", "#f6dc8e", bold=True)
    for x in (2.1, 4.25, 6.4, 8.55):
        _arrow(ax, x, y + h / 2, x + 0.3, y + h / 2)
    _arrow(ax, 9.8, 4.45, 9.8, 3.42, "")
    ax.text(9.9, 3.9, "veri", fontsize=7.5, color="#555")
    # 3. canli
    y = 0.25
    _box(ax, 0.25, y, w, h, "Kamera\n640×480", "white")
    _box(ax, 2.4, y, w, h, "MediaPipe + YOLO\n13 ölçüm\n(bakış, baş, göz, telefon)", "white")
    _box(ax, 4.55, y, w, h, "Son 2 sn penceresi\nort., std, değişim\n(52 öznitelik)", "white")
    _box(ax, 6.7, y, w, h, "C2sn modeli\nsaniyede 5 karar", "white")
    _box(ax, 8.85, y, 1.95, h, "Yüz ifadesi\ngülen / kızgın /\nşaşkın", "#b6d7a8", bold=True)
    for x in (2.1, 4.25, 6.4, 8.55):
        _arrow(ax, x, y + h / 2, x + 0.3, y + h / 2)
    _arrow(ax, 9.8, 2.35, 9.8, 1.32, "")
    ax.text(9.9, 1.8, "model", fontsize=7.5, color="#555")
    plt.tight_layout(); fig.savefig(OUT / "sekil0_genel_akis.png"); plt.close(fig)


def pipeline():
    """Canli sistemin bir karesi: kamera -> olcumler -> karar -> ekran (ve panelde kayit)."""
    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=150)
    ax.set_xlim(0, 11); ax.set_ylim(0, 5.2); ax.axis("off")
    _box(ax, 0.1, 2.2, 1.5, 0.9, "Kamera\n640x480 BGR\n(Picamera2 /\nOpenCV DSHOW)", "#dde8f5")
    _box(ax, 2.1, 3.4, 2.2, 1.2, "MediaPipe\nFace Landmarker\n478 nokta + iris\n52 blendshape\n4x4 dönüşüm matrisi", "#e2f0d9")
    _box(ax, 2.1, 0.6, 2.2, 1.2, "YOLO11n (ONNX)\nayrı iş parçacığı\nkişi + cep telefonu\n(yalnızca katılımcı)", "#fde9d9")
    _box(ax, 4.8, 2.0, 2.0, 1.6, "13 ölçüm\nbaş açıları\niris → göz açısı\nbakış = baş + göz\ngöz kapalı / aşağı\ntelefon, kişi var", "#e2f0d9")
    _box(ax, 7.2, 3.3, 1.8, 1.2, "C2sn modeli\nson 2 sn penceresi\n+ Random Forest", "#fff2cc")
    _box(ax, 7.2, 2.1, 1.8, 0.95, "Kurallar (A)\n30 sn kalibrasyon\n(karşılaştırma için)", "#f3f3f3", size=8)
    _box(ax, 9.35, 3.4, 1.55, 1.0, "Ekran\nyüz ifadesi", "#ede7f6")
    _box(ax, 7.2, 0.2, 1.8, 1.1, "Etiket paneli\n.1. .2. .3. .4.\n(gerçek etiket)", "#f4cccc")
    _box(ax, 9.35, 0.6, 1.55, 1.5, "Kayıt (yalnızca\npanelde)\nCSV + JPG +\n.npy + .json", "#ede7f6", size=8)
    _arrow(ax, 1.6, 2.9, 2.1, 3.9); _arrow(ax, 1.6, 2.4, 2.1, 1.3)
    _arrow(ax, 4.3, 3.9, 4.8, 3.2); _arrow(ax, 4.3, 1.3, 4.8, 2.4)
    _arrow(ax, 6.8, 3.2, 7.2, 3.8); _arrow(ax, 6.8, 2.65, 7.2, 2.6)
    _arrow(ax, 9.0, 3.9, 9.35, 3.9)
    _arrow(ax, 6.8, 2.05, 9.35, 1.55, dashed=True); _arrow(ax, 9.0, 0.75, 9.35, 1.0)
    plt.tight_layout(); fig.savefig(OUT / "sekil1_akis.png"); plt.close(fig)


def iris_geometry():
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6), dpi=150)
    ax = axs[0]; ax.set_aspect("equal"); ax.axis("off"); ax.set_title("Göz görüntüsünde ölçüm", fontsize=10)
    t = np.linspace(0, np.pi, 50)
    ax.plot(np.cos(t) * 3, np.sin(t) * 1.1, "k-"); ax.plot(np.cos(t) * 3, -np.sin(t) * 1.1, "k-")
    ax.add_patch(Circle((0.9, 0), 0.75, fc="#7aa6d6", ec="k")); ax.plot(0.9, 0, "k.", ms=8)
    ax.plot([-3, 3], [0, 0], "r--", lw=0.8); ax.plot([-3, 3], [0, 0], "ro")
    ax.annotate("", xy=(0.9, -1.6), xytext=(0, -1.6), arrowprops=dict(arrowstyle="<->"))
    ax.text(0.45, -1.95, "d (iris kayması)", ha="center", fontsize=8)
    ax.annotate("", xy=(3, 1.7), xytext=(-3, 1.7), arrowprops=dict(arrowstyle="<->"))
    ax.text(0, 1.95, "W (göz köşeleri arası)", ha="center", fontsize=8)
    ax.text(-3.2, -0.45, "köşe 33", fontsize=7); ax.text(2.4, -0.45, "köşe 133", fontsize=7)
    ax.set_xlim(-4, 4); ax.set_ylim(-2.3, 2.3)
    ax = axs[1]; ax.set_aspect("equal"); ax.axis("off"); ax.set_title("Göz küresi modeli (üstten)", fontsize=10)
    ax.add_patch(Circle((0, 0), 1.2, fc="none", ec="k"))
    th = np.radians(25)
    ax.plot([0, 1.2 * np.sin(th)], [0, 1.2 * np.cos(th)], "b-"); ax.plot([0, 0], [0, 1.2], "k--", lw=0.8)
    ax.text(0.15, 0.45, "θ", fontsize=11)
    ax.text(0, -1.6, "θ = asin(d / R),  d/W = u  →  θ = asin(u · W/R)\nW ≈ 30 mm, R ≈ 12 mm  →  EYE_GAIN = W/R ≈ 2.5",
            ha="center", fontsize=8)
    ax.set_xlim(-2.5, 2.5); ax.set_ylim(-2.1, 1.7)
    plt.tight_layout(); fig.savefig(OUT / "sekil2_iris.png"); plt.close(fig)


def sample_frames():
    import faces, overlay, panel
    from focus_detector import FocusDetector
    files = sorted(glob.glob(str(ROOT / "logs_deneme/session_20261202_151524/frames/*/*.jpg")))
    if not files:
        print("ornek kare yok, atlandi"); return
    det = FocusDetector(use_yolo=True)
    import time
    picks = [files[5], next((p for p in files if "SAGA" in p), files[-1])]
    outs = []
    for i, p in enumerate(picks):
        img = cv2.imread(p)
        for k in range(8):   # YOLO is parcacigi sonuc uretsin
            f = det.process(img, 1000 * (i * 10 + k + 1)); time.sleep(0.15)
        outs.append((img, f))
    det.close()
    for i, (img, f) in enumerate(outs):
        cv2.imwrite(str(OUT / f"sekil3_landmark_{i + 1}.png"), overlay.annotate(img, f))
    img, f = outs[0]
    c = np.zeros((720, 1280, 3), np.uint8)
    faces.compose(c, overlay.annotate(img, f), True, face=("happy", ".1. ODAKLI CALISIYOR | bolum 1 | KAYIT 12 sn"))
    panel._legend(c)
    cv2.putText(c, "katilimci K01   |   .1. odakli 3:12  .2. dikkat 1:05  .3. asagi 0:58  .4. yok 0:31",
                (15, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (190, 190, 190), 1, cv2.LINE_AA)
    cv2.imwrite(str(OUT / "sekil4_panel.png"), c)


if __name__ == "__main__":
    import sys as _s
    genel_akis(); pipeline()
    if "--diyagram" not in _s.argv:   # ornek kareler gercek yuz icerir, istenirse yeniden uretilir
        iris_geometry(); sample_frames()
    print("sekiller:", sorted(p.name for p in OUT.glob("*.png")))
