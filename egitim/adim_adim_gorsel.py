"""Model B'nin klasik goruntu isleme adimlarini tek bir karede gorsellestirir
(ogrenmek, rapor ve sunum icin).

Kullanim: python egitim/adim_adim_gorsel.py [fotograf.jpg]
Cikti:    egitim/sonuclar/B_adim_adim.png
"""
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "egitim"))
import ozellikler as oz  # noqa: E402

FONT = cv2.FONT_HERSHEY_SIMPLEX


def tile(img, title, size=(320, 240)):
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    t = cv2.resize(img, size, interpolation=cv2.INTER_NEAREST if img.shape[0] < 100 else cv2.INTER_AREA)
    t = cv2.copyMakeBorder(t, 28, 4, 4, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.putText(t, title, (6, 20), FONT, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    return t


def hog_image(gray, cell=8, bins=9):
    """HOG'u gorsellestir: her hucrede baskin gradyan yonlerini cizgi olarak ciz."""
    g = cv2.resize(gray, (gray.shape[1] * 4, gray.shape[0] * 4))
    gx = cv2.Sobel(gray.astype(np.float32), cv2.CV_32F, 1, 0)
    gy = cv2.Sobel(gray.astype(np.float32), cv2.CV_32F, 0, 1)
    mag, ang = cv2.cartToPolar(gx, gy, angleInDegrees=True)
    ang %= 180
    out = np.zeros((g.shape[0], g.shape[1], 3), np.uint8)
    for y in range(0, gray.shape[0] - cell + 1, cell):
        for x in range(0, gray.shape[1] - cell + 1, cell):
            m, a = mag[y:y + cell, x:x + cell], ang[y:y + cell, x:x + cell]
            hist = np.bincount((a // (180 / bins)).astype(int).ravel() % bins, m.ravel(), bins)
            cx, cy = (x + cell / 2) * 4, (y + cell / 2) * 4
            for b, v in enumerate(hist / (hist.max() + 1e-6)):
                th = np.radians(b * 180 / bins + 90)
                dx, dy = np.cos(th) * cell * 2 * v, np.sin(th) * cell * 2 * v
                cv2.line(out, (int(cx - dx), int(cy - dy)), (int(cx + dx), int(cy + dy)),
                         (int(255 * v),) * 3, 1, cv2.LINE_AA)
    return out


def main():
    if len(sys.argv) > 1:
        img_p = Path(sys.argv[1])
    else:
        import csv
        rows = [r for r in csv.DictReader(open(ROOT / "egitim/veri/ornekler.csv", encoding="utf-8"))
                if r["yuz"] == "1" and r["etiket"] == "1"]
        img_p = ROOT / rows[len(rows) // 3]["dosya"]
    frame = cv2.imread(str(img_p))
    lm = np.load(img_p.with_suffix(".npy"))
    d = {}
    f = oz.features_B(frame, lm, debug=d)
    pts = oz.to_pixels(lm, frame.shape)

    # 1 ham, 2 gri+CLAHE
    raw = frame.copy()
    gray_plain = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # 3 solvePnP: eksenleri ciz
    pose = frame.copy()
    yaw, pitch, roll = d["poz"]
    for i in [oz.NOSE, oz.CHIN, oz.EYE_OUT_R, oz.EYE_OUT_L, oz.MOUTH_R, oz.MOUTH_L]:
        cv2.circle(pose, tuple(pts[i].astype(int)), 4, (0, 255, 255), -1)
    n = pts[oz.NOSE]
    L = 80
    cv2.arrowedLine(pose, tuple(n.astype(int)), (int(n[0] + np.sin(np.radians(yaw)) * L),
                    int(n[1] + np.sin(np.radians(pitch)) * L)), (0, 165, 255), 3, tipLength=0.25)
    cv2.putText(pose, f"yaw {yaw:+.0f} pitch {pitch:+.0f} roll {roll:+.0f}", (8, 24), FONT, 0.7, (0, 255, 255), 2)
    # 4 EAR noktalari
    ear = frame.copy()
    for idx in (oz.EAR_R, oz.EAR_L):
        p = pts[idx].astype(int)
        for a, b in ((0, 3), (1, 5), (2, 4)):
            cv2.line(ear, tuple(p[a]), tuple(p[b]), (0, 255, 0), 1)
        for q in p:
            cv2.circle(ear, tuple(q), 2, (0, 0, 255), -1)
    x0, y0 = pts[oz.EYE_R].min(0).astype(int) - 30
    x1, y1 = pts[oz.EYE_L].max(0).astype(int) + 30
    ear = ear[max(y0, 0):y1, max(x0, 0):x1]
    cv2.putText(ear, f"EAR {d['ear'][0]:.2f} / {d['ear'][1]:.2f}", (4, 16), FONT, 0.5, (0, 255, 0), 1)
    # 5 goz bebegi adimlari (sag goz)
    roi, mask, pd = d["goz_sag"], d["maske_sag"], d["pupil_sag"]
    masked = np.where(mask > 0, roi, 255).astype(np.uint8)
    res = cv2.cvtColor(roi, cv2.COLOR_GRAY2BGR)
    if "kontur" in pd:
        cv2.drawContours(res, [pd["kontur"]], -1, (0, 0, 255), 1)
        cv2.circle(res, tuple(int(v) for v in pd["merkez"]), 2, (0, 255, 0), -1)
    # 6 LBP kodlari
    c = d["goz_sag"]
    lbp = np.zeros_like(c[1:-1, 1:-1])
    neigh = [c[:-2, :-2], c[:-2, 1:-1], c[:-2, 2:], c[1:-1, 2:], c[2:, 2:], c[2:, 1:-1], c[2:, :-2], c[1:-1, :-2]]
    for i, nb in enumerate(neigh):
        lbp |= ((nb.astype(np.int16) >= c[1:-1, 1:-1].astype(np.int16)).astype(np.uint8) << i)
    rows = [
        [tile(raw, "1. Ham kare"), tile(gray_plain, "2a. Gri ton"), tile(d["gri"], "2b. CLAHE + Gauss"),
         tile(pose, "3. solvePnP bas pozu")],
        [tile(d["hizali_yuz"], "4. Afin hizalanmis yuz"), tile(ear, "5. EAR (goz acikligi)"),
         tile(d["goz_seridi"], "6. Goz seridi (HOG girdisi)"), tile(hog_image(d["goz_seridi"]), "7. HOG gorsellestirme")],
        [tile(roi, "8. Goz ROI (CLAHE)"), tile(masked, "9. Goz maskesi"),
         tile(pd.get("ikili", np.zeros_like(roi)), f"10. Otsu esik {pd.get('esik', 0):.0f} + morfoloji"),
         tile(res, "11. Kontur + goz bebegi merkezi")],
        [tile(lbp, "12. LBP kodlari"),
         tile(cv2.applyColorMap(cv2.resize(d["hizali_yuz"], (96, 96)), cv2.COLORMAP_BONE), "13. Yuz (HOG 64x64 girdisi)"),
         tile(hog_image(cv2.resize(d["hizali_yuz"], (64, 64))), "14. Yuz HOG"),
         tile(np.full((240, 320, 3), 255, np.uint8), f"-> {f['geom'].size + 2}+756+1764+118 oznitelik -> PCA -> SVM")],
    ]
    out = np.vstack([np.hstack(r) for r in rows])
    p = ROOT / "egitim/sonuclar/B_adim_adim.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(p), out)
    print("yazildi:", p, "| kaynak:", img_p.name)


if __name__ == "__main__":
    main()
