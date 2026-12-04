"""Model B ve C icin oznitelik cikarma (egitimde ve canli sistemde ayni kod kullanilir).

MODEL B - KLASIK GORUNTU ISLEME oznitelikleri
    Yuzun / gozlerin YERI MediaPipe landmark'larindan alinir (konumlandirma). Bundan sonraki
    her adim klasik goruntu islemedir:
      1. On isleme      : gri ton, CLAHE (yerel histogram esitleme), Gauss bulaniklastirma
      2. Yuz hizalama   : iki goz merkezi sabit noktalara gelecek sekilde afin donusum
      3. Bas pozu       : solvePnP (6 yuz noktasi + genel 3B yuz modeli, pinhole kamera)
      4. EAR            : goz acikligi orani (Soukupova & Cech, 2016)
      5. Goz bebegi     : goz bolgesi -> maske -> Otsu esikleme -> morfolojik acma/kapama ->
                          en buyuk kontur -> agirlik merkezi (goz bebeginin konumu)
      6. Doku           : goz bolgesi ve yuzden HOG (yonlu gradyan histogrami), gozlerden LBP
      7. Yuz yoksa      : Viola-Jones (Haar cascade) ile yuz aranir
    + YOLO bilgisi (telefon guveni, katilimci var mi) - C ile ayni, boylece karsilastirma
      yalnizca yuzun nasil temsil edildigini olcer.

MODEL C - MEDIAPIPE OZNITELIKLERI
    MediaPipe'in hesapladigi bakis/bas acilari, goz blendshape'leri + normalize edilmis
    478 landmark (PCA egitim hattinda yapilir) + YOLO bilgisi.
"""
import math

import cv2
import numpy as np

# ------------------------------------------------------------------ landmark indeksleri
EYE_R = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]   # goruntude soldaki goz
EYE_L = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
EAR_R = [33, 160, 158, 133, 153, 144]     # p1..p6
EAR_L = [362, 385, 387, 263, 373, 380]
NOSE, CHIN, EYE_OUT_R, EYE_OUT_L, MOUTH_R, MOUTH_L = 1, 152, 33, 263, 61, 291

# Genel 3B yuz modeli (mm), kamera eksenleri: x saga, y asagi, z kameradan uzaga.
# Dik bakan yuzde donme matrisi ~ birim matris olur.
FACE_3D = np.array([
    (0.0, 0.0, 0.0),          # burun ucu
    (0.0, 330.0, 65.0),       # cene
    (-225.0, -170.0, 135.0),  # goruntude soldaki gozun dis kosesi
    (225.0, -170.0, 135.0),   # goruntude sagdaki gozun dis kosesi
    (-150.0, 150.0, 125.0),   # agiz sol kosesi
    (150.0, 150.0, 125.0),    # agiz sag kosesi
], dtype=np.float64)

CLAHE = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
HAAR = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
HOG_EYES = cv2.HOGDescriptor((64, 32), (16, 16), (8, 8), (8, 8), 9)    # iki goz serit: 756 boyut
HOG_FACE = cv2.HOGDescriptor((64, 64), (16, 16), (8, 8), (8, 8), 9)    # yuz: 1764 boyut
FACE_SIZE = 96
EYES_W, EYES_H = 64, 32


# ------------------------------------------------------------------ 1. on isleme
def preprocess(frame_bgr):
    """Gri ton + CLAHE (isik farklarini azaltir) + hafif Gauss bulaniklastirma (gurultu)."""
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    eq = CLAHE.apply(gray)
    return cv2.GaussianBlur(eq, (3, 3), 0)


def to_pixels(lm, shape):
    h, w = shape[:2]
    return lm[:, :2] * np.array([w, h], dtype=np.float32)


# ------------------------------------------------------------------ 2. hizalama
def align_face(gray, pts, size=FACE_SIZE):
    """Goz merkezlerini sabit konumlara getiren afin donusum (donme + olcek + oteleme)."""
    er, el = pts[EYE_R].mean(axis=0), pts[EYE_L].mean(axis=0)
    dst_r, dst_l = (0.30 * size, 0.38 * size), (0.70 * size, 0.38 * size)
    ang = math.degrees(math.atan2(el[1] - er[1], el[0] - er[0]))
    scale = (dst_l[0] - dst_r[0]) / max(np.linalg.norm(el - er), 1e-6)
    center = ((er[0] + el[0]) / 2, (er[1] + el[1]) / 2)
    M = cv2.getRotationMatrix2D(center, ang, scale)
    M[0, 2] += size / 2 - center[0]
    M[1, 2] += dst_r[1] - center[1]
    return cv2.warpAffine(gray, M, (size, size), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), M


