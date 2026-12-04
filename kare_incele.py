"""Kare inceleme: bir kaydin fotograflarini tek tek gezip hatali olanlari isaretleyip silme.

Kullanim:  python kare_incele.py K011                (once supheli kareler: program etikete uymuyor
                                                     ya da kare bulanik olabilir - Laplacian varyansi)
           python kare_incele.py K011 --hepsi        (tum kareler)
           python kare_incele.py K011 --bolum 4      (sadece 4. bolum)

Tuslar (pencere seciliyken):
  D / sag ok    : sonraki kare          A / sol ok : onceki kare
  X / BOSLUK    : bu kareyi SIL olarak isaretle / isareti kaldir
  W / S         : 10 kare ileri / geri
  ESC           : bitir -> isaretlenenler silinir (logs_silinen/ klasorune; geri alinabilir)
  Q             : hicbir sey silmeden cik

Kamera KULLANILMAZ; pencereyi istedigin gibi kapatabilirsin (isaretler kaydedilmez).
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import veri_yonet as vy  # noqa: E402
from egitim.ozellikler import NETLIK_ESIK, netlik  # noqa: E402

LEFT, RIGHT = {2424832, 65361, ord("a"), ord("A")}, {2555904, 65363, ord("d"), ord("D")}
COLORS = {"ODAKLI": (80, 200, 80), "DIKKAT_DAGINIK": (60, 60, 230), "DIKKAT_DAGINIK_ASAGI": (60, 60, 230),
          "KISI_YOK": (40, 200, 240)}
PROG = {"ODAKLI": "ODAKLI", "SAGA_BAKIYOR": "DIKKAT_DAGINIK", "SOLA_BAKIYOR": "DIKKAT_DAGINIK",
        "YUZ_DONUK": "DIKKAT_DAGINIK", "ASAGI_BAKIYOR": "DIKKAT_DAGINIK_ASAGI", "KISI_YOK": "KISI_YOK"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("oturum")
    ap.add_argument("--hepsi", action="store_true", help="tum kareler (varsayilan: once supheliler)")
    ap.add_argument("--bolum", type=int)
    a = ap.parse_args()
    sess = vy.find(a.oturum, latest_ok=True)
    _, rows = vy.read_rows(sess)
    frames = []
    for r in rows:
        if not r.get("image_file") or r.get("gecerli") == "0":
            continue
        if a.bolum and r["gorev_no"] != str(a.bolum):
            continue
        p = sess / r["image_file"]
        if p.exists():
            r["_uymuyor"] = PROG.get(r["detay"], r["etiket"]) != r["elle_etiket"]
            frames.append((p, r))
    if not frames:
        sys.exit("Gosterilecek kare yok.")
    # Bulaniklik (Laplacian varyansi): yalnizca yuzlu karelerde, kaydin kendi ortancasina gore
    for p, r in frames:
        if r.get("face_present") == "1":
            r["_netlik"] = float(r["netlik"]) if r.get("netlik") else netlik(cv2.imread(str(p)))
    vals = [r["_netlik"] for _, r in frames if "_netlik" in r]
    med = float(np.median(vals)) if vals else 0.0
    for _, r in frames:
        r["_goreli"] = r["_netlik"] / med if ("_netlik" in r and med) else None
        r["_bulanik"] = r["_goreli"] is not None and r["_goreli"] < NETLIK_ESIK
        r["_supheli"] = r["_uymuyor"] or r["_bulanik"]
    if not a.hepsi:
        sus = [f for f in frames if f[1]["_supheli"]]
        rest = [f for f in frames if not f[1]["_supheli"]]
        frames = sus + rest
        nb = sum(1 for _, r in sus if r["_bulanik"])
        print(f"{len(sus)} supheli kare once gosteriliyor ({nb} tanesi bulanik olabilir), sonra kalan {len(rest)} kare.")
    marked, i = set(), 0
    win = f"Kare inceleme - {sess.name}"
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win, 1100, 860)
    while True:
        p, r = frames[i]
        img = cv2.imread(str(p))
        img = cv2.resize(img, (960, 720))
        bar = np.full((140, 960, 3), 30, np.uint8)
        lab = r["elle_etiket"]
        cv2.putText(bar, f"{r['kisi']} | bolum {r['gorev_no']} | kare {i + 1}/{len(frames)} | {p.name}",
                    (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (220, 220, 220), 1, cv2.LINE_AA)
        cv2.putText(bar, f"ETIKET: {r['elle_etiket_no']} {lab}", (12, 68), cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                    COLORS.get(lab, (255, 255, 255)), 2, cv2.LINE_AA)
        cv2.putText(bar, f"program: {r['detay']}{'  (UYMUYOR)' if r['_uymuyor'] else ''}", (520, 58),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255) if r["_uymuyor"] else (150, 150, 150), 1, cv2.LINE_AA)
        if r["_goreli"] is not None:
            cv2.putText(bar, f"netlik: %{r['_goreli'] * 100:.0f}{'  BULANIK OLABILIR' if r['_bulanik'] else ''}",
                        (520, 86), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                        (0, 200, 255) if r["_bulanik"] else (150, 150, 150), 1, cv2.LINE_AA)
        cv2.putText(bar, f"D/sag: sonraki  A/sol: onceki  X: SIL isaretle  W/S: 10 kare  ESC: bitir ({len(marked)} isaretli)  Q: iptal",
                    (12, 115), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (170, 170, 170), 1, cv2.LINE_AA)
        if p in marked:
            cv2.rectangle(img, (0, 0), (959, 719), (0, 0, 255), 12)
            cv2.putText(img, "SILINECEK", (330, 380), cv2.FONT_HERSHEY_SIMPLEX, 2.2, (0, 0, 255), 5, cv2.LINE_AA)
        cv2.imshow(win, np.vstack([bar, img]))
        k = cv2.waitKeyEx(0)
        if k == -1 or cv2.getWindowProperty(win, cv2.WND_PROP_VISIBLE) < 1:
            print("Pencere kapatildi, hicbir sey silinmedi.")
            return
        if k in RIGHT:
            i = min(i + 1, len(frames) - 1)
        elif k in LEFT:
            i = max(i - 1, 0)
        elif k in (ord("w"), ord("W")):
            i = min(i + 10, len(frames) - 1)
        elif k in (ord("s"), ord("S")):
            i = max(i - 10, 0)
        elif k in (ord("x"), ord("X"), 32):
            marked.symmetric_difference_update({p})
            i = min(i + 1, len(frames) - 1)
        elif k in (ord("q"), ord("Q")):
            print("Iptal: hicbir sey silinmedi.")
            break
        elif k == 27:
            if marked:
                done = vy.delete_frames(sess, [m.name for m in marked], "kare incelemede silindi")
                print(f"{len(done)} kare silindi (logs_silinen/ klasorune). Geri almak icin: "
                      f"python veri_yonet.py kare-geri {sess.name} <kare.jpg>")
            else:
                print("Isaretli kare yok, hicbir sey silinmedi.")
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
