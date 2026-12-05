# Kod haritası: "Bu nerede?" sorusunun cevabı

Bu dosya, kodu hocaya anlatırken her adımın **hangi dosyada, hangi fonksiyonda** olduğunu gösterir. Proje üç yolculuktan oluşur:

1. **Veri seti çekme:** kamera → ölçüm → kişinin verdiği etiket → dosya
2. **Model öğrenme:** dosyalar → öznitelik → eğitim → kişi bazında değerlendirme
3. **Canlı karar:** kamera → ölçüm → eğitilmiş model → ekranda yüz ifadesi. Raspberry Pi'de çalışacak kısım bu.

Fonksiyon adını VS Code'da **Ctrl+Shift+F** ile aratarak doğrudan bulabilirsin.

---

## 1) Veri seti nasıl çekiliyor?

`2_KAYIT_BASLAT.bat` dosyası `python main.py --panel --kisi K001` komutunu çalıştırır.

| Sıra | Ne oluyor? | Dosya → fonksiyon |
|---|---|---|
| 1 | Katılımcı kodu kontrol edilir (K001 biçimi, daha önce kullanıldı mı) | `main.py` → `check_participant_code()` |
| 2 | Kamera açılır: Pi'de Pi kamerası, Windows'ta DirectShow. Siyah ya da donmuş kare algılanır | `camera.py` → `Camera.read()`, `Camera._check()` |
| 3 | **30 sn kalibrasyon:** kişi ekranı ve klavyeyi gözleriyle tarar, her karenin ölçümü toplanır | `main.py` → `calibrate()` |
| 4 | Toplanan ölçümlerden kişinin "odaklı bölgesi" hesaplanır (yüzdelik + pay) | `state_classifier.py` → `Calibration.from_sweep()` |
| 5 | Her karede yüz ölçülür: 478 nokta, baş açıları, iris, göz kırpma | `focus_detector.py` → `FocusDetector.process()` |
| 6 | Aynı karede YOLO telefon ve kişi arar (ayrı iş parçacığında) | `phone_detector.py` → `PhoneDetector`, `OnnxYolo.predict()` |
| 7 | Yalnızca katılımcı sayılır, arka plandaki insanlar ayrılır | `focus_detector.py` → `select_participant()` |
| 8 | Kişi `.1.` `.2.` `.3.` `.4.` yazar; yazdığı etiket kaydın gerçek etiketidir | `panel.py` → `ComboReader.feed()`, `run()` |
| 9 | Komuttan sonraki ilk saniyeler ve bölüm sonundaki 1,5 sn atılır (geçiş anları) | `panel.py` → `run()` (`hazirlik`, `PANEL_TAIL_TRIM_SEC`) |
| 10 | Satır (saniyede 5) ve fotoğraf (yarım saniyede bir) + yüz noktaları (.npy) yazılır | `data_logger.py` → `DataLogger.log()` |
| 11 | Her karenin netliği ölçülür (**Laplacian varyansı**) | `egitim/ozellikler.py` → `netlik()` |
| 12 | `.9.` son bölümü siler (silinenler çöpe taşınır, geri alınabilir) | `panel.py` → `run()` → `delete()`, `data_logger.py` → `invalidate()` |
| 13 | ESC: kayıt gerçek veri setine, denemeye ya da çöpe taşınır | `panel.py` → `end_screen()`, `main.py` → `finalize_session()` |
| 14 | Kayıttan sonra kareler tek tek incelenir, hatalılar silinir | `kare_incele.py`, `veri_yonet.py` |
| 15 | Fotoğrafsız veri seti (Excel/CSV) üretilir | `veri_seti_disa_aktar.py` |

---

## 2) Model nasıl öğreniyor?

`4_MODEL_EGIT.bat` bunların hepsini sırayla çalıştırır.

