"""Model B ve B+K canli kullanim: klasik goruntu isleme oznitelikleri + SVM.

Her tahminde (saniyede 5 kez):
  1. features_B: gri ton + CLAHE + Gauss, yuz hizalama (afin), solvePnP bas pozu, EAR,
     goz bebegi (Otsu + morfoloji + kontur), HOG ve LBP; yuz yoksa Haar cascade.
  2. B+K ise: 30 sn taramaya gore bagil 9 aci (features_K, solvePnP acilariyla).
  3. SVM (PCA ile sikistirilmis oznitelikler) 4 etiketten birini secer.
Oznitelik kodu egitimle ortak: egitim/ozellikler.py.
"""
import joblib
import numpy as np

from egitim.ozellikler import features_B, features_K, kalibrasyon_ozeti, stack_B
from model_karar import OgrenenModel
from state_classifier import Calibration


class Karar(OgrenenModel):
    def __init__(self, calibration, klasor, ad):
        super().__init__(calibration, ad)
        self.model = joblib.load(klasor / f"model_{ad}.joblib")
        self.k = ad == "BK"
        self._calib_kaynak, self._calib = None, None

    def calib(self):
        """Tarama ozeti (B+K icin); tarama yenilenirse yeniden hesaplanir."""
        if self._calib_kaynak is not self.cal:
            sweep = [dict(zip(Calibration.SAMPLE_COLUMNS, s)) for s in (self.cal.samples or [])]
            self._calib_kaynak, self._calib = self.cal, kalibrasyon_ozeti(self.cal.to_dict(), sweep)
        return self._calib

    def tahmin(self, frame, f, now):
        x = stack_B(features_B(frame, f.landmarks if f.face_present else None, f.phone_conf,
                               min(f.person_count, 1)))
        if self.k:
            yaw, pitch = float(x[2]) * 90, float(x[3]) * 90       # solvePnP bas acilari
            face = bool(f.face_present) and x[0] == 1
            x = np.concatenate([x, features_K(self.calib(), yaw, pitch, yaw, pitch, 0.0, face)])
        # SVM'de karar predict ile verilir (egitimdeki gibi); olasilik yalnizca ekranda guven icin
        return int(self.model.predict(x[None])[0]), float(self.model.predict_proba(x[None])[0].max())
