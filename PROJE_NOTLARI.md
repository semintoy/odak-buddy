# Odak Buddy: Proje Notları

*Claude Code ile yapılan çalışma oturumunun özeti (2 Aralık 2026)*

---

## 1. Projenin amacı

Raspberry Pi 5, kamera modülü ve bir ekranla çalışan bir **odak takip sistemi**:

- Kamera, masada çalışan kişiyi izler.
- MediaPipe ile kişinin nereye baktığı tespit edilir.
- Durum **etiketli veri** olarak kaydedilir (veri seti oluşturmak için).
- Ekranda duruma göre bir **yüz ifadesi** gösterilir.

| Etiket | Anlamı | Ekrandaki yüz |
|---|---|---|
| `ODAKLI` | Ekrana bakıyor, çalışıyor | 😊 Gülen (yeşil) |
| `SAGA_BAKIYOR` | Kafası sağa dönük | 😠 Kızgın (kırmızı) |
| `SOLA_BAKIYOR` | Kafası sola dönük | 😠 Kızgın (kırmızı) |
| `ASAGI_BAKIYOR` | Aşağı bakıyor (telefonla oynuyor olabilir) **veya** gözleri 1,5 saniyeden uzun kapalı (uyukluyor) | 😠 Kızgın (kırmızı) |
| `KISI_YOK` | 2 saniyeden uzun süre yüz görünmüyor (kalkıp gitmiş) | 😮 Şaşkın (sarı) |

---

## 2. Sistem nasıl çalışıyor?

```
Kamera (Pi Camera / webcam)
   ↓  görüntü
MediaPipe Face Landmarker  →  yüzde 478 nokta + göz ifadeleri (blendshapes)
   ↓
Özellik çıkarma
   • GÖZ (asıl ölçü): irisin göz köşeleri arasındaki konumu → gözün baş içindeki açısı
   • BAŞ: yüzün 3B dönüş matrisi → başın sağa/sola ve aşağı açısı
   • BAKIŞ = baş açısı + göz açısı  (kişinin gerçekte nereye baktığı)
   • eyeBlink    : gözler kapalı mı → uyuklama
   • eyeLookDown : gözlerle aşağı bakma → telefon
   ↓
Kural tabanlı sınıflandırma (kalibrasyona göre fark + eşikler)
   ↓
Yumuşatma (son 1 saniyedeki çoğunluk etiketi → titreme olmaz)
   ↓                                   ↓
Ekranda yüz ifadesi              Etiketli veri kaydı (CSV + kareler)
```

### Kalibrasyon
Program açılınca **30 saniyelik odaklı kalibrasyonu** başlar: kişi bu sürede **ekranı ve klavyeyi gözleriyle baştan başa tarar** (köşeler, kenarlar, klavyenin her yeri), çalışırken nasıl bakıyorsa öyle. Bu sırada ölçülen **bakış** (baş + göz) değerlerinin kapsadığı alan (+ küçük pay) "odaklı" bölge olur. Ayrıca baş için daha geniş bir alan öğrenilir: baş bu alanın dışına dönerse gözler ekranda gibi görünse bile dikkat dağılmış sayılır. Bu alanın sağına/soluna çıkmak SAĞA/SOLA, klavyenin altına inmek AŞAĞI sayılır. Tarama örnekleri oturum klasörüne `calibration_<saat>.csv` olarak kesin `ODAKLI` etiketli veri şeklinde kaydedilir. (İlk testte tek noktalı 3 sn kalibrasyon yüzünden ekranın sadece sol yarısı odaklı sayılıyordu; bu yüzden değiştirildi.) Böylece kamera ekranın üstünde, altında ya da yanında dursa da sistem doğru çalışır. `k` tuşuyla kalibrasyon tekrar yapılabilir.

---

## 3. Dosyalar

| Dosya | Görevi |
|---|---|
| `main.py` | Ana program: kamera döngüsü, tam ekran görüntü, tuş kontrolleri |
| `config.py` | **Tüm ayarlar ve eşik değerleri** (ince ayar buradan yapılır) |
| `camera.py` | Pi'de Picamera2'yi, bilgisayarda webcam'i otomatik kullanır |
| `focus_detector.py` | MediaPipe ile yüz özelliklerini çıkarır |
| `state_classifier.py` | Etiket kuralları, kalibrasyon, yumuşatma |
| `faces.py` | Gülen, kızgın ve şaşkın yüzleri çizer |
| `data_logger.py` | CSV ve görüntü kaydı |
| `models/face_landmarker.task` | MediaPipe yüz modeli |
| `README.md` | Kurulum ve kullanım talimatları |

---

