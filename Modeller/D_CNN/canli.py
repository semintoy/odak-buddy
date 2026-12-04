"""Model D canli kullanim: CNN (MobileNetV3-Small), dogrudan kameradan gelen kareye bakar.

Her tahminde (saniyede 5 kez):
  1. Kare 224x168'e kucultulur (egitimdeki gibi INTER_AREA).
  2. 0-1 araligina olceklenir, RGB'ye cevrilir, ImageNet ortalamasi/std'si ile normalize edilir.
  3. ONNX model OpenCV DNN ile calistirilir (PyTorch gerekmez; Pi icin hafif); softmax -> 4 etiket.
Egitim: egitim/egit_cnn.py (PyTorch), sonra ONNX'e aktarilir.
"""
import cv2
import numpy as np

from model_karar import OgrenenModel

BOYUT = (224, 168)   # (genislik, yukseklik), egitim/veri_hazirla.py D_SIZE
MEAN = np.array([0.485, 0.456, 0.406]) * 255
STD = np.array([0.229, 0.224, 0.225]).reshape(1, 3, 1, 1)


class Karar(OgrenenModel):
    def __init__(self, calibration, klasor, ad):
        super().__init__(calibration, ad)
        self.net = cv2.dnn.readNetFromONNX(str(klasor / "model_D.onnx"))

    def tahmin(self, frame, f, now):
        img = cv2.resize(frame, BOYUT, interpolation=cv2.INTER_AREA)
        blob = (cv2.dnn.blobFromImage(img, 1 / 255.0, swapRB=True, mean=MEAN) / STD).astype(np.float32)
        self.net.setInput(blob)
        z = self.net.forward()[0]
        p = np.exp(z - z.max())
        p /= p.sum()
        return int(p.argmax()) + 1, float(p.max())
