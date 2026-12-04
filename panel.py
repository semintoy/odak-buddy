"""Etiket paneli (python main.py --panel --kisi K001).

Her acilista once 30 sn ekran + klavye taramasi yapilir. Sonra kisi durumunu kendisi
etiketler. Yanlislikla basilmasin diye her komut NOKTA - RAKAM - NOKTA kombinasyonudur.
Etiket numarasi = tus (veri setinde de ayni numara):

  .1.  odakli calisiyor                         -> 1 ODAKLI               (gulen yuz)
  .2.  dikkat daginik: baska yere bakiyor       -> 2 DIKKAT_DAGINIK       (kizgin yuz)
  .3.  dikkat daginik: asagi (telefon, uyuklama) -> 3 DIKKAT_DAGINIK_ASAGI (kizgin yuz)
  .4.  ekranda yok                              -> 4 KISI_YOK             (saskin yuz)
  .0.  etiketi durdur (kayit bekler)
  .9.  son bolumu sil; tekrar .9. bir oncekini siler (geriye dogru)
  .5.  kamera goruntusunu buyut / kucult     .6.  yuz agi (landmark) cizimini ac / kapat
  ESC  bitir -> secim ekrani (program penceresinde):
         GERCEK VERI SETI (logs) / DENEME (logs_deneme) / SIL (cop) / KAYDA DEVAM
       Secim yapilana kadar kayit logs_bekleyen/ klasorunde durur.

Etiket, baska bir kombinasyon yazilana kadar acik kalir. Her etiket bir "bolum"dur
(veri_yonet.py'de gorev olarak gorunur; tek tek silinip geri alinabilir).

Tuslar: pynput kuruluysa HER PENCEREDE dinlenir (Word, tarayici...). Dinleyici sadece
son birkac tusu bellekte tutar, hicbir yere yazmaz. pynput yoksa / calismazsa
kombinasyonlar sadece program penceresi seciliyken calisir.
Normal yazida karismasin diye: noktadan hemen once (1 sn icinde) harf ya da rakam
yazildiysa kombinasyon sayilmaz (orn. "2.1.3" ya da "v1.2." komut degildir).

Dogruluk icin:
- Komuttan sonraki ilk saniyeler (kisi pozisyon alirken) kaydedilmez.
- Bir bolum bittiginde son PANEL_TAIL_TRIM_SEC saniye atilir (kisi komutu yazarken
  klavyeye bakar; o kareler yanlis etikete girmesin).
- Etiket yokken hicbir sey kaydedilmez.
"""
import queue
import sys
import time
from collections import deque

import cv2

import config
import faces
import overlay

ESC = 27
OTHER = "\0"   # harf/rakam/nokta disindaki tuslar (Enter, Shift...) - diziyi bozar


def beep(kind="next"):
    """Etiket degisince kisa ses (kisi ekrana bakmiyor olabilir)."""
    try:
        if sys.platform.startswith("win"):
            import winsound
            winsound.Beep(*((1200, 250) if kind == "next" else (700, 600)))
        else:
            print("\a", end="", flush=True)
    except Exception:
        pass


class ComboReader:
    """'.', rakam, '.' dizisini PANEL_COMBO_TIMEOUT_SEC icinde yakalar."""

    def __init__(self):
        self.keys = deque(maxlen=4)

    def feed(self, ch, now):
        self.keys.append((ch, now))
        if len(self.keys) < 3:
            return None
        (a, t0), (b, _), (c, t2) = list(self.keys)[-3:]
        if not (a == "." and c == "." and b.isdigit() and t2 - t0 <= config.PANEL_COMBO_TIMEOUT_SEC):
            return None
        if len(self.keys) == 4:
            prev, tp = self.keys[0]
            if prev.isalnum() and t0 - tp <= config.PANEL_PREV_CHAR_SEC:
                return None   # "2.1." gibi normal yazi
        self.keys.clear()
        return b

    def pending(self, now):
        """Ekranda gosterilecek yarim kombinasyon (orn. '.1')."""
        ks = list(self.keys)
        for i, (k, t) in enumerate(ks):
            if k == "." and now - t <= config.PANEL_COMBO_TIMEOUT_SEC:
                tail = "".join(x for x, _ in ks[i:])
                return tail if len(tail) < 3 and all(x in ".0123456789" for x in tail) else ""
        return ""