| Sıra | Ne oluyor? | Dosya → fonksiyon |
|---|---|---|
| 1 | **Kişi bazında bölme:** 3 test kişisi en başta ayrılır, kalanlarda 4 katlı GroupKFold uygulanır | `egitim/bolme.py` → `test_people()`, `split()` |
| 2 | Kayıtlardaki her fotoğraftan öznitelikler çıkarılır | `egitim/veri_hazirla.py` → `main()` |
| 3 | **Model A:** elle yazılmış kurallar (kayıttaki kural kararı ölçülür) | `state_classifier.py` → `StateClassifier.raw_label()`, `egitim/egit_klasik.py` → `evaluate_A()` |
| 4 | **Model B:** klasik görüntü işleme öznitelikleri → PCA → SVM | `egitim/ozellikler.py` → `features_B()`, `egitim/egit_klasik.py` → `model_B()` |
| 5 | **Model C:** MediaPipe ölçümleri + yüz noktaları → Random Forest | `egitim/ozellikler.py` → `features_C()`, `egitim/egit_klasik.py` → `model_C()` |
| 6 | **+K:** ölçümler kişinin kendi kalibrasyonuna göre bağıl hale getirilir | `egitim/ozellikler.py` → `kalibrasyon_ozeti()`, `features_K()` |
| 7 | **Model D:** MobileNetV3 CNN, ham fotoğraftan (transfer öğrenme) | `egitim/egit_cnn.py` → `make_model()`, `train()` |
| 8 | **Model C2sn (canlıdaki):** 13 ölçüm + son 2 saniyenin ortalaması, oynaklığı, değişimi → Random Forest | `egitim/egit_zaman.py` → `window_feats()`, `main()` |
| 9 | Doğruluk, makro F1, karışıklık matrisi, kişi başı doğruluk | `egitim/egit_klasik.py` → `metrics()` |
| 10 | Karşılaştırma tablosu ve grafikler | `egitim/sonuc_raporu.py` |
| 11 | Deneyler: pencere uzunluğu, tepki gecikmesi, landmark ölçümleri, hata analizi | `egitim/deneyler/` |
| 12 | Her model kendi klasörüne kopyalanır (canlı deneme + rapor) | `claude_devam/model_klasorleri.py` → `Modeller/` |

---

## 3) Canlı sistem nasıl karar veriyor? (Pi'de çalışacak kısım)

`6_CANLI_DENE.bat` dosyası `python main.py --windowed` komutunu çalıştırır. Bu modda hiçbir şey kaydedilmez.
Raspberry Pi'de `pi/PI_BASLAT.sh` aynı şeyi `python main.py --robot` ile çalıştırır: tam ekranda yalnızca yüz (kurulum: `pi/PI_OKU.txt`).

| Sıra | Ne oluyor? | Dosya → fonksiyon |
|---|---|---|
| 1 | 30 sn kalibrasyon (veri setindekiyle aynı) | `main.py` → `calibrate()` |
| 2 | Hangi modelin karar vereceği seçilir (`config.KARAR_MODELI = "C2sn"`), model `Modeller/` klasöründen yüklenir | `model_karar.py` → `make_classifier()` |
| 3 | Her karede yüz ölçülür, YOLO eklenir | `focus_detector.py` → `FocusDetector.process()` |
| 4 | Kurallar her karede yine çalışır (karşılaştırma ve "uyukluyor" uyarısı için) | `state_classifier.py` → `StateClassifier.update()` |
| 5 | Model saniyede 5 kez karar verir: son 2 sn'nin ölçümleri → Random Forest | `Modeller/C2sn_Zaman_Penceresi/canli.py` → `Karar.tahmin()` |
| 6 | Kararın numarası (1–4) ekrandaki duruma çevrilir | `model_karar.py` → `to_label()`, `OgrenenModel.update()` |
| 7 | Ekranda yüz ifadesi: gülen, kızgın ya da şaşkın | `faces.py` → `draw_face()`, `compose()` |
| 8 | Kamera görüntüsüne yüz ağı, iris, baş ve bakış okları, YOLO kutuları çizilir | `overlay.py` → `annotate()` |

---

## Ders konuları kodun neresinde?

