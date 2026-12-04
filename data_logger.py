"""Veri seti kaydi (etiket paneli kullanir).

Her kayit bir oturum klasorudur:  logs/session_<tarih>_<saat>_<kisi>/
  labels.csv           saniyede LOG_HZ satir: elle etiket + olcumler + programin tahmini
  session_info.json    kisi, cihaz, kamera, kalibrasyon, gecersiz bolumler
  calibration_*.csv    30 sn taramanin olcumleri (hepsi ODAKLI)
  frames/<no>_<ETIKET>/<kisi>_<bolum>_<gorev>_<ms>.jpg   IMAGE_EVERY_SEC'de bir fotograf
                       + ayni adla .npy (478x3 yuz noktasi) ve varsa .yolo.json (kutular)
Kayit once logs_bekleyen/ klasorune yazilir; kayit bitince main.finalize_session tasir.
"""
import csv
import json
import platform
from datetime import datetime

import cv2
import numpy as np

import config
from egitim.ozellikler import netlik

COLUMNS = [
    # kim / hangi bolum: gecerli = 0 ise bolum sonradan silinmis (egitimde kullanilmaz)
    "kisi", "mod", "gorev", "gorev_no", "gecerli", "timestamp", "datetime",
    # programin (kuralin) tahmini: etiket_no/etiket 4 sinif, ana_etiket 3 sinif, detay 6 ic durum
    "etiket_no", "etiket",
    # GERCEK etiket: kisinin panelde yazdigi (.1. .2. .3. .4.) - egitimde bu kullanilir
    "elle_etiket_no", "elle_etiket", "elle_ana_etiket", "ana_etiket",
    "detay", "anlik_detay",
    # MediaPipe olcumleri (derece; bakis = bas + goz)
    "face_present", "gaze_yaw_deg", "gaze_pitch_deg", "eye_yaw_deg", "eye_pitch_deg", "eyes_valid",
    "yaw_deg", "pitch_deg", "roll_deg", "reason",
    "blink_left", "blink_right", "look_down", "eyes_closed_long",
    # YOLO (yalnizca katilimci sayilir) ve kare netligi (Laplacian varyansi)
    "yolo_ok", "phone_conf", "person_count", "other_persons", "other_phones", "netlik", "image_file",
    # egitilmis modelin karari (ekrandaki yuz)
    "model_detay",
]