## 4. Çalıştırma

**Raspberry Pi 5:**
```bash
sudo apt install -y python3-picamera2 python3-venv
python3 -m venv --system-site-packages venv
source venv/bin/activate
pip install mediapipe opencv-python
python main.py
```

**Bilgisayarda deneme (webcam):**
```
python main.py --windowed
```

### Tuşlar
| Tuş | İşlev |
|---|---|
| `q` / `Esc` | Çıkış |
| `k` | Yeniden kalibrasyon |
| `p` | Kamera önizlemesini aç/kapat |
| `d` | Hata ayıklama: açılar, eşikler, FPS |
| `1`–`4` | Elle gerçek etiket gir (1 ODAKLI, 2 DİKKAT DAĞINIK, 3 AŞAĞI/TELEFON/UYKU, 4 KİŞİ YOK) |
| `0` | Elle etiketi temizle |

---

## 4b. Veri toplama (katılımcılarla) — `--collect`

Etiketleri **talimattan** yazan yönlendirmeli mod. Her katılımcı için:
```
python main.py --collect --kisi K001
```
1. 30 sn ekran + klavye taraması (kişiye özel kalibrasyon, hepsi `1 ODAKLI`)
2. Başlangıç ekranında **BOŞLUK** → görevler sırayla gelir, her görevde **bip** sesi çalar (~5 dk):

| Görev | Etiket |
|---|---|
| Metni oku, klavyeye bakarak cümle yaz, ekranı tara | 1 ODAKLI |
| Başını sağa/sola çevir, sadece gözle sağa/sola bak, yukarı bak | 2 DIKKAT_DAGINIK |
| Telefona bak, uyukluyormuş gibi yap | 3 DIKKAT_DAGINIK_ASAGI |
| Kalk ve kameradan çık | 4 KISI_YOK |

- Her görevin ilk 1,5–5 saniyesi (pozisyon alma) **kaydedilmez** → geçişler veriyi kirletmez.
- Kişi talimata uymadıysa **`r`**: görev tekrarlanır, eski kayıtları silinir / `gecerli=0` olur.
- **ESC**: çıkış (o ana kadarki veri kalır).
- Görev listesi ve süreleri `config.py` → `COLLECT_PROTOCOL`.
- Oturum klasörü: `logs/session_<tarih>_K01/`. Kareler 0,5 sn'de bir: `K01_<görevno>_<görev>_<ms>.jpg` (+ `.npy` yüz noktaları).
- Model eğitirken: `gecerli=1` satırları ve `elle_etiket` kullanılır; test için **kişi bazında** ayırın (aynı kişi hem eğitimde hem testte olmasın).



Her çalıştırmada yeni bir oturum klasörü açılır:

```
logs/session_YYYYMMDD_HHMMSS/
├── labels.csv                  # saniyede 5 satır
└── frames/<NO_ETIKET>/<zaman>.jpg # 2 saniyede bir kare
                    <zaman>.npy # o karenin 478 yüz noktası
```

**CSV sütunları:**
- `etiket_no` / `etiket`: **1 ODAKLI** (gülen), **2 DIKKAT_DAGINIK** (kızgın), **3 DIKKAT_DAGINIK_ASAGI** (kızgın; telefon/uyku), **4 KISI_YOK** (şaşkın). `ana_etiket`: 3 sınıflı karşılığı
- `elle_etiket_no` / `elle_etiket`: kişinin tuşla girdiği **gerçek** durum. Model eğitirken bu öncelikli; sistemin doğruluğunu ölçmek için de kullanılır.
- `detay` / `anlik_detay`: iç durum (SAGA_BAKIYOR, SOLA_BAKIYOR, ASAGI_BAKIYOR...). Dikkat dağınıklığının türü kaybolmasın diye tutulur.
- Kare klasörleri: `frames/1_ODAKLI`, `frames/2_DIKKAT_DAGINIK`, `frames/3_DIKKAT_DAGINIK_ASAGI`, `frames/4_KISI_YOK`
- `calibration_<saat>.csv`: 30 sn'lik tarama, hepsi `1 ODAKLI`
- `yaw_ratio`, `pitch_ratio`, `yaw_deg`, `pitch_deg`, `roll_deg`: kafa yönü
- `blink_left`, `blink_right`, `look_down`, `eyes_closed_long`: göz bilgileri
- `image_file`: o satıra ait kaydedilmiş kare (varsa)

---

## 6. Yeterli veri toplayamazsak: hazır veri setleri

Bizim beş etiketimizle birebir hazır gelen bir veri seti yok. Ancak sistem fotoğrafın kendisinden değil MediaPipe'ın çıkardığı özelliklerden karar verdiği için, hazır veri setlerini aynı koddan geçirip bizim formatımıza çevirebiliriz.