class GlobalKeys:
    """pynput ile her penceredeki tuslari okur. Basarisiz olursa ok=False."""

    def __init__(self):
        self.q = queue.Queue()
        self.ok = False
        self.listener = None
        try:
            from pynput import keyboard
            self.listener = keyboard.Listener(on_press=self._on_press)
            self.listener.daemon = True
            self.listener.start()
            self.listener.wait()
            self.ok = self.listener.running
        except Exception as e:
            print(f"[panel] tuslar her pencerede dinlenemiyor ({e}); sadece program penceresi")

    def _on_press(self, key):
        ch = getattr(key, "char", None)
        vk = getattr(key, "vk", None)
        if ch is None and vk is not None:
            if 96 <= vk <= 105:          # numpad rakamlari
                ch = str(vk - 96)
            elif vk == 110:              # numpad nokta
                ch = "."
        if not ch or not ch.isprintable():
            ch = OTHER
        self.q.put((ch, time.time()))

    def drain(self):
        while True:
            try:
                yield self.q.get_nowait()
            except queue.Empty:
                return

    def stop(self):
        if self.listener:
            self.listener.stop()


def _legend(canvas):
    gray = (170, 170, 170)
    rows = [
        (15, 30, [(".1.", "odakli", (80, 200, 80)), (".2.", "dikkat daginik", (60, 60, 230)),
                  (".3.", "asagi/telefon/uyku", (60, 60, 230)), (".4.", "ekranda yok", (40, 200, 240)),
                  (".0.", "durdur", gray), (".9.", "son bolumu sil", gray)]),
        (canvas.shape[1] // 2 + 10, 88, [(".5.", "kamera buyut", gray), (".6.", "yuz agi", gray),
                                         ("ESC", "bitir", gray)]),
    ]
    for x, y, items in rows:
        for key, text, color in items:
            cv2.putText(canvas, key, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2, cv2.LINE_AA)
            x += cv2.getTextSize(key, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)[0][0] + 6
            cv2.putText(canvas, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (210, 210, 210), 1,
                        cv2.LINE_AA)
            x += cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)[0][0] + 20