# ------------------------------------------------------------------ 3. bas pozu
def head_pose_pnp(pts, shape):
    """solvePnP: 2B landmark'lar + 3B genel yuz modeli -> donme (Rodrigues) -> Euler acilari."""
    h, w = shape[:2]
    img_pts = pts[[NOSE, CHIN, EYE_OUT_R, EYE_OUT_L, MOUTH_R, MOUTH_L]].astype(np.float64)
    cam = np.array([[w, 0, w / 2], [0, w, h / 2], [0, 0, 1]], dtype=np.float64)   # odak ~ genislik
    # Baslangic tahmini: yuz kameranin ~1,5 m onunde, dik. Tahminsiz yinelemeli cozum zaman zaman
    # ayna (yanlis) cozume dusuyordu (MediaPipe ile yaw uyumu r=0,38 -> tahminle r=0,97).
    ok, rvec, tvec = cv2.solvePnP(FACE_3D, img_pts, cam, np.zeros(4), np.zeros((3, 1)),
                                  np.array([[0.0], [0.0], [1500.0]]), True, cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        return 0.0, 0.0, 0.0
    R, _ = cv2.Rodrigues(rvec)
    sy = math.hypot(R[0, 0], R[1, 0])
    pitch = math.degrees(math.atan2(R[2, 1], R[2, 2]))
    yaw = math.degrees(math.atan2(-R[2, 0], sy))
    roll = math.degrees(math.atan2(R[1, 0], R[0, 0]))
    return -yaw, pitch, -roll   # isaretler MediaPipe ile ayni olsun (yaw +: kisinin soluna)


# ------------------------------------------------------------------ 4. EAR
def eye_aspect_ratio(pts, idx):
    p1, p2, p3, p4, p5, p6 = (pts[i] for i in idx)
    return float((np.linalg.norm(p2 - p6) + np.linalg.norm(p3 - p5)) / (2 * max(np.linalg.norm(p1 - p4), 1e-6)))


# ------------------------------------------------------------------ 5. goz bebegi
def eye_roi(gray, pts, idx, out=(60, 30), pad=0.25):
    """Goz konturunun cevresinden ROI kirp; goz disini (cilt, kas) maskele."""
    poly = pts[idx]
    x0, y0 = poly.min(axis=0)
    x1, y1 = poly.max(axis=0)
    pw, ph = (x1 - x0) * pad, (y1 - y0) * pad + 2
    x0, y0, x1, y1 = int(max(x0 - pw, 0)), int(max(y0 - ph, 0)), int(x1 + pw), int(y1 + ph)
    crop = gray[y0:y1, x0:x1]
    if crop.size == 0 or crop.shape[0] < 3 or crop.shape[1] < 3:
        return None, None
    mask = np.zeros_like(crop)
    cv2.fillPoly(mask, [np.round(poly - [x0, y0]).astype(np.int32)], 255)
    crop = cv2.resize(crop, out, interpolation=cv2.INTER_LINEAR)
    mask = cv2.resize(mask, out, interpolation=cv2.INTER_NEAREST)
    return crop, mask


def find_pupil(roi, mask, debug=None):
    """Goz bebegi = goz icindeki en karanlik bolge.
    Otsu esigi yalnizca goz ici piksellerden hesaplanir -> ters ikili goruntu ->
    morfolojik acma (gurultu) + kapama (bosluk) -> en buyuk kontur -> agirlik merkezi.
    Donus: (u, v, alan_orani, bulundu) ; u, v in [-0.5, 0.5] (ROI merkezine gore)."""
    inside = roi[mask > 0]
    if inside.size < 20:
        return 0.0, 0.0, 0.0, 0.0
    t, _ = cv2.threshold(inside.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    binary = ((roi <= t) & (mask > 0)).astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, k)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, k)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if debug is not None:
        debug["esik"], debug["ikili"] = float(t), binary
    if not contours:
        return 0.0, 0.0, 0.0, 0.0
    c = max(contours, key=cv2.contourArea)
    m = cv2.moments(c)
    if m["m00"] < 1:
        return 0.0, 0.0, 0.0, 0.0
    cx, cy = m["m10"] / m["m00"], m["m01"] / m["m00"]
    h, w = roi.shape
    if debug is not None:
        debug["merkez"], debug["kontur"] = (cx, cy), c
    return cx / w - 0.5, cy / h - 0.5, float(cv2.contourArea(c) / max(mask.sum() / 255, 1)), 1.0


# ------------------------------------------------------------------ 6. doku: LBP
def _uniform_table():
    table = np.full(256, 58, dtype=np.uint8)   # duzgun olmayanlar -> 58
    k = 0
    for code in range(256):
        bits = [(code >> i) & 1 for i in range(8)]
        if sum(bits[i] != bits[(i + 1) % 8] for i in range(8)) <= 2:
            table[code] = k
            k += 1
    return table