| Konu | Veri seti | Not |
|---|---|---|
| Sağa / sola / aşağı (kafa yönü) | **BIWI Kinect Head Pose** | 20 kişi, 15 binden fazla kare, kafa açıları hazır |
| | 300W-LP / AFLW2000 | Binlerce yüz, açı bilgisiyle |
| | Columbia Gaze | 56 kişi, farklı kafa ve bakış yönleri |
| Ekrana bakıyor (odaklı) | **MPIIFaceGaze** | 15 kişi, laptop kamerasıyla çekilmiş; bize en yakın koşul |
| | GazeCapture | 1000'den fazla kişi, telefon ve tablet kamerası |
| Uyuklama / göz kapanması | **UTA-RLDD** | 60 kişi, yaklaşık 30 saat; uyanık / dikkati düşük / uykulu |
| | NTHU-DDD | Uyuklama, esneme, yana bakma |
| | CEW / MRL Eye | Açık ve kapalı göz görüntüleri |
| Ders çalışırken dikkat | **DAiSEE** | 112 öğrenci, yaklaşık 9 bin klip, engagement (katılım) etiketli |
| | DMD | Telefon kullanımı, dikkat dağınıklığı, uyuklama |
| Kişi yok | Kendi kaydımız | Boş sandalye ve odayı birkaç dakika kaydetmek yeterli |

⚠️ Bu veri setlerinin çoğu sadece **akademik ve ticari olmayan** kullanıma açık. Bazıları için erişim formu doldurmak gerekiyor. Raporda kaynak gösterilmeli. Sayılar yaklaşık; güncel bilgiler her veri setinin kendi sayfasından kontrol edilmeli.

### Kendi verimizi çoğaltma fikirleri
1. **Yönlendirmeli kayıt modu:** Program sırayla "10 sn ekrana bak", "10 sn sola bak", "telefona bak", "kalk ve git" gibi komutlar verir. Etiket komuttan otomatik yazılır. Kişi başına yaklaşık 3 dakika sürer ve etiketler kesin olarak doğru olur.
2. **Ayna çevirme:** Kareyi yatay çevirince SAĞA etiketi SOLA'ya dönüşür. Veri iki katına çıkar.
3. **Farklı koşullar:** Işık, gözlük, kamera uzaklığı ve açısı değiştirilerek kayıt alınır.

**Önerilen strateji:** Ana veri, Pi'nin kendi kamerasıyla ve yönlendirmeli modla çekilir. Hazır veri setlerinden BIWI (kafa yönü), UTA-RLDD (uyuklama) ve DAiSEE (genel odak) destek verisi olarak kullanılır.

---

## 7. Durum ve sonraki adımlar

**Yapıldı**
- [x] Proje kodu yazıldı (algılama, sınıflandırma, ekran, veri kaydı)
- [x] Kamerasız test geçti: model yükleniyor, "kişi yok" doğru tespit ediliyor, yüz ifadeleri doğru çiziliyor

**Yapılacak**
- [ ] Webcam ile gerçek yüz testi ve `config.py` eşiklerinin ayarlanması (`d` tuşuyla)
- [ ] Raspberry Pi 5 üzerinde kurulum ve test (FPS kontrolü)
- [ ] Yönlendirmeli kayıt modu (`--collect`)
- [ ] Hazır veri setlerini bizim formata çeviren dönüştürme betiği (ayna çevirme dahil)
- [ ] Ekip arkadaşlarıyla veri toplama
- [ ] (İleride) Kural tabanlı sistem yerine toplanan veriyle bir ML modeli eğitmek

## Landmark gösterimi ve YOLO (3 Aralık)

- Ekranda kamera görüntüsü üzerinde MediaPipe yüz ağı, iris, baş yönü (turuncu) ve bakış yönü (yeşil) okları ile YOLO kutuları çizilir (panelde `.5.` büyüt/küçült, `.6.` yüz ağı; serbest modda `b` / `l`). Kaydedilen fotoğraflar çizimsiz kalır.
- **YOLO11n** (`models/yolo11n.pt`, Ultralytics): görüntüde telefon → 3 DIKKAT_DAGINIK_ASAGI; yüz yok ama kişi var → 2 DIKKAT_DAGINIK (YUZ_DONUK). Ayarlar `config.py` → `YOLO_*`, `PHONE_*`, `PERSON_RULE`.
- Teknik ayrıntılar: `Odak_Buddy_Proje_Raporu.docx` (`python claude_devam/rapor_olustur.py`).
