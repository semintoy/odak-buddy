"""Odak Buddy ana programi. Iki sekilde calisir:

1) CANLI MOD (varsayilan):  python main.py --windowed
   Kamera -> MediaPipe + YOLO -> karar modeli -> ekranda yuz ifadesi. Hicbir sey kaydedilmez.
   Tuslar: q/ESC cikis, k yeniden tarama, b kamera buyut/kucult, l yuz agi, p kamera goruntusu,
           d olcumleri goster.

   Raspberry Pi (robot):    python main.py --robot
   Tam ekranda yalnizca yuz ifadesi; kamera goruntusu ve yazi yok. Tuslar: q/ESC cikis, k yeniden tarama.

2) KAYIT (etiket paneli):   python main.py --panel --kisi K001 --windowed
   Veri seti kaydi. Kisi durumunu .1. .2. .3. .4. ile kendisi etiketler (ayrinti: panel.py).
   K00 kodu her zaman denemedir (logs_deneme/).

Her iki modda da once 30 sn ekran + klavye taramasi (kalibrasyon) yapilir.
"""
import argparse
import json
import re
import shutil
import sys
import time

import cv2

import config
import faces
import overlay
from camera import Camera
from data_logger import DataLogger
from focus_detector import FocusDetector
from model_karar import make_classifier
from state_classifier import Calibration

WINDOW = "Odak Buddy"


def parse_args():
    p = argparse.ArgumentParser(description="Odak Buddy: kamerayla odak takibi")
    p.add_argument("--panel", action="store_true", help="Etiket paneliyle veri seti kaydi")
    p.add_argument("--kisi", default="", help="Katilimci kodu (orn. K001; K00 = deneme). --panel icin zorunlu")
    p.add_argument("--windowed", action="store_true", help="Tam ekran yerine pencere")
    p.add_argument("--robot", action="store_true", help="Raspberry Pi: tam ekranda yalnizca yuz ifadesi")
    p.add_argument("--karar", default=None, choices=["A", "B", "BK", "C", "CK", "D", "C2sn"],
                   help="Ekrandaki yuzu belirleyen model (bos: config.KARAR_MODELI)")
    p.add_argument("--source", default=None, help="Kamera numarasi (0, 1 ...) ya da video dosyasi. Bos: config.KAMERA")
    p.add_argument("--device", default="pi" if sys.platform.startswith("linux") else "laptop",
                   help="Kayitlara yazilacak cihaz adi (laptop / pi)")
    return p.parse_args()