UNIFORM = _uniform_table()


def lbp_hist(img):
    """Yerel ikili oruntu (8 komsu, yaricap 1), duzgun (uniform) 59 kutulu normalize histogram."""
    c = img[1:-1, 1:-1].astype(np.int16)
    code = np.zeros_like(c, dtype=np.uint8)
    neigh = [img[:-2, :-2], img[:-2, 1:-1], img[:-2, 2:], img[1:-1, 2:],
             img[2:, 2:], img[2:, 1:-1], img[2:, :-2], img[1:-1, :-2]]
    for i, n in enumerate(neigh):
        code |= ((n.astype(np.int16) >= c).astype(np.uint8) << i)
    h = np.bincount(UNIFORM[code].ravel(), minlength=59).astype(np.float32)
    return h / max(h.sum(), 1)


# ------------------------------------------------------------------ B oznitelik vektoru


def features_B(frame_bgr, landmarks, phone_conf=0.0, person=0.0, debug=None):
    """Bir kare icin B oznitelikleri.
    Donus: dict(geom=..., hog_eyes=756, hog_face=1764, lbp=118, yolo=2)."""
    gray = preprocess(frame_bgr)
    out = {"yolo": np.array([phone_conf, person], np.float32)}
    if landmarks is None:
        # Yuz yok: Viola-Jones ile yuz ara (yuz donuk / kismen gorunuyor olabilir)
        small = cv2.resize(gray, (320, 240))
        faces = HAAR.detectMultiScale(small, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40))
        geom = np.zeros(16, np.float32)
        geom[1] = 1.0 if len(faces) else 0.0
        out.update(geom=geom, hog_eyes=np.zeros(756, np.float32), hog_face=np.zeros(1764, np.float32),
                   lbp=np.zeros(118, np.float32))
        if debug is not None:
            debug.update(gri=gray, haar=faces)
        return out
    pts = to_pixels(landmarks, frame_bgr.shape)
    yaw, pitch, roll = head_pose_pnp(pts, frame_bgr.shape)
    ear_r, ear_l = eye_aspect_ratio(pts, EAR_R), eye_aspect_ratio(pts, EAR_L)
    pupils, lbps = [], []
    for side, idx in (("sag", EYE_R), ("sol", EYE_L)):
        roi, mask = eye_roi(gray, pts, idx)
        d = {} if debug is not None else None
        if roi is None:
            pupils += [0.0, 0.0, 0.0, 0.0]
            lbps.append(np.zeros(59, np.float32))
            continue
        pupils += list(find_pupil(roi, mask, d))
        lbps.append(lbp_hist(roi))
        if debug is not None:
            debug[f"goz_{side}"], debug[f"maske_{side}"], debug[f"pupil_{side}"] = roi, mask, d
    face, M = align_face(gray, pts)
    # iki goz seridi: hizalanmis yuzun ust-orta kismi
    eyes = cv2.resize(face[int(0.22 * FACE_SIZE):int(0.54 * FACE_SIZE), int(0.12 * FACE_SIZE):int(0.88 * FACE_SIZE)],
                      (EYES_W, EYES_H))
    geom = np.array([1.0, 1.0, yaw / 90, pitch / 90, roll / 90, ear_r, ear_l] + pupils + [0.0], np.float32)
    out.update(geom=geom, hog_eyes=HOG_EYES.compute(eyes).ravel(),
               hog_face=HOG_FACE.compute(cv2.resize(face, (64, 64))).ravel(),
               lbp=np.concatenate(lbps))
    if debug is not None:
        debug.update(gri=gray, hizali_yuz=face, goz_seridi=eyes, poz=(yaw, pitch, roll), ear=(ear_r, ear_l))
    return out


def stack_B(d):
    return np.concatenate([d["geom"], d["yolo"], d["hog_eyes"], d["hog_face"], d["lbp"]]).astype(np.float32)


B_BLOCKS = {"geom": (0, 16), "yolo": (16, 18), "hog_eyes": (18, 774), "hog_face": (774, 2538), "lbp": (2538, 2656)}


# ------------------------------------------------------------------ C oznitelik vektoru
C_SCALARS = ["face_present", "gaze_yaw_deg", "gaze_pitch_deg", "eye_yaw_deg", "eye_pitch_deg",
             "yaw_deg", "pitch_deg", "roll_deg", "blink_left", "blink_right", "look_down",
             "phone_conf", "person_count"]
ANGLE_CLIP = 90.0   # bas cok donunce bakis acisi fiziksel olmayan degerler alabiliyor -> kirp


