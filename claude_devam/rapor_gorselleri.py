"""Rapor icin sekilleri uretir -> claude_devam/rapor_gorseller/
Kullanim (proje klasorunde): python claude_devam/rapor_gorselleri.py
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


def pipeline():
    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=150)
    ax.set_xlim(0, 11); ax.set_ylim(0, 5.2); ax.axis("off")
    def box(x, y, w, h, text, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=color, ec="#333", lw=1))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.5, wrap=True)
    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.3, color="#333"))
    box(0.1, 2.2, 1.5, 0.9, "Kamera\n640x480 BGR\n(Picamera2 /\nOpenCV DSHOW)", "#dde8f5")
    box(2.1, 3.4, 2.2, 1.2, "MediaPipe\nFace Landmarker\n478 nokta + iris\n52 blendshape\n4x4 dönüşüm matrisi", "#e2f0d9")
    box(2.1, 0.6, 2.2, 1.2, "YOLO11n (COCO)\nayrı iş parçacığı\nkişi + cep telefonu\nkutuları", "#fde9d9")
    box(4.8, 3.4, 2.1, 1.2, "Öznitelikler\nbaş açısı (yaw/pitch)\niris → göz açısı\nbakış = baş + göz\ngöz kapalı / aşağı", "#e2f0d9")
    box(4.8, 0.6, 2.1, 1.2, "YOLO bilgisi\ntelefon güveni\nkişi sayısı", "#fde9d9")
    box(7.3, 2.0, 1.7, 1.4, "Kurallar +\n30 sn kalibrasyon\n(odaklı bölge)\n+ 1 sn yumuşatma", "#fff2cc")
    box(9.3, 3.3, 1.6, 1.1, "Ekran\nyüz ifadesi +\nlandmark çizimi", "#ede7f6")
    box(9.3, 1.0, 1.6, 1.4, "Etiketli veri\nCSV + JPG +\nlandmark .npy +\nYOLO .json", "#ede7f6")
    box(7.3, 0.1, 1.7, 0.9, "Etiket paneli\n.1. .2. .3. .4.\n(elle etiket)", "#f4cccc")
    arrow(1.6, 2.9, 2.1, 3.9); arrow(1.6, 2.4, 2.1, 1.3)
    arrow(4.3, 4.0, 4.8, 4.0); arrow(4.3, 1.2, 4.8, 1.2)
    arrow(6.9, 3.9, 7.3, 3.0); arrow(6.9, 1.3, 7.3, 2.3)
    arrow(9.0, 3.0, 9.3, 3.8); arrow(9.0, 2.4, 9.3, 1.9); arrow(9.0, 0.6, 9.3, 1.3)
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
    pipeline(); iris_geometry(); sample_frames()
    print("sekiller:", sorted(p.name for p in OUT.glob("*.png")))
