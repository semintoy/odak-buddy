"""Odak Buddy: kamerayla odak takibi, ekranda yuz ifadesi, etiketli veri kaydi.

Tuslar:
  q / ESC : cikis
  k       : yeniden kalibrasyon (ekrana bakarak)
  p       : kamera onizlemesini ac/kapat
  d       : hata ayiklama bilgilerini ac/kapat
  b       : kamera goruntusunu buyut / kucult
  l       : yuz agi (landmark) cizimini ac / kapat
  1..4    : elle etiket -> 1 ODAKLI, 2 DIKKAT_DAGINIK, 3 DIKKAT_DAGINIK_ASAGI, 4 KISI_YOK
  0       : elle etiketi temizle (program kendi karar verir)
"""
import argparse
import re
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
MANUAL_KEYS = {ord(str(config.CLASS_NO[c])): c for c in config.CLASSES}


def parse_args():
    p = argparse.ArgumentParser(description="MediaPipe odak takip")
    p.add_argument("--source", default=None,
                   help="Webcam indeksi (0,1..) veya video dosyasi. Bos: config.KAMERA")
    p.add_argument("--windowed", action="store_true", help="Tam ekran yerine pencere")
    p.add_argument("--no-record", action="store_true", help="Veri kaydetme")
    p.add_argument("--no-preview", action="store_true", help="Kamera onizlemesini gizle")
    p.add_argument("--collect", action="store_true",
                   help="Yonlendirmeli veri toplama: talimatlar + otomatik kesin etiket")
    p.add_argument("--panel", action="store_true",
                   help="Etiket paneli: kisi durumunu .1. .2. .3. .4. ile kendisi etiketler")
    p.add_argument("--kisi", default="", help="Katilimci kodu (orn. K001). --panel ve --collect icin zorunlu")
    p.add_argument("--deneme", action="store_true",
                   help="Deneme kaydi: logs_deneme/ klasorune yazilir, asil veri setine karismaz")
    p.add_argument("--karar", default=None, choices=["A", "B", "BK", "C", "CK", "D", "C2sn"],
                   help="Ekrandaki yuzu belirleyen model (bos: config.KARAR_MODELI)")
    p.add_argument("--device", default="pi" if sys.platform.startswith("linux") else "laptop",
                   help="Kayitlara yazilacak cihaz adi (laptop / pi)")
    return p.parse_args()