class Button:
    def __init__(self, key, text, sub, color, rect):
        self.key, self.text, self.sub, self.color, self.rect = key, text, sub, color, rect

    def hit(self, x, y):
        x0, y0, x1, y1 = self.rect
        return x0 <= x <= x1 and y0 <= y <= y1

    def draw(self, canvas, hover=False):
        x0, y0, x1, y1 = self.rect
        cv2.rectangle(canvas, (x0, y0), (x1, y1), self.color, -1 if hover else 3, cv2.LINE_AA)
        fg = (20, 20, 20) if hover else self.color
        font = cv2.FONT_HERSHEY_SIMPLEX
        for txt, scale, th, dy in ((self.text, 0.9, 2, -8), (self.sub, 0.55, 1, 24)):
            (tw, _), _ = cv2.getTextSize(txt, font, scale, th)
            cv2.putText(canvas, txt, ((x0 + x1 - tw) // 2, (y0 + y1) // 2 + dy), font, scale,
                        fg if txt == self.text else (fg if hover else (200, 200, 200)), th, cv2.LINE_AA)


def end_screen(canvas, window, kisi, totals, deneme_only):
    """Kaydin nereye kaydedilecegini sorar. Fare ile tiklanir ya da harf tusuna basilir.
    Donus: 'asil', 'deneme', 'sil' ya da 'devam'."""
    h, w = canvas.shape[:2]
    bw, bh, gap = 270, 120, 30
    specs = []
    if not deneme_only:
        specs.append(("asil", "G", "GERCEK VERI SETI", "G tusu - logs klasoru", (80, 200, 80)))
    specs += [("deneme", "D", "DENEME", "D tusu - logs_deneme", (40, 200, 240)),
              ("sil", "S", "SIL", "S tusu - cope (geri alinabilir)", (60, 60, 230)),
              ("devam", "K", "KAYDA DEVAM ET", "K tusu - geri don", (170, 170, 170))]
    total_w = len(specs) * bw + (len(specs) - 1) * gap
    x = (w - total_w) // 2
    y0 = h // 2 - 20
    buttons = []
    for choice, key, text, sub, color in specs:
        buttons.append((choice, Button(key, text, sub, color, (x, y0, x + bw, y0 + bh))))
        x += bw + gap

    state = {"mouse": (-1, -1), "click": None}

    def on_mouse(event, mx, my, flags, param):
        state["mouse"] = (mx, my)
        if event == cv2.EVENT_LBUTTONUP:
            state["click"] = (mx, my)

    cv2.setMouseCallback(window, on_mouse)
    confirm_delete_until = 0.0
    try:
        while True:
            now = time.time()
            canvas[:] = faces.BG
            faces.put_center(canvas, f"KAYIT BITTI - katilimci {kisi}", h // 2 - 190, 1.2,
                              (255, 255, 255))
            faces.put_center(canvas, _totals_line(totals), h // 2 - 145, 0.7, (200, 200, 200))
            faces.put_center(canvas, "Bu kayit nereye kaydedilsin?", h // 2 - 85, 1.0,
                              (255, 255, 160))
            if deneme_only:
                faces.put_center(canvas, f"({config.DENEME_KISI} deneme kodudur, gercek veri "
                                  "setine kaydedilemez)", h // 2 - 50, 0.6, (40, 200, 240))
            mx, my = state["mouse"]
            for choice, b in buttons:
                b.draw(canvas, hover=b.hit(mx, my))
            if now < confirm_delete_until:
                faces.put_center(canvas, "EMIN MISIN? Silmek icin SIL'e tekrar tikla (ya da S)",
                                  y0 + bh + 60, 0.8, (60, 60, 230))
            else:
                faces.put_center(canvas, "Emin degilsen DENEME'ye kaydet; sonra kontrol edip "
                                  "veri_yonet.py tasi ile gercek veri setine alabilirsin",
                                  y0 + bh + 60, 0.6, (160, 160, 160))
            cv2.imshow(window, canvas)

            picked = None
            key = cv2.waitKey(30)
            if key != -1:
                ch = chr(key & 0xFF).upper() if 32 <= (key & 0xFF) < 127 else ""
                picked = next((c for c, b in buttons if b.key == ch), None)
            if state["click"]:
                cx, cy = state["click"]
                state["click"] = None
                picked = next((c for c, b in buttons if b.hit(cx, cy)), None)
            if picked == "sil" and now >= confirm_delete_until:
                confirm_delete_until = now + 4   # ikinci tiklama/onay gerekir
                continue
            if picked:
                return picked
    finally:
        cv2.setMouseCallback(window, lambda *a: None)


def _totals_line(totals):
    names = {"1": "odakli", "2": "dikkat", "3": "asagi", "4": "yok"}
    return "  ".join(f".{k}. {names[k]} {int(totals[k]) // 60}:{int(totals[k]) % 60:02d}"
                     for k in "1234")


def run(cam, detector, canvas, classifier, logger, window, kisi, warn):
    labels = config.PANEL_LABELS
    combo = ComboReader()
    gkeys = GlobalKeys()
    active = None            # su anki etiket tusu ("1".."4") ya da None
    seg_start = 0.0
    gorev_no = 0
    done = []                # bitmis ve silinmemis bolumler: [(gorev_no, tus)] (.9. icin)
    pending = deque()        # henuz yazilmamis kayitlar (son saniyeler atilabilsin)
    totals = {k: 0.0 for k in labels}
    seg_secs = {}            # gorev_no -> kaydedilen sure (silinince toplamdan dusmek icin)
    message, message_until = "", 0.0
    last_t = time.time()
    h, w = canvas.shape[:2]
    deneme_only = kisi == config.DENEME_KISI
    view = {"big": config.BIG_CAMERA, "mesh": config.DRAW_MESH}
    key_mode = "tuslar HER PENCEREDE calisir" if gkeys.ok else \
        "tuslar sadece BU PENCERE seciliyken calisir"

    def flush(older_than):
        while pending and pending[0][0] <= older_than:
            args = pending.popleft()
            logger.log(*args[:-2], gorev=args[-2], gorev_no=args[-1])

    def end_segment():
        """Acik bolumu kapatir; son saniyeleri (kisi komut yazarken) atar."""
        nonlocal active
        if active is None:
            return
        pending.clear()
        done.append((gorev_no, active))
        active = None

    def delete(no, key):
        logger.invalidate(no, "panelde .9. ile silindi")
        totals[key] = max(0.0, totals[key] - seg_secs.pop(no, 0.0))

    def handle(cmd, now):
        nonlocal active, seg_start, gorev_no, message, message_until
        if cmd in labels:
            if cmd == active:
                message, message_until = f".{cmd}. zaten acik", now + 2
                return
            end_segment()
            gorev_no += 1
            active, seg_start = cmd, now
            beep("next")
            message, message_until = f"Etiket: .{cmd}. {labels[cmd]['ad']}", now + 2.5
        elif cmd == "0":
            end_segment()
            beep("end")
            message, message_until = "Etiket durduruldu, kayit yapilmiyor", now + 2.5
        elif cmd == "9":
            if active is not None:
                pending.clear()
                no, key = gorev_no, active
                active = None
            elif done:
                no, key = done.pop()
            else:
                no = None
            if no is not None:
                delete(no, key)
                message = (f"Bolum {no} (.{key}. {labels[key]['ad']}) silindi. "
                           f"Bir oncekini de silmek icin tekrar .9.")
            else:
                message = "Silinecek bolum yok"
            beep("end")
            message_until = now + 4
        elif cmd == "5":
            view["big"] = not view["big"]
            message, message_until = "kamera goruntusu " + ("BUYUK" if view["big"] else "kucuk"), now + 2
        elif cmd == "6":
            view["mesh"] = not view["mesh"]
            message, message_until = "yuz agi " + ("ACIK" if view["mesh"] else "KAPALI"), now + 2
        else:
            message, message_until = f".{cmd}. tanimli degil", now + 2

    try:
        while True:
            frame = cam.read()
            if frame is None:
                return None   # kamera tamamen koptu: kayit logs_bekleyen/ klasorunde kalir
            now = time.time()
            dt, last_t = now - last_t, now
            if not cam.healthy:
                warn(canvas, frame, cam.problem)
                cv2.imshow(window, canvas)
                if cv2.waitKey(1) & 0xFF == ESC:
                    end_segment()
                    choice = end_screen(canvas, window, kisi, totals, deneme_only)
                    if choice != "devam":
                        return choice
                if active is not None:   # bozuk goruntu: bu bolum gecersiz, etiket kapanir
                    pending.clear()
                    delete(gorev_no, active)
                    active = None
                continue

            f = detector.process(frame, now * 1000)
            raw, label = classifier.update(f, now, frame)

            recording = False
            if active is not None:
                spec = labels[active]
                if now - seg_start >= spec["hazirlik"]:
                    recording = True
                    totals[active] += dt
                    seg_secs[gorev_no] = seg_secs.get(gorev_no, 0.0) + dt
                    pending.append((now, frame, f, classifier.rule_label, raw, spec["etiket"],
                                    classifier.eyes_closed_long, classifier.rule_reason,
                                    classifier.model_label, spec["id"], gorev_no))
                    flush(now - config.PANEL_TAIL_TRIM_SEC)

            # --- ekran ---
            cam_img = overlay.annotate(frame, f, mesh=view["mesh"])
            prog = f"program: {label}" + (f" ({classifier.reason})" if classifier.reason else "")
            if active is not None:
                spec = labels[active]
                sub = (f"HAZIRLAN... ({spec['hazirlik'] - (now - seg_start):.0f} sn)" if not recording
                       else f"KAYIT  {now - seg_start - spec['hazirlik']:.0f} sn")
                faces.compose(canvas, cam_img, view["big"],
                              face=(config.CLASS_FACE[spec["etiket"]],
                                    f".{active}. {spec['ad']} | bolum {gorev_no} | {sub}"))
            else:
                faces.compose(canvas, cam_img, view["big"], lines=[
                    ("ETIKET YOK", 1.2, (200, 200, 200)),
                    ("kayit yapilmiyor", 0.8, (160, 160, 160)),
                    ("baslamak icin .1. .2. .3. .4.", 0.7, (160, 160, 160)),
                    (prog, 0.55, (130, 130, 130))])
            _legend(canvas)
            top = f"{'DENEME  ' if deneme_only else ''}katilimci {kisi}   |   {_totals_line(totals)}"
            cv2.putText(canvas, top, (15, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                        (40, 200, 240) if deneme_only else (190, 190, 190), 1, cv2.LINE_AA)
            cv2.putText(canvas, key_mode, (15, 88), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                        (150, 150, 150), 1, cv2.LINE_AA)
            p = combo.pending(now)
            if p:
                cv2.putText(canvas, f"komut: {p}_", (w - 200, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                            (255, 255, 160), 2, cv2.LINE_AA)
            if message and now < message_until:
                faces.put_center(canvas, message, h - 12, 0.7, (255, 255, 160))
            cv2.imshow(window, canvas)

            key = cv2.waitKey(1)
            if key != -1 and key & 0xFF == ESC:
                end_segment()
                choice = end_screen(canvas, window, kisi, totals, deneme_only)
                if choice != "devam":
                    return choice
                if gkeys.ok:
                    list(gkeys.drain())   # secim ekranindayken basilan tuslari unut
                combo.keys.clear()
                message, message_until = "Kayda devam: yeni etiket icin .1. - .4. yaz", now + 3
                continue
            if gkeys.ok:
                events = list(gkeys.drain())   # program penceresindeki tuslar da buradan gelir
            elif key != -1:
                k = key & 0xFF
                events = [(chr(k) if 32 <= k < 127 else OTHER, now)]
            else:
                events = []
            for ch, t in events:
                cmd = combo.feed(ch, t)
                if cmd is not None:
                    handle(cmd, now)
    finally:
        gkeys.stop()
        # Cikista acik bolumun son saniyeleri de atilir (kisi ESC'ye uzanirken)
        end_segment()