| Konu | Dosya → fonksiyon |
|---|---|
| Gri ton, **CLAHE** (yerel histogram eşitleme), **Gauss** bulanıklaştırma | `egitim/ozellikler.py` → `preprocess()` |
| **Afin dönüşüm** ile yüz hizalama | `egitim/ozellikler.py` → `align_face()` |
| **solvePnP** ile baş pozu (2B noktalar + 3B yüz modeli) | `egitim/ozellikler.py` → `head_pose_pnp()` |
| **EAR** (göz açıklık oranı) | `egitim/ozellikler.py` → `eye_aspect_ratio()` |
| **Otsu eşikleme**, **morfoloji** (açma/kapama), **kontur**, **moment** ile gözbebeği | `egitim/ozellikler.py` → `find_pupil()` |
| **HOG** (yönlü gradyan histogramı) | `egitim/ozellikler.py` → `HOG_EYES`, `HOG_FACE`, `features_B()` |
| **LBP** (yerel ikili örüntü) | `egitim/ozellikler.py` → `lbp_hist()` |
| **Haar cascade** (Viola–Jones), yüz bulunamazsa | `egitim/ozellikler.py` → `HAAR`, `features_B()` |
| **Laplacian varyansı** (bulanıklık) | `egitim/ozellikler.py` → `netlik()` |
| Adımların tek resimde görselleştirilmesi | `egitim/adim_adim_gorsel.py` |
| **MediaPipe** yüz noktaları, blendshape, dönüşüm matrisi → Euler açıları | `focus_detector.py` → `process()`, `_euler_from_matrix()` |
| **İris** → göz açısı (bakış = baş + göz) | `focus_detector.py` → `_eye_offset()`, `_offset_to_deg()`, `_eye_gaze()` |
| **YOLO**: letterbox, ONNX + OpenCV DNN, **NMS** | `phone_detector.py` → `OnnxYolo.predict()` |
| Kalibrasyon: yüzdelik + pay ile odaklı bölge | `state_classifier.py` → `_range()`, `Calibration.from_sweep()` |
| Çoğunluk oyu ile yumuşatma | `state_classifier.py` → `StateClassifier.update()` |
| **PCA + SVM**, **Random Forest** | `egitim/egit_klasik.py` → `model_B()`, `model_C()` |
| **CNN**, transfer öğrenme, veri artırma | `egitim/egit_cnn.py` |
| **Zaman penceresi** (video = zaman bilgisi) | `egitim/egit_zaman.py` → `window_feats()`, canlıda `Modeller/C2sn_Zaman_Penceresi/canli.py` |
| **Kişi bazında doğrulama** (GroupKFold, sabit test kişileri) | `egitim/bolme.py` |
| Landmark'lardan türetilmiş ölçümler (yüz büyüklüğü vb.) | `egitim/deneyler/landmark_deneyi.py` → `landmark_olculeri()` |

---

## Dosyalar tek bakışta

| Dosya | Görevi |
|---|---|
| `main.py` | Başlangıç noktası: kalibrasyon, sonra canlı mod ya da etiket paneli |
| `config.py` | Bütün ayarlar tek yerde: klasörler, kamera, etiketler, eşikler, kayıt, panel |
| `camera.py` | Kamera (Pi kamerası / webcam), bozuk kare kontrolü |
| `focus_detector.py` | MediaPipe ölçümleri + YOLO'nun eklenmesi + katılımcı filtresi |
| `phone_detector.py` | YOLO11n telefon ve kişi tespiti |
| `state_classifier.py` | Kalibrasyon ve kurallar (model A) |
| `model_karar.py` | Ekrandaki yüzü belirleyecek modeli seçer ve yükler |
| `panel.py` | Etiket paneli: `.1.`–`.4.` komutları, bölümler, `.9.` silme, kayıt sonu seçim ekranı |
| `data_logger.py` | Kayıt: `labels.csv`, fotoğraflar, yüz noktaları, oturum bilgisi |
| `overlay.py`, `faces.py` | Ekrandaki çizimler ve yüz ifadeleri |
| `veri_yonet.py`, `kare_incele.py` | Kayıtları listeleme, silme, geri alma, kare kare inceleme |
| `veri_seti_disa_aktar.py` | Fotoğrafsız veri seti (Excel + CSV) |
| `egitim/` | Öznitelikler, eğitimler, sonuçlar, deneyler |
| `pi/` | Raspberry Pi kurulumu ve robot modu başlatıcısı (`PI_OKU.txt`) |
| `Modeller/` | Her model ayrı klasörde: canlı kodu (`canli.py`), model dosyası, deneme ve eğitim başlatıcıları, raporu |
| `claude_devam/` | Raporları, rehberi ve kılavuzu üreten kodlar; Claude için devam notu |
