"""Gercek veri setinden (logs/) egitim verisi hazirlar.

Her ornek = kaydedilmis bir fotograf (gecerli=1, elle etiketli). Cikti: egitim/veri/
  ornekler.csv        : kisi, oturum, bolum, dosya, etiket (1-4), ana etiket (3 sinif),
                        kural tabanli sistemin (A) tahmini
  ozellikler_B.npy    : klasik goruntu isleme oznitelikleri (2656 boyut)
  ozellikler_C.npy    : MediaPipe oznitelikleri (13 + 956 landmark)
  goruntuler_D.npy    : CNN icin kucultulmus kareler (168x224x3, uint8)
  ozellikler_KC.npy   : kisiye ozel kalibrasyona gore bagil acilar (MediaPipe) -> C+K
  ozellikler_KB.npy   : ayni, solvePnP bas acilariyla -> B+K

Kullanim (proje klasorunde): python egitim/veri_hazirla.py
"""
import csv
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "egitim"))
import config  # noqa: E402
from ozellikler import (C_SCALARS, features_B, features_C, features_K, kalibrasyon_ozeti,  # noqa: E402
                        stack_B)

OUT = ROOT / "egitim" / "veri"
D_SIZE = (224, 168)   # (genislik, yukseklik) CNN girisi; 4:3 korunur


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows_out, XB, XC, XD, KC, KB = [], [], [], [], [], []
    t0 = time.time()
    for sess in sorted(config.LOG_DIR.glob("session_*")):
        csv_p = sess / "labels.csv"
        if not csv_p.exists():
            continue
        info = json.loads((sess / "session_info.json").read_text(encoding="utf-8"))
        sweep = []
        for cp in sorted(sess.glob("calibration_*.csv"))[:1]:
            sweep = list(csv.DictReader(open(cp, encoding="utf-8")))
        calib = kalibrasyon_ozeti(info.get("calibration", {}), sweep) if sweep else None
        for r in csv.DictReader(open(csv_p, encoding="utf-8")):
            if r.get("gecerli", "1") != "1" or not r.get("elle_etiket") or not r.get("image_file"):
                continue
            img_p = sess / r["image_file"]
            if not img_p.exists():
                continue
            frame = cv2.imread(str(img_p))
            npy = img_p.with_suffix(".npy")
            lm = np.load(npy) if (r["face_present"] == "1" and npy.exists()) else None
            phone = float(r.get("phone_conf") or 0)
            person = float(r.get("person_count") or 0)
            fb = stack_B(features_B(frame, lm, phone, min(person, 1)))
            XB.append(fb)
            face = r["face_present"] == "1"
            KC.append(features_K(calib, float(r["gaze_yaw_deg"]), float(r["gaze_pitch_deg"]),
                                 float(r["yaw_deg"]), float(r["pitch_deg"]), float(r["look_down"]), face))
            pnp_yaw, pnp_pitch = float(fb[2]) * 90, float(fb[3]) * 90
            KB.append(features_K(calib, pnp_yaw, pnp_pitch, pnp_yaw, pnp_pitch, 0.0, face and fb[0] == 1))
            vals = [float(r.get(k) or 0) for k in C_SCALARS]
            vals[C_SCALARS.index("person_count")] = min(vals[C_SCALARS.index("person_count")], 1)
            XC.append(features_C(vals, lm))
            XD.append(cv2.resize(frame, D_SIZE, interpolation=cv2.INTER_AREA))
            rows_out.append({
                "kisi": r["kisi"], "oturum": sess.name, "bolum": r["gorev_no"],
                "dosya": str(img_p.relative_to(ROOT)).replace("\\", "/"),
                "etiket": config.CLASS_NO[r["elle_etiket"]],
                "ana_etiket": config.MAIN_CLASS[r["elle_etiket"]],
                "kural_tahmin": config.CLASS_NO[r["etiket"]],
                "yuz": r["face_present"],
            })
    if not rows_out:
        sys.exit("logs/ klasorunde egitim icin ornek yok.")
    with open(OUT / "ornekler.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows_out[0]))
        w.writeheader()
        w.writerows(rows_out)
    np.save(OUT / "ozellikler_B.npy", np.stack(XB))
    np.save(OUT / "ozellikler_C.npy", np.stack(XC))
    np.save(OUT / "goruntuler_D.npy", np.stack(XD))
    np.save(OUT / "ozellikler_KC.npy", np.stack(KC))
    np.save(OUT / "ozellikler_KB.npy", np.stack(KB))
    kisiler = sorted({r["kisi"] for r in rows_out})
    say = {c: sum(r["etiket"] == n for r in rows_out) for c, n in config.CLASS_NO.items()}
    print(f"{len(rows_out)} ornek, {len(kisiler)} kisi {kisiler}, {time.time() - t0:.0f} sn")
    print("etiketler:", say)
    print(f"B: {np.stack(XB).shape}  C: {np.stack(XC).shape}  D: {np.stack(XD).shape}")
    json.dump({"kisiler": kisiler, "etiketler": say, "n": len(rows_out)},
              open(OUT / "ozet.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