def normalize_landmarks(lm):
    """478x3 landmark -> burun ucuna gore oteleme, goz arasi mesafeye gore olcek (x, y)."""
    p = lm[:, :2] - lm[NOSE, :2]
    io = np.linalg.norm(lm[EYE_R, :2].mean(0) - lm[EYE_L, :2].mean(0))
    return (p / max(io, 1e-6)).ravel().astype(np.float32)


def features_C(values, landmarks):
    """values: C_SCALARS sirasinda sayilar (CSV satiri ya da canli FaceFeatures)."""
    v = np.array(values, np.float32)
    v[1:8] = np.clip(v[1:8], -ANGLE_CLIP, ANGLE_CLIP) / ANGLE_CLIP
    lmf = normalize_landmarks(landmarks) if landmarks is not None else np.zeros(956, np.float32)
    return np.concatenate([v, lmf])


# ------------------------------------------------------------------ K: kisiye ozel kalibrasyon
# Her kisinin 30 sn ekran + klavye taramasindan "bu kisi odakliyken acilari ne" bilgisi.
# Ayni bakis acisi bir kiside klavye, digerinde telefon olabilir; kalibrasyona gore BAGIL
# acilar bu farki ortadan kaldirir.  calib = kalibrasyon_ozeti(...) ciktisi.

def kalibrasyon_ozeti(session_cal, sweep_rows):
    """session_cal: session_info['calibration'] (odak bolgesi sinirlari).
    sweep_rows: calibration_*.csv satirlari (dict) - taramadaki ortanca acilar icin."""
    def med(key):
        v = sorted(float(r[key]) for r in sweep_rows if r.get(key) not in (None, ""))
        return v[len(v) // 2] if v else 0.0
    c = dict(session_cal)
    c.update(gaze_yaw_med=med("gaze_yaw_deg"), gaze_pitch_med=med("gaze_pitch_deg"),
             head_yaw_med=med("head_yaw_deg"), head_pitch_med=med("head_pitch_deg"),
             look_down_med=med("look_down"))
    return c


def _rel(v, lo, hi):
    """Odak bolgesine gore konum: -1..1 bolgenin icinde, disinda |x|>1."""
    mid, half = (lo + hi) / 2, max((hi - lo) / 2, 1.0)
    return float(np.clip((v - mid) / half, -4, 4))


def features_K(calib, gaze_yaw, gaze_pitch, head_yaw, head_pitch, look_down, face):
    """Kalibrasyona gore bagil 9 oznitelik (yuz yoksa sifir).
    C+K: MediaPipe bakis/bas acilari.  B+K: solvePnP bas acilari (bakis yerine de bas kullanilir)."""
    if not face or not calib:
        return np.zeros(9, np.float32)
    g_y, g_p = float(np.clip(gaze_yaw, -90, 90)), float(np.clip(gaze_pitch, -90, 90))
    return np.array([
        _rel(g_y, calib["gaze_yaw_lo"], calib["gaze_yaw_hi"]),          # bakis odak bolgesinde mi (yatay)
        (g_p - calib["gaze_pitch_hi"]) / 30,                            # klavyenin ne kadar altinda
        (g_p - calib["gaze_pitch_med"]) / 30,                           # taramadaki tipik bakisa gore
        (g_y - calib["gaze_yaw_med"]) / 30,
        _rel(head_yaw, calib["head_yaw_lo"], calib["head_yaw_hi"]),     # bas odak bolgesinde mi
        (head_pitch - calib["head_pitch_hi"]) / 30,
        (head_pitch - calib["head_pitch_med"]) / 30,
        (head_yaw - calib["head_yaw_med"]) / 30,
        look_down - calib.get("look_down_med", 0.0),                     # gozle asagi bakma, kisiye gore
    ], np.float32)


# ------------------------------------------------------------------ netlik (bulanik kare tespiti)
NETLIK_ESIK = 0.6   # kaydin kendi ortancasinin %60'inin altindaki yuzlu kareler "bulanik olabilir"


def netlik(frame_bgr):
    """Laplacian varyansi: goruntunun ikinci turevinin (Laplacian) varyansi. Net goruntude kenarlar
    keskin -> Laplacian buyuk ve degisken -> varyans yuksek; bulanik goruntude (bas / kamera hareketi)
    kenarlar yumusak -> varyans dusuk. Kare 320x240'a kucultulerek olculur (gurultunun etkisi azalir).

    Dikkat (veride gorulen): varyans sahnenin DOKUSUNA da baglidir. Bos duvar (kisi yok) cok dusuk
    cikar ama bulanik degildir. Bu yuzden yalnizca YUZ GORUNEN karelerde ve kaydin kendi ortancasina
    GORE (goreli) yorumlanir. Kamera acisinin degismesini yakalamaz."""
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY) if frame_bgr.ndim == 3 else frame_bgr
    small = cv2.resize(gray, (320, 240), interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(small, cv2.CV_64F).var())
