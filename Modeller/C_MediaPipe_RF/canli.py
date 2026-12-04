"""Model C ve C+K canli kullanim: MediaPipe olculeri + Random Forest (tek kare).

Her tahminde (saniyede 5 kez):
  1. features_C: 13 olcum (bakis/bas/goz acilari, goz kirpma, asagi bakma, telefon, kisi)
     + 478 yuz noktasi (burna gore kaydirilmis, goz arasi mesafeye gore olceklenmis).
  2. C+K ise: 30 sn taramaya gore bagil 9 aci (features_K, MediaPipe acilariyla).
  3. Random Forest (landmark'lar PCA ile 20 boyuta) 4 etiketten birini secer.
Oznitelik kodu egitimle ortak: egitim/ozellikler.py.
"""
import joblib
import numpy as np

from egitim.ozellikler import C_SCALARS, features_C, features_K, kalibrasyon_ozeti
from model_karar import OgrenenModel
from state_classifier import Calibration


class Karar(OgrenenModel):
    def __init__(self, calibration, klasor, ad):
        super().__init__(calibration, ad)
        self.model = joblib.load(klasor / f"model_{ad}.joblib")
        self.k = ad == "CK"
        self._calib_kaynak, self._calib = None, None

    def calib(self):
        """Tarama ozeti (C+K icin); tarama yenilenirse yeniden hesaplanir."""
        if self._calib_kaynak is not self.cal:
            sweep = [dict(zip(Calibration.SAMPLE_COLUMNS, s)) for s in (self.cal.samples or [])]
            self._calib_kaynak, self._calib = self.cal, kalibrasyon_ozeti(self.cal.to_dict(), sweep)
        return self._calib

    def tahmin(self, frame, f, now):
        vals = [float(getattr(f, k)) for k in C_SCALARS]        # FaceFeatures alan adlari ayni
        vals[C_SCALARS.index("person_count")] = min(f.person_count, 1)
        x = features_C(vals, f.landmarks if f.face_present else None)
        if self.k:
            x = np.concatenate([x, features_K(self.calib(), f.gaze_yaw_deg, f.gaze_pitch_deg, f.yaw_deg,
                                              f.pitch_deg, f.look_down, f.face_present)])
        p = self.model.predict_proba(x[None])[0]
        return int(self.model.classes_[p.argmax()]), float(p.max())
