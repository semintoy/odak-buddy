"""Yonlendirmeli veri toplama modu (python main.py --collect --kisi K001).

Program kisiye sirayla ne yapacagini soyler; etiket TALIMATTAN yazilir (elle etiket).
Boylece etiketler kesin dogru olur ve her katilimci ayni protokolden gecer.

Tuslar:
  BOSLUK : (baslangic ekraninda) basla
  r      : bu gorevi tekrarla (kisi talimata uymadiysa) - o gorevin kayitlari silinir
  ESC    : cik (o ana kadarki veri kaydedilmis olur)
  Yazma gorevinde tum tuslar yaziya gider; sadece ESC calisir.
"""
import sys
import time

import cv2

import config
import faces
import overlay

ESC, SPACE = 27, 32


def beep(kind="next"):
    """Gorev degisince sesli uyari (kisi ekrana bakmiyor olabilir)."""
    try:
        if sys.platform.startswith("win"):
            import winsound
            freq, dur = (1200, 250) if kind == "next" else (700, 600)
            winsound.Beep(freq, dur)
        else:
            print("\a", end="", flush=True)
    except Exception:
        pass


def _wrap(text, width_px, scale, font=cv2.FONT_HERSHEY_SIMPLEX, th=2):
    lines, cur = [], ""
    for word in text.split():
        cand = f"{cur} {word}".strip()
        if cv2.getTextSize(cand, font, scale, th)[0][0] > width_px and cur:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def _put_lines(canvas, lines, y, scale, color, gap=1.6):
    for i, t in enumerate(lines):
        faces._put_center(canvas, t, int(y + i * 30 * scale * gap), scale, color)


def _draw_step(canvas, frame, step, idx, n, left, settling, typed):
    h, w = canvas.shape[:2]
    canvas[:] = faces.BG
    color = {"happy": (80, 200, 80), "angry": (60, 60, 230),
             "surprised": (40, 200, 240)}[config.CLASS_FACE[step["etiket"]]]
    faces._put_center(canvas, f"Gorev {idx}/{n}", 45, 0.8, (170, 170, 170))
    _put_lines(canvas, _wrap(step["talimat"], w * 0.85, 1.2), 120, 1.2, color)
    if step.get("metin"):
        _put_lines(canvas, _wrap(step["metin"], w * 0.8, 0.85), 240, 0.85, (235, 235, 235))
    if step.get("yazma"):
        shown = typed[-60:] + "_"
        faces._put_center(canvas, shown, int(h * 0.62), 0.9, (255, 255, 160))
    status = "HAZIRLAN..." if settling else f"KAYIT  {max(left, 0):.0f} sn"
    faces._put_center(canvas, status, int(h * 0.80), 1.1, (200, 200, 200) if settling else color)
    hint = "ESC: cik" if step.get("yazma") else "r: bu gorevi tekrarla   ESC: cik"
    faces._put_center(canvas, hint, h - 20, 0.55, (130, 130, 130))
    faces.overlay_preview(canvas, frame, 0.2)


def _intro(cam, canvas, window, kisi):
    h = canvas.shape[0]
    total = sum(s["sure"] + s["hazirlik"] for s in config.COLLECT_PROTOCOL)
    while True:
        frame = cam.read()
        if frame is None:
            return False
        canvas[:] = faces.BG
        deneme = config.LOG_DIR == config.DENEME_LOG_DIR
        baslik = f"{'DENEME ' if deneme else ''}VERI TOPLAMA - katilimci {kisi}"
        faces._put_center(canvas, baslik, h // 2 - 120, 1.2, (40, 200, 240) if deneme else (255, 255, 255))
        if deneme:
            faces._put_center(canvas, "(asil veri setine karismaz: logs_deneme klasorune kaydediliyor)",
                              h // 2 - 85, 0.65, (40, 200, 240))
        _put_lines(canvas, [
            "Ekranda yazan talimatlari sirayla uygula.",
            "Her gorev degistiginde bip sesi gelir.",
            f"Toplam yaklasik {total / 60:.0f} dakika.",
            "Yuzun asagidaki kucuk goruntude net gorunsun.",
        ], h // 2 - 50, 0.8, (200, 200, 200))
        faces._put_center(canvas, "Hazir olunca BOSLUK tusuna bas", h // 2 + 110, 1.0, (80, 200, 80))
        faces.overlay_preview(canvas, frame, 0.25)
        cv2.imshow(window, canvas)
        key = cv2.waitKey(1) & 0xFF
        if key == SPACE:
            return True
        if key == ESC:
            return False


def run(cam, detector, canvas, classifier, logger, window, kisi, warn):
    """Protokolu calistirir. warn(canvas, frame, problem): kamera uyari ekrani."""
    if not _intro(cam, canvas, window, kisi):
        return
    steps = config.COLLECT_PROTOCOL
    gorev_no = 0
    i = 0
    while i < len(steps):
        step = steps[i]
        gorev_no += 1
        beep("next")
        start = time.time()
        typed = ""
        redo = False
        while True:
            frame = cam.read()
            if frame is None:
                return
            now = time.time()
            elapsed = now - start
            settling = elapsed < step["hazirlik"]
            left = step["hazirlik"] + step["sure"] - elapsed
            if left <= 0:
                break
            if not cam.healthy:
                # Bozuk goruntu: bu gorev bastan
                warn(canvas, frame, cam.problem)
                cv2.imshow(window, canvas)
                if cv2.waitKey(1) & 0xFF == ESC:
                    return
                logger.invalidate(gorev_no, "kamera sorunu")
                gorev_no += 1
                start, typed = time.time(), ""
                continue

            f = detector.process(frame, now * 1000)
            raw, label = classifier.update(f, now, frame)  # programin kendi tahmini (karsilastirma icin)
            if not settling:
                logger.log(now, frame, f, classifier.rule_label, raw, step["etiket"],
                           classifier.eyes_closed_long, classifier.rule_reason, classifier.model_label,
                           gorev=step["id"], gorev_no=gorev_no)

            _draw_step(canvas, overlay.annotate(frame, f, mesh=config.DRAW_MESH), step, i + 1,
                       len(steps), left, settling, typed)
            cv2.imshow(window, canvas)
            key = cv2.waitKeyEx(1)
            if key == -1:
                continue
            k = key & 0xFF
            if k == ESC:
                logger.invalidate(gorev_no, "yarida birakildi")
                return
            if step.get("yazma"):
                if k == 8:
                    typed = typed[:-1]
                elif 32 <= k < 127:
                    typed += chr(k)
            elif k == ord("r"):
                redo = True
                break
        if redo:
            logger.invalidate(gorev_no, "tekrar edildi")
            continue  # ayni gorev (i degismez), yeni gorev_no ile
        i += 1

    beep("end")
    h = canvas.shape[0]
    t_end = time.time()
    while time.time() - t_end < 4:
        frame = cam.read()
        canvas[:] = faces.BG
        faces._put_center(canvas, "BITTI - tesekkurler!", h // 2, 1.5, (80, 200, 80))
        faces._put_center(canvas, "Kayitlar kaydedildi.", h // 2 + 60, 0.9, (200, 200, 200))
        cv2.imshow(window, canvas)
        if cv2.waitKey(30) & 0xFF == ESC:
            break