def show_camera_warning(canvas, frame, problem):
    canvas[:] = faces.BG
    h = canvas.shape[0]
    faces._put_center(canvas, "KAMERA GORUNTU VERMIYOR", h // 2 - 40, 1.3, (60, 60, 230))
    faces._put_center(canvas, f"({problem}) - yeniden baglaniliyor, kayit durduruldu",
                      h // 2 + 10, 0.8, (220, 220, 220))
    faces._put_center(canvas, "Kamera kapagini / baska uygulamalari kontrol et", h // 2 + 50, 0.7,
                      (160, 160, 160))
    faces.overlay_preview(canvas, frame)


def finalize_session(sess, choice):
    """Panel kaydini secime gore tasir: 'asil' -> logs/, 'deneme' -> logs_deneme/,
    'sil' -> logs_silinen/ (geri alinabilir). Secim yoksa logs_bekleyen/ klasorunde kalir."""
    import json
    import shutil
    if not sess.exists():
        return
    targets = {"asil": config.LOG_DIR, "deneme": config.DENEME_LOG_DIR, "sil": config.SILINEN_DIR}
    if choice not in targets:
        print(f"\n[KAYIT] Secim yapilmadi; kayit bekliyor: {sess}")
        print("        Tasimak icin: python veri_yonet.py tasi <oturum> --asil  (ya da --deneme)")
        return
    dst_root = targets[choice]
    dst = dst_root / sess.name
    dst_root.mkdir(parents=True, exist_ok=True)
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


def check_participant_code(kisi):
    """Kod K001 biciminde olmali. Kod (ya da ayni numaranin farkli yazilisi) gercek veri setinde,
    denemede ya da bekleyenlerde kullanildiysa uyarir; silinenler sayilmaz."""
    if not re.fullmatch(r"K\d{2,3}", kisi):
        print(f"\n[HATA] Katilimci kodu '{kisi}' gecersiz. K001, K002 ... K015 gibi olmali.")
        return False
    roots = {"logs": config.LOG_DIR, "logs_deneme": config.DENEME_LOG_DIR,
             "logs_bekleyen": config.BEKLEYEN_DIR}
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
    # Ayni numara farkli yazilista (K01 / K001): ayni kisi iki kodla kaydedilmesin
    if other:
        print(f"\n[HATA] {kisi} ile ayni numara {', '.join(sorted(other))} olarak kullanilmis.")
        print(f"       Ayni kisiyse {sorted(other)[0]} yaz; baska kisiyse yeni bir numara ver.")
        return False
    if same:
        print(f"\n[UYARI] {kisi} koduyla daha once kayit yapilmis:")
        for name in sorted(same):
            print("    " + name)
        print("  Ayni kisi tekrar kayit yapiyorsa devam edebilirsin.")
        print("  BASKA bir kisiyse 'h' yaz ve yeni bir kod kullan.")
        try:
            ans = input(f"  {kisi} ile devam edilsin mi? [e/h]: ").strip().lower()
        except EOFError:
            ans = "h"
        if ans not in ("e", "evet"):
            print("Iptal edildi.")
            return False
    return True


def calibrate(cam, detector, canvas):
    """Kisi ekrani ve klavyeyi bastan basa tararken ornek toplar -> odakli bolge."""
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
            faces._put_center(canvas, "ODAKLI KALIBRASYONU", h // 2 - 110, 1.2, (80, 200, 80))
            faces._put_center(canvas, "Ekrani ve klavyeyi GOZLERINLE bastan basa tara:", h // 2 - 55,
                              0.9, (255, 255, 255))
            faces._put_center(canvas, "koseler, kenarlar, klavyenin her yeri", h // 2 - 20, 0.8,
                              (200, 200, 200))
            faces._put_center(canvas, "Calisirken nasil bakiyorsan oyle bak, basin da dogal oynayabilir",
                              h // 2 + 15, 0.65, (160, 160, 160))
        else:
            faces._put_center(canvas, "Yuzun gorunmuyor, kameraya gec", h // 2 - 40, 1.1, (40, 200, 240))
        faces._put_center(canvas, f"{max(left, 0):.0f} sn   ({len(samples)} ornek)", h // 2 + 70, 1.0,
                          (200, 200, 200))
        # ilerleme cubugu
        bw = int(w * 0.5)
        x0, y0 = (w - bw) // 2, h // 2 + 95
        cv2.rectangle(canvas, (x0, y0), (x0 + bw, y0 + 14), (90, 90, 90), 1)
        frac = min(elapsed / config.CALIBRATION_SECONDS, 1.0)
        cv2.rectangle(canvas, (x0, y0), (x0 + int(bw * frac), y0 + 14), (80, 200, 80), -1)
        faces.overlay_preview(canvas, overlay.annotate(frame, f, mesh=config.DRAW_MESH, info=False))
        cv2.imshow(WINDOW, canvas)
        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
            return None

    cal = Calibration.from_sweep(samples)
    print("[kalibrasyon] " + ", ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}"
                                       for k, v in cal.to_dict().items()))
    return cal


def main():
    args = parse_args()
    if (args.collect or args.panel) and not args.kisi:
        sys.exit("Katilimci kodu ver, orn:  python main.py --panel --kisi K001")
    args.kisi = args.kisi.strip().upper()
    if args.kisi == config.DENEME_KISI:
        args.deneme = True
    if args.deneme:
        # Deneme kayitlari ve kalibrasyonu asil veri setinden tamamen ayri
        config.LOG_DIR = config.DENEME_LOG_DIR
        print(f"[DENEME] kayitlar {config.LOG_DIR} klasorune gidiyor (asil veri setine karismaz)")
    elif (args.collect or args.panel) and not check_participant_code(args.kisi):
        return
    source = args.source if args.source is not None else config.KAMERA
    if isinstance(source, str) and source.isdigit():
        source = int(source)

    cam = Camera(source)
    detector = FocusDetector()
    canvas = faces.new_canvas()

    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    if not args.windowed:
        cv2.setWindowProperty(WINDOW, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    # Her acilista 30 sn ekran + klavye taramasi (kisiye ve o anki oturusa ozel)
    cal = calibrate(cam, detector, canvas)
    if cal is None:   # tarama sirasinda ESC/q
        detector.close()
        cam.release()
        cv2.destroyAllWindows()
        return
    classifier = make_classifier(cal, args.karar)
    if args.collect or args.panel:
        import collect
        import panel
        mode = panel if args.panel else collect
        # Panel kaydi once logs_bekleyen/ klasorune yazilir, cikista secilen yere tasinir
        logger = DataLogger(cal, cam.info, args.device, kisi=args.kisi,
                            mod="panel" if args.panel else "toplama", deneme=args.deneme,
                            root=config.BEKLEYEN_DIR if args.panel else None)
        choice = None
        try:
            choice = mode.run(cam, detector, canvas, classifier, logger, WINDOW, args.kisi,
                              show_camera_warning)
        finally:
            logger.close()
            detector.close()
            cam.release()
            cv2.destroyAllWindows()
            if args.panel:
                finalize_session(logger.dir, choice)
        return
    logger = None if args.no_record else DataLogger(cal, cam.info, args.device, kisi=args.kisi,
                                                    deneme=args.deneme)

    show_preview = not args.no_preview
    debug = False
    view = {"big": config.BIG_CAMERA, "mesh": config.DRAW_MESH}
    manual_label = None
    fps, last_t = 0.0, time.time()

    try:
        while True:
            frame = cam.read()
            if frame is None:
                print("[kamera] kare alinamadi, cikiliyor")
                break
            now = time.time()
            fps = 0.9 * fps + 0.1 / max(now - last_t, 1e-6)
            last_t = now

            if not cam.healthy:
                # Bozuk goruntu: etiket uretme, veri setine yazma, uyari goster
                show_camera_warning(canvas, frame, cam.problem)
                cv2.imshow(WINDOW, canvas)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
                continue

            f = detector.process(frame, now * 1000)
            raw, label = classifier.update(f, now, frame)

            if logger:
                logger.log(now, frame, f, classifier.rule_label, raw, manual_label,
                           classifier.eyes_closed_long, classifier.rule_reason, classifier.model_label)

            # --- Ekran ---
            cls = config.CLASS_FOR_LABEL[label]
            # hangi model karar veriyor (ogrenen modelde guveniyle, or. "C2sn son 2 sn + RF %87")
            sub = f"[{classifier.reason if classifier.model_label else classifier.ad}]  etiket {config.CLASS_NO[cls]}: {cls}"
            if cls in (config.CLASS_DISTRACTED, config.CLASS_DOWN):
                sub += f" ({label})"
            if label == config.LOOK_DOWN and classifier.eyes_closed_long:
                sub += " (uyukluyor?)"
            if manual_label:
                sub += f"  | ELLE ETIKET: {config.CLASS_NO[manual_label]} {manual_label}"
            preview = None
            if show_preview:
                preview = overlay.annotate(frame, f, mesh=view["mesh"])
                if debug:
                    lines = [
                        f"fps {fps:.1f}  anlik {raw} {('(' + classifier.reason + ')') if classifier.reason else ''}",
                        f"GOZ  yatay {f.gaze_yaw_deg:+5.1f} ({cal.gaze_yaw_lo:+.0f}..{cal.gaze_yaw_hi:+.0f})"
                        f"  dikey {f.gaze_pitch_deg:+5.1f} (<{cal.gaze_pitch_hi:+.0f})",
                        f"BAS  yatay {f.yaw_deg:+5.1f} ({cal.head_yaw_lo:+.0f}..{cal.head_yaw_hi:+.0f})"
                        f"  dikey {f.pitch_deg:+5.1f} (<{cal.head_pitch_hi:+.0f})",
                        f"goz-icinde {f.eye_yaw_deg:+5.1f} {f.eye_pitch_deg:+5.1f}"
                        f"  blink {f.eyes_closed_score:.2f}  lookdown {f.look_down:.2f}",
                    ]
                    for i, t in enumerate(lines):
                        cv2.putText(preview, t, (10, 55 + 26 * i), cv2.FONT_HERSHEY_SIMPLEX,
                                    0.55, (0, 255, 255), 1, cv2.LINE_AA)
            faces.compose(canvas, preview, view["big"] and preview is not None,
                          face=(config.FACE_FOR_LABEL[label], sub))
            cv2.putText(canvas, "q cikis  k tarama  d degerler  p kamera  b buyut  l yuz agi  "
                        "1-4 elle etiket  0 temizle", (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                        (170, 170, 170), 1, cv2.LINE_AA)

            cv2.imshow(WINDOW, canvas)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            elif key == ord("k"):
                new_cal = calibrate(cam, detector, canvas)
                if new_cal:
                    cal = classifier.cal = new_cal
                    if logger:
                        logger.cal = new_cal
                        logger._write_session_info(cam.info, args.device)
                        logger.save_calibration_samples(new_cal)
            elif key == ord("b"):
                view["big"] = not view["big"]
            elif key == ord("l"):
                view["mesh"] = not view["mesh"]
            elif key == ord("p"):
                show_preview = not show_preview
            elif key == ord("d"):
                debug = not debug
            elif key == ord("0"):
                manual_label = None
            elif key in MANUAL_KEYS:
                manual_label = MANUAL_KEYS[key]
    finally:
        if logger:
            logger.close()
        detector.close()
        cam.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