# ----------------------------------------------------------------- yardimcilar
def show_camera_warning(canvas, frame, problem):
    canvas[:] = faces.BG
    h = canvas.shape[0]
    faces.put_center(canvas, "KAMERA GORUNTU VERMIYOR", h // 2 - 40, 1.3, (60, 60, 230))
    faces.put_center(canvas, f"({problem}) - yeniden baglaniliyor, kayit durduruldu", h // 2 + 10, 0.8,
                     (220, 220, 220))
    faces.put_center(canvas, "Kamera kapagini / baska uygulamalari kontrol et", h // 2 + 50, 0.7, (160, 160, 160))
    faces.overlay_preview(canvas, frame)


def check_participant_code(kisi):
    """Kod K001 biciminde olmali. Ayni kod daha once kullanildiysa sorar; ayni numaranin farkli
    yazilisini (K01 / K001) reddeder. Silinmis kayitlar sayilmaz."""
    if not re.fullmatch(r"K\d{2,3}", kisi):
        print(f"\n[HATA] Katilimci kodu '{kisi}' gecersiz. K001, K002 ... gibi olmali.")
        return False
    roots = {"logs": config.LOG_DIR, "logs_deneme": config.DENEME_LOG_DIR, "logs_bekleyen": config.BEKLEYEN_DIR}
    num = int(kisi[1:])
    same, other = [], set()
    for label, root in roots.items():
        for p in root.glob("session_*_K*"):
            code = p.name.rsplit("_", 1)[-1]
            if not p.is_dir() or not re.fullmatch(r"K\d{2,3}", code) or int(code[1:]) != num:
                continue
            if code == kisi:
                same.append(f"{label}/{p.name}")
            else:
                other.add(code)
    if other:
        print(f"\n[HATA] {kisi} ile ayni numara {', '.join(sorted(other))} olarak kullanilmis.")
        print(f"       Ayni kisiyse {sorted(other)[0]} yaz; baska kisiyse yeni bir numara ver.")
        return False
    if same:
        print(f"\n[UYARI] {kisi} koduyla daha once kayit yapilmis:")
        for name in sorted(same):
            print("    " + name)
        print("  Ayni kisi tekrar kayit yapiyorsa devam edebilirsin. BASKA bir kisiyse 'h' yaz.")
        try:
            ans = input(f"  {kisi} ile devam edilsin mi? [e/h]: ").strip().lower()
        except EOFError:
            ans = "h"
        if ans not in ("e", "evet"):
            print("Iptal edildi.")
            return False
    return True


def finalize_session(sess, choice):
    """Panel kaydini secime gore tasir: 'asil' -> logs/, 'deneme' -> logs_deneme/,
    'sil' -> logs_silinen/ (geri alinabilir). Secim yoksa logs_bekleyen/ klasorunde kalir."""
    if not sess.exists():
        return
    targets = {"asil": config.LOG_DIR, "deneme": config.DENEME_LOG_DIR, "sil": config.SILINEN_DIR}
    if choice not in targets:
        print(f"\n[KAYIT] Secim yapilmadi; kayit bekliyor: {sess}")
        print("        Tasimak icin: python veri_yonet.py tasi <oturum> --asil  (ya da --deneme)")
        return
    dst = targets[choice] / sess.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    if choice == "sil" and dst.exists():   # .9. ile silinen kareler zaten oradaysa birlestir
        for f in sess.rglob("*"):
            if f.is_file():
                t = dst / f.relative_to(sess)
                t.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(f), str(t))
        shutil.rmtree(sess)
    else:
        shutil.move(str(sess), str(dst))
    info_p = dst / "session_info.json"
    if info_p.exists():
        info = json.loads(info_p.read_text(encoding="utf-8"))
        info["deneme"] = choice == "deneme"
        info["kaydedilen_yer"] = choice
        info_p.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    if choice == "sil":
        (dst / "_nereden.txt").write_text("logs_bekleyen", encoding="utf-8")
    names = {"asil": "GERCEK VERI SETINE (logs)", "deneme": "DENEMEYE (logs_deneme)",
             "sil": "COPE (logs_silinen; geri alinabilir)"}
    print(f"\n[KAYIT] {names[choice]} kaydedildi: {dst.relative_to(config.BASE_DIR)}")


# ----------------------------------------------------------------- kalibrasyon
def calibrate(cam, detector, canvas):
    """30 sn: kisi ekrani ve klavyeyi gozleriyle tarar, her karenin olcumu toplanir.
    Toplanan olcumlerden kisinin "odakli bolgesi" hesaplanir (Calibration.from_sweep)."""
    h, w = canvas.shape[:2]
    samples = []
    start = time.time()
    while True:
        now = time.time()
        elapsed = now - start
        left = config.CALIBRATION_SECONDS - elapsed
        if left <= 0 and len(samples) >= config.CALIBRATION_MIN_SAMPLES:
            break
        frame = cam.read()
        if frame is None:
            continue
        if not cam.healthy:
            show_camera_warning(canvas, frame, cam.problem)
            cv2.imshow(WINDOW, canvas)
            if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                return None
            start, samples = time.time(), []  # kamera duzelince bastan
            continue
        f = detector.process(frame, now * 1000)
        if f.face_present and elapsed >= config.CALIBRATION_SETTLE_SEC:
            samples.append(Calibration.sample(now, f))

        canvas[:] = faces.BG
        if f.face_present:
            faces.put_center(canvas, "ODAKLI KALIBRASYONU", h // 2 - 110, 1.2, (80, 200, 80))
            faces.put_center(canvas, "Ekrani ve klavyeyi GOZLERINLE bastan basa tara:", h // 2 - 55, 0.9,
                             (255, 255, 255))
            faces.put_center(canvas, "koseler, kenarlar, klavyenin her yeri", h // 2 - 20, 0.8, (200, 200, 200))
            faces.put_center(canvas, "Calisirken nasil bakiyorsan oyle bak, basin da dogal oynayabilir",
                             h // 2 + 15, 0.65, (160, 160, 160))
        else:
            faces.put_center(canvas, "Yuzun gorunmuyor, kameraya gec", h // 2 - 40, 1.1, (40, 200, 240))
        faces.put_center(canvas, f"{max(left, 0):.0f} sn   ({len(samples)} ornek)", h // 2 + 70, 1.0,
                         (200, 200, 200))
        bw = int(w * 0.5)                                   # ilerleme cubugu
        x0, y0 = (w - bw) // 2, h // 2 + 95
        cv2.rectangle(canvas, (x0, y0), (x0 + bw, y0 + 14), (90, 90, 90), 1)
        frac = min(elapsed / config.CALIBRATION_SECONDS, 1.0)
        cv2.rectangle(canvas, (x0, y0), (x0 + int(bw * frac), y0 + 14), (80, 200, 80), -1)
        faces.overlay_preview(canvas, overlay.annotate(frame, f, mesh=config.DRAW_MESH, info=False))
        cv2.imshow(WINDOW, canvas)
        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
            return None

    cal = Calibration.from_sweep(samples)
    print("[kalibrasyon] " + ", ".join(f"{k}={v:.1f}" if isinstance(v, float) else f"{k}={v}"
                                       for k, v in cal.to_dict().items()))
    return cal


# ----------------------------------------------------------------- canli mod
def run_live(cam, detector, canvas, classifier, robot=False):
    """Kayit yok: her karede olcum -> karar -> ekranda yuz ifadesi.
    robot=True (Raspberry Pi): yalnizca yuz; kamera goruntusu, alt yazi ve tus listesi yok."""
    show_camera, show_values = not robot, False
    view = {"big": config.BIG_CAMERA, "mesh": config.DRAW_MESH}
    fps, last_t = 0.0, time.time()
    while True:
        frame = cam.read()
        if frame is None:
            print("[kamera] kare alinamadi, cikiliyor")
            return
        now = time.time()
        fps = 0.9 * fps + 0.1 / max(now - last_t, 1e-6)
        last_t = now
        if not cam.healthy:
            show_camera_warning(canvas, frame, cam.problem)
            cv2.imshow(WINDOW, canvas)
            if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                return
            continue

        f = detector.process(frame, now * 1000)
        raw, label = classifier.update(f, now, frame)

        # --- ekran: yuz ifadesi + alt yazida karari veren model ve guveni ---
        cls = config.CLASS_FOR_LABEL[label]
        who = classifier.reason if classifier.model_label else classifier.ad
        sub = f"[{who}]  etiket {config.CLASS_NO[cls]}: {cls}"
        if cls != config.CLASS_FOCUSED and label != config.ABSENT:
            sub += f" ({label})"
        if label == config.LOOK_DOWN and classifier.eyes_closed_long:
            sub += " (uyukluyor?)"
        cam_img = None
        if show_camera:
            cam_img = overlay.annotate(frame, f, mesh=view["mesh"])
            if show_values:
                cal = classifier.cal
                lines = [
                    f"fps {fps:.1f}  kural: {raw} {classifier.rule_reason}",
                    f"BAKIS yatay {f.gaze_yaw_deg:+5.1f} ({cal.gaze_yaw_lo:+.0f}..{cal.gaze_yaw_hi:+.0f})"
                    f"  dikey {f.gaze_pitch_deg:+5.1f} (<{cal.gaze_pitch_hi:+.0f})",
                    f"BAS   yatay {f.yaw_deg:+5.1f} ({cal.head_yaw_lo:+.0f}..{cal.head_yaw_hi:+.0f})"
                    f"  dikey {f.pitch_deg:+5.1f} (<{cal.head_pitch_hi:+.0f})",
                    f"goz kapali {f.eyes_closed_score:.2f}  gozle asagi {f.look_down:.2f}",
                ]
                for i, t in enumerate(lines):
                    cv2.putText(cam_img, t, (10, 55 + 26 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1,
                                cv2.LINE_AA)
        if robot:
            faces.draw_face(canvas, config.FACE_FOR_LABEL[label])
        else:
            faces.compose(canvas, cam_img, view["big"] and cam_img is not None,
                          face=(config.FACE_FOR_LABEL[label], sub))
            cv2.putText(canvas, "q cikis   k yeniden tara   b kamera buyut   l yuz agi   p kamera   d olcumler",
                        (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (170, 170, 170), 1, cv2.LINE_AA)
        cv2.imshow(WINDOW, canvas)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            return
        if key == ord("k"):
            new_cal = calibrate(cam, detector, canvas)
            if new_cal:
                classifier.cal = new_cal
        elif key == ord("b"):
            view["big"] = not view["big"]
        elif key == ord("l"):
            view["mesh"] = not view["mesh"]
        elif key == ord("p"):
            show_camera = not show_camera
        elif key == ord("d"):
            show_values = not show_values


# ----------------------------------------------------------------- baslangic
def main():
    args = parse_args()
    args.kisi = args.kisi.strip().upper()
    if args.panel and args.robot:
        sys.exit("--robot yalnizca canli modda kullanilir (Pi'de kayit yapilmaz)")
    if args.panel:
        if not args.kisi:
            sys.exit("Katilimci kodu ver, orn:  python main.py --panel --kisi K001")
        if args.kisi != config.DENEME_KISI and not check_participant_code(args.kisi):
            return
    source = args.source if args.source is not None else config.KAMERA
    if isinstance(source, str) and source.isdigit():
        source = int(source)

    cam = Camera(source)
    detector = FocusDetector()
    canvas = faces.new_canvas()
    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    if args.robot or not args.windowed:
        cv2.setWindowProperty(WINDOW, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    logger, choice = None, None
    try:
        cal = calibrate(cam, detector, canvas)   # her acilista 30 sn tarama
        if cal is None:                          # tarama sirasinda q / ESC
            return
        classifier = make_classifier(cal, args.karar)
        if not args.panel:
            run_live(cam, detector, canvas, classifier, robot=args.robot)
            return
        import panel
        deneme = args.kisi == config.DENEME_KISI
        # Kayit once logs_bekleyen/ klasorune yazilir; cikista secilen yere tasinir
        logger = DataLogger(cal, cam.info, args.device, kisi=args.kisi, deneme=deneme)
        choice = panel.run(cam, detector, canvas, classifier, logger, WINDOW, args.kisi, show_camera_warning)
    finally:
        if logger:
            logger.close()
        detector.close()
        cam.release()
        cv2.destroyAllWindows()
        if logger:
            finalize_session(logger.dir, choice)


if __name__ == "__main__":
    main()