class DataLogger:
    def __init__(self, calibration, camera_info, device_name, kisi, deneme=False):
        self.kisi, self.deneme = kisi, deneme
        self.mod = "panel"
        self.invalid = {}           # gorev_no -> silinme nedeni
        self.images = {}            # gorev_no -> [kaydedilen fotograflar]
        self.camera_info, self.device_name = camera_info, device_name
        self.started = datetime.now().isoformat(timespec="seconds")
        self.dir = config.BEKLEYEN_DIR / datetime.now().strftime(f"session_%Y%m%d_%H%M%S_{kisi}")
        self.dir.mkdir(parents=True, exist_ok=True)
        self.cal = calibration
        self._write_session_info(camera_info, device_name)
        self.save_calibration_samples(calibration)
        self.csv_file = open(self.dir / "labels.csv", "w", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(self.csv_file, fieldnames=COLUMNS)
        self.writer.writeheader()
        self.last_row_t = 0.0
        self.last_img_t = 0.0
        self.counts = {c: 0 for c in config.CLASSES}
        print(f"[kayit] {self.dir}")

    def _write_session_info(self, camera_info, device_name):
        """Oturumun hangi cihaz/kamera/kalibrasyonla cekildigini kaydeder."""
        info = {
            "kisi": self.kisi,
            "mod": self.mod,
            "deneme": self.deneme,
            "gecersiz_gorevler": {str(k): v for k, v in self.invalid.items()},
            "device": device_name,
            "platform": platform.platform(),
            "camera": camera_info,
            "started": self.started,
            "calibration": self.cal.to_dict(),
            "thresholds": {
                **{k: getattr(config, k) for k in (
                    "GAZE_YAW_MARGIN_DEG", "GAZE_PITCH_MARGIN_DEG", "GAZE_MIN_HALF_WIDTH_DEG",
                    "HEAD_YAW_MARGIN_DEG", "HEAD_PITCH_MARGIN_DEG", "HEAD_MIN_HALF_WIDTH_DEG",
                    "EYE_GAIN", "EYE_V_NEUTRAL")},
                "EYE_LOOK_DOWN_THRESHOLD": config.EYE_LOOK_DOWN_THRESHOLD,
                "EYE_LOOK_DOWN_MARGIN": config.EYE_LOOK_DOWN_MARGIN,
                "EYE_CLOSED_THRESHOLD": config.EYE_CLOSED_THRESHOLD,
                "MIRRORED": config.MIRRORED,
            },
        }
        (self.dir / "session_info.json").write_text(
            json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")

    def save_calibration_samples(self, cal):
        """30 sn'lik ekran+klavye taramasi = kesin ODAKLI etiketli veri."""
        path = self.dir / f"calibration_{datetime.now():%H%M%S}.csv"
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["etiket_no", "etiket", *type(cal).SAMPLE_COLUMNS])
            no = config.CLASS_NO[config.CLASS_FOCUSED]
            for row in cal.samples:
                w.writerow([no, config.CLASS_FOCUSED, f"{row[0]:.3f}",
                            *(f"{x:.4f}" for x in row[1:])])
        print(f"[kayit] kalibrasyon taramasi: {path.name} ({len(cal.samples)} ornek)")

    def log(self, now, frame, f, label, raw_label, manual_class, eyes_closed_long, reason, model_label,
            gorev, gorev_no):
        """Bir satir yazar (en fazla LOG_HZ kez/sn). label/raw_label: kuralin ic durumu,
        manual_class: panelde yazilan gercek etiket, model_label: egitilmis modelin karari."""
        if now - self.last_row_t < 1.0 / config.LOG_HZ:
            return
        self.last_row_t = now
        etiket = config.CLASS_FOR_LABEL[label]

        image_file = ""
        if now - self.last_img_t >= config.IMAGE_EVERY_SEC:
            self.last_img_t = now
            img_label = f"{config.CLASS_NO[manual_class]}_{manual_class}"   # orn. 1_ODAKLI
            folder = self.dir / "frames" / img_label
            folder.mkdir(parents=True, exist_ok=True)
            stem = f"{self.kisi}_{gorev_no:02d}_{gorev}_{int(now * 1000)}"
            cv2.imwrite(str(folder / f"{stem}.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, config.JPEG_QUALITY])
            if f.landmarks is not None:
                np.save(folder / f"{stem}.npy", f.landmarks)
            if f.yolo_ok and (f.phone_boxes or f.person_boxes or f.other_person_boxes or f.other_phone_boxes):
                (folder / f"{stem}.yolo.json").write_text(json.dumps(
                    {"phone": f.phone_boxes, "person": f.person_boxes,
                     "other_person": f.other_person_boxes, "other_phone": f.other_phone_boxes}),
                    encoding="utf-8")
            image_file = f"frames/{img_label}/{stem}.jpg"
            self.images.setdefault(gorev_no, []).append(folder / stem)

        self.counts[manual_class] += 1
        self.writer.writerow({
            "kisi": self.kisi,
            "mod": self.mod,
            "gorev": gorev,
            "gorev_no": gorev_no,
            "gecerli": 1,
            "timestamp": f"{now:.3f}",
            "datetime": datetime.fromtimestamp(now).isoformat(timespec="milliseconds"),
            "etiket_no": config.CLASS_NO[etiket],
            "etiket": etiket,
            "elle_etiket_no": config.CLASS_NO[manual_class],
            "elle_etiket": manual_class,
            "elle_ana_etiket": config.MAIN_CLASS[manual_class],
            "ana_etiket": config.MAIN_CLASS[etiket],
            "detay": label,
            "anlik_detay": raw_label,
            "face_present": int(f.face_present),
            "gaze_yaw_deg": f"{f.gaze_yaw_deg:.2f}",
            "gaze_pitch_deg": f"{f.gaze_pitch_deg:.2f}",
            "eye_yaw_deg": f"{f.eye_yaw_deg:.2f}",
            "eye_pitch_deg": f"{f.eye_pitch_deg:.2f}",
            "eyes_valid": int(f.eyes_valid),
            "reason": reason,
            "yaw_deg": f"{f.yaw_deg:.2f}",
            "pitch_deg": f"{f.pitch_deg:.2f}",
            "roll_deg": f"{f.roll_deg:.2f}",
            "blink_left": f"{f.blink_left:.3f}",
            "blink_right": f"{f.blink_right:.3f}",
            "look_down": f"{f.look_down:.3f}",
            "eyes_closed_long": int(eyes_closed_long),
            "yolo_ok": int(f.yolo_ok),
            "phone_conf": f"{f.phone_conf:.3f}",
            "person_count": f.person_count,
            "netlik": f"{netlik(frame):.1f}",
            "other_persons": len(f.other_person_boxes),
            "other_phones": len(f.other_phone_boxes),
            "image_file": image_file,
            "model_detay": model_label,
        })
        self.csv_file.flush()  # program beklenmedik kapanirsa veri kaybolmasin

    def invalidate(self, gorev_no, neden):
        """Bir gorevi gecersiz sayar: kareleri logs_silinen/ klasorune tasinir (geri alinabilir:
        veri_yonet.py gorev-geri), CSV'de gecerli=0 yapilir."""
        self.invalid[gorev_no] = neden
        trash = config.SILINEN_DIR / self.dir.name
        for stem in self.images.pop(gorev_no, []):
            for ext in (".jpg", ".npy", ".yolo.json"):
                src = stem.parent / (stem.name + ext)
                if src.exists():
                    dst = trash / src.relative_to(self.dir)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    src.replace(dst)
        self._write_session_info(self.camera_info, self.device_name)
        print(f"[kayit] gorev {gorev_no} gecersiz: {neden}")

    def _mark_invalid_rows(self):
        path = self.dir / "labels.csv"
        with open(path, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        for r in rows:
            if r["gorev_no"] and int(r["gorev_no"]) in self.invalid:
                r["gecerli"] = 0
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=COLUMNS)
            w.writeheader()
            w.writerows(rows)

    def close(self):
        self.csv_file.close()
        if self.invalid:
            self._mark_invalid_rows()
        total = sum(self.counts.values()) or 1
        print("[kayit] Oturum ozeti:")
        for c, n in self.counts.items():
            print(f"   {config.CLASS_NO[c]} {c:22s} {n:6d} satir  (%{100 * n / total:.1f})")
