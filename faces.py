"""Ekranda gosterilen yuz ifadeleri (OpenCV ile cizilir, harici gorsel gerekmez)."""
import cv2
import numpy as np

BG = (30, 30, 30)
COLORS = {  # BGR
    "happy": (80, 200, 80),
    "angry": (60, 60, 230),
    "surprised": (40, 200, 240),
}
TEXTS = {
    "happy": "ODAKLI - Harika gidiyorsun!",
    "angry": "DIKKAT DAGINIK - Ekrana don!",
    "surprised": "NEREDESIN? Kimse yok",
}
INK = (25, 25, 25)


_FACE_CACHE = {}   # (tur, yukseklik, genislik) -> cizilmis yuz; her karede yeniden cizmemek icin


def draw_face(canvas, kind, subtitle=""):
    """Yuz bir kez cizilip saklanir; her karede yalnizca alt yazi yenilenir."""
    h, w = canvas.shape[:2]
    key = (kind, h, w)
    if key not in _FACE_CACHE:
        _FACE_CACHE[key] = _render_face(np.empty_like(canvas), kind)
    canvas[:] = _FACE_CACHE[key]
    if subtitle:
        _put_center(canvas, subtitle, int(h * 0.93), 0.7, (200, 200, 200))
    return canvas


def _render_face(canvas, kind):
    h, w = canvas.shape[:2]
    canvas[:] = BG
    r = int(min(h, w) * 0.32)
    cx, cy = w // 2, int(h * 0.44)
    t = max(4, r // 18)  # cizgi kalinligi

    cv2.circle(canvas, (cx, cy), r, COLORS[kind], -1, cv2.LINE_AA)

    ex, ey = int(r * 0.38), int(r * 0.25)
    eye_r = int(r * (0.16 if kind == "surprised" else 0.11))
    for sx in (-1, 1):
        cv2.circle(canvas, (cx + sx * ex, cy - ey), eye_r, INK, -1, cv2.LINE_AA)

    if kind == "happy":
        cv2.ellipse(canvas, (cx, cy + int(r * 0.12)), (int(r * 0.5), int(r * 0.4)),
                    0, 15, 165, INK, t, cv2.LINE_AA)
    elif kind == "angry":
        # Catik kaslar
        for sx in (-1, 1):
            p1 = (cx + sx * int(r * 0.15), cy - int(r * 0.38))
            p2 = (cx + sx * int(r * 0.60), cy - int(r * 0.55))
            cv2.line(canvas, p1, p2, INK, t + 2, cv2.LINE_AA)
        # Asagi kivrik agiz
        cv2.ellipse(canvas, (cx, cy + int(r * 0.62)), (int(r * 0.42), int(r * 0.25)),
                    0, 200, 340, INK, t, cv2.LINE_AA)
    elif kind == "surprised":
        # Kalkik kaslar
        for sx in (-1, 1):
            cv2.ellipse(canvas, (cx + sx * ex, cy - int(r * 0.52)), (int(r * 0.2), int(r * 0.1)),
                        0, 200, 340, INK, t, cv2.LINE_AA)
        # O seklinde agiz
        cv2.ellipse(canvas, (cx, cy + int(r * 0.45)), (int(r * 0.17), int(r * 0.24)),
                    0, 0, 360, INK, t, cv2.LINE_AA)

    _put_center(canvas, TEXTS[kind], int(h * 0.86), 1.1, COLORS[kind])
    return canvas


def _put_center(img, text, y, scale, color):
    font = cv2.FONT_HERSHEY_SIMPLEX
    th = 2
    (tw, _), _ = cv2.getTextSize(text, font, scale, th)
    max_w = img.shape[1] - 20
    if tw > max_w:   # sigmiyorsa kucult
        scale *= max_w / tw
        th = 1 if scale < 0.6 else 2
        (tw, _), _ = cv2.getTextSize(text, font, scale, th)
    cv2.putText(img, text, ((img.shape[1] - tw) // 2, y), font, scale, color, th, cv2.LINE_AA)


def overlay_preview(canvas, frame, scale=0.25):
    """Kamera goruntusunu sag alt koseye kucuk olarak ekler."""
    h, w = canvas.shape[:2]
    pw = int(w * scale)
    ph = int(frame.shape[0] * pw / frame.shape[1])
    small = cv2.resize(frame, (pw, ph))
    canvas[h - ph - 10:h - 10, w - pw - 10:w - 10] = small
    return canvas


def new_canvas(w=1280, h=720):
    return np.zeros((h, w, 3), dtype=np.uint8)


TOP_BAR = 100   # ust kisimda panel bilgileri icin bos alan


def compose(canvas, cam_img, big, face=None, lines=()):
    """Ekrani kurar.
    big=True : solda buyuk kamera goruntusu (landmark cizimli), sagda yuz / yazilar.
    big=False: ortada yuz / yazilar, sag altta kucuk kamera goruntusu.
    face: (tur, alt_yazi) ya da None.  lines: [(yazi, olcek, renk)] yuzun yerine ortalanir."""
    h, w = canvas.shape[:2]
    canvas[:] = BG
    region = np.zeros((h - TOP_BAR, w // 2 if big else w, 3), dtype=np.uint8)
    if face:
        draw_face(region, face[0], face[1])
    else:
        region[:] = BG
        rh = region.shape[0]
        for i, (text, scale, color) in enumerate(lines):
            _put_center(region, text, int(rh * 0.42) + i * int(48 * scale + 10), scale, color)
    if not big:
        canvas[TOP_BAR:, :] = region
    if big:
        canvas[TOP_BAR:, w // 2:] = region
        ch = int(cam_img.shape[0] * (w // 2) / cam_img.shape[1])
        y0 = TOP_BAR + max(0, (h - TOP_BAR - ch) // 2)
        canvas[y0:y0 + ch, 0:w // 2] = cv2.resize(cam_img, (w // 2, ch))
    elif cam_img is not None:
        overlay_preview(canvas, cam_img, 0.25)
    return canvas
