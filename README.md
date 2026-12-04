# Odak Buddy: Kamera ile odak takibi

Bilgisayarlı Görü dersi projesi. Bir kamera masada çalışan kişiyi izler ve kişinin **odaklı mı, dikkati dağınık mı, ekranda mı** olduğunu anlar. Küçük bir ekranda buna göre bir yüz ifadesi gösterir. Aynı program, model eğitmek için **elle etiketlenmiş bir veri seti** de kaydeder.

Hedef cihaz: **Raspberry Pi 5 (4 GB) + USB kamera + küçük ekran**. Veri şimdilik laptop kamerasıyla toplanıyor.

| No / tuş | Etiket | Ne zaman? | Ekrandaki yüz |
|---|---|---|---|
| **1** | `ODAKLI` | Ekrana ya da klavyeye bakıyor | 😊 gülen (yeşil) |
| **2** | `DIKKAT_DAGINIK` | Sağa, sola, yukarı, başka yere bakıyor | 😠 kızgın (kırmızı) |
| **3** | `DIKKAT_DAGINIK_ASAGI` | Aşağı bakıyor: telefon, uyuklama | 😠 kızgın (kırmızı) |
| **4** | `KISI_YOK` | Kameranın önünde kimse yok | 😮 şaşkın (sarı) |

Veri setinde bir de `ana_etiket` sütunu var. Bu sütunda 3 sınıf bulunur (ODAKLI / DIKKAT_DAGINIK / KISI_YOK), çünkü 2 ve 3 birleştirilir.

> **Ekip arkadaşları:** veri kaydetmek için doğrudan **[EKIP_KAYIT_TALIMATI.md](EKIP_KAYIT_TALIMATI.md)** dosyasına gidin. Orada tık tık adımlar var.

---

## İçindekiler
1. [Hızlı başlangıç](#1-hızlı-başlangıç)
2. [Sistem nasıl çalışıyor?](#2-sistem-nasıl-çalışıyor)
3. [Ne kullandık, neden?](#3-ne-kullandık-neden)
4. [Veri seti: nasıl topladık, neden böyle?](#4-veri-seti-nasıl-topladık-neden-böyle)
5. [Modeller ve sonuçlar](#5-modeller-ve-sonuçlar)
6. [Kod haritası: neye nerede bakılır?](#6-kod-haritası-neye-nerede-bakılır)
7. [Başlatıcılar (.bat dosyaları)](#7-başlatıcılar-bat-dosyaları)
8. [Ayarlar](#8-ayarlar)
9. [Raspberry Pi 5](#9-raspberry-pi-5)
10. [GitHub'da neler var, neler yok?](#10-githubda-neler-var-neler-yok)
11. [Bilinen sınırlar](#11-bilinen-sınırlar)

---

## 1. Hızlı başlangıç

**Windows'ta, bir kere yapılır:**
1. [python.org](https://www.python.org/downloads/) adresinden **Python 3.14**'ü kur. Kurulumda **"Add python.exe to PATH"** kutusunu işaretle. Proje Python 3.14.8 ve mediapipe 1.2.3 ile yapıldı.
2. Bu sayfada yeşil **Code** düğmesi → **Download ZIP**. ZIP'i Masaüstüne çıkar.
3. Klasördeki **`0_KURULUM.bat`** dosyasına çift tıkla. Sadece kayıt yapacaksan soruya **H** de.

**Sonra:**
- **`1_DENEME_BASLAT.bat`**: deneme kaydı yapar (K00). Asıl veriye karışmaz.
- **`6_CANLI_DENE.bat`**: programın kendi kararını canlı görmek için. Hiçbir şey kaydedilmez.
- **`2_KAYIT_BASLAT.bat`**: gerçek veri seti kaydı.

> ⚠️ Programı **ESC** (ya da q) ile kapatın. Siyah pencereyi X ile kapatmayın, yoksa bazı laptop kameraları kilitlenir. Kilitlenirse Aygıt Yöneticisi → kamera → Cihazı kaldır → yeniden başlat.

---

## 2. Sistem nasıl çalışıyor?

```mermaid
flowchart LR
    K[Kamera<br/>640x480] --> M[MediaPipe<br/>Face Landmarker<br/>478 nokta + iris]
    K --> Y[YOLO11n<br/>telefon + kişi<br/>ayrı iş parçacığı, 4 Hz]
    M --> O[13 ölçüm<br/>baş açıları, bakış,<br/>göz kırpma ...]
    Y --> O
    O --> P[Son 2 saniye<br/>penceresi]
    P --> RF[Random Forest<br/>model C2sn]
    RF --> E[Ekranda yüz<br/>gülen / kızgın / şaşkın]
    O --> L[Kayıt<br/>labels.csv + fotoğraf]
    T[Elle etiket<br/>.1. .2. .3. .4.] --> L
```

Adım adım:
1. **Kamera** saniyede ~30 kare verir. Windows'ta `cv2.CAP_DSHOW` kullanılır, çünkü bazı laptop kameraları başka yöntemle siyah görüntü veriyor.
2. **MediaPipe Face Landmarker** yüzde 478 nokta bulur. Bunlara gözbebeklerinin (iris) 10 noktası, göz kırpma gibi 52 ifade değeri (blendshape) ve başın 3B dönüş matrisi de dahildir.
3. Bu noktalardan **13 ölçüm** çıkarılır:
   - baş açıları (yaw / pitch / roll);
   - gözün açısı: iris, göz köşelerine göre ne kadar kaymış;
   - **bakış = baş açısı + göz açısı**;
   - göz kırpma, gözle aşağı bakma;
   - telefon güveni ve kişi var mı (bu ikisi YOLO'dan gelir).
4. **YOLO11n** görüntüde telefon ve kişi arar. Sadece katılımcıyı sayar: arka planda geçen insanlar ve onların telefonları sayılmaz.
5. **30 saniyelik tarama (kalibrasyon):** program açılınca kişi gözleriyle ekranın ve klavyenin her yerine bakar. Bu, o kişi için "odaklı bölgeyi" öğretir. **Neden:** kamera ekranın üstünde, altında ya da yanında olabilir. Herkesin oturuşu da farklıdır. Tek bir noktaya bakarak yapılan kalibrasyon ekranın kenarlarını "dikkat dağınık" sanıyordu.
6. **Karar modeli (C2sn):** son 2 saniyedeki ölçümlere bakar ve saniyede 5 kez karar verir. Ayrıntılar [bölüm 5](#5-modeller-ve-sonuçlar)'te.
7. **Ekran:**
   - Solda kamera görüntüsü durur. Üzerine yüz ağı, iris halkaları, baş oku (turuncu), bakış oku (yeşil) ve YOLO kutuları çizilir.
   - Sağda yüz ifadesi görünür.
   - Çizimler sadece ekrandadır. Kaydedilen fotoğraflar **ham** kalır.

---

## 3. Ne kullandık, neden?

| Ne | Ne işe yarıyor | Neden bunu seçtik |
|---|---|---|
| **MediaPipe Face Landmarker** | Yüzde 478 nokta, iris, baş dönüşü | Hazır, hızlı, Raspberry Pi'de de çalışıyor. İris noktaları sayesinde **gözün nereye baktığını** ölçebiliyoruz. Sadece baş yönü yetmiyor: insan başını çevirmeden gözüyle telefona bakabiliyor. |
| **YOLO11n (ONNX, OpenCV DNN)** | Telefon ve kişi tespiti | Telefon, "aşağı bakıyor" durumunun en güçlü ipucu. Yüz görünmüyor ama kişi duruyorsa (başı tamamen dönük) bu durum "kişi yok" değil, "dikkat dağınık"tır. ONNX'e çevirdik: PyTorch gerekmiyor ve 3 kat hızlı. Pi için önemli. |
| **OpenCV** | Kamera, çizim, klasik görüntü işleme | Dersin temel aracı. Model B'nin bütün adımları (CLAHE, Otsu, HOG, LBP, solvePnP) OpenCV ile yapıldı. |
| **Laplacian varyansı** | Fotoğraf bulanık mı? | Dersten. Kare incelemede bulanık olabilecek kareleri öne çıkarır (`netlik` sütunu). |
| **scikit-learn** (Random Forest, SVM, PCA) | Öğrenen modeller | Az veriyle iyi çalışır, hızlıdır, Pi'de çalışır. Random Forest hangi ölçümün önemli olduğunu da söyler. |
| **PyTorch + MobileNetV3** | Model D (CNN) | "Derin öğrenme ne kadar iyi?" sorusu için karşılaştırma. Eğitimi PyTorch'ta yaptık, çalıştırmak için ONNX'e çevirdik. |
| **pynput** | Etiket komutlarını her pencerede dinler | Kişi Word'de ya da tarayıcıda çalışırken de `.1.` yazıp etiketleyebilsin diye. Sadece son birkaç tuşu bellekte tutar, hiçbir yere yazmaz. |
| **python-docx, openpyxl** | Word raporları, Excel veri seti | Rapor ve kılavuzlar koddan otomatik üretiliyor; sonuçlar değişince elle düzeltmek gerekmiyor. |

**Kullanmadıklarımız ve nedenleri:** Canny, medyan filtre ve adaptif eşikleme denendi ama işe yaramadı ya da gerekmedi. Ham 478 landmark noktasını doğrudan modele vermek de doğruluğu artırmadı, çünkü yüz şekli kişiye özgü. Bunun yerine noktalardan **anlamlı ölçümler** türettik (bölüm 5).

---

## 4. Veri seti: nasıl topladık, neden böyle?

### Neden elle etiket?
Programın kendi tahmini veri setine etiket olarak **yazılmaz**. Etiketi kişi kendisi `.1.` `.2.` `.3.` `.4.` yazarak verir. **Neden:** programın tahminini etiket yaparsak model kendi hatalarını öğrenir. Gerçek etiket insandan gelmeli. Programın tahmini sadece karşılaştırma için ayrı sütunlarda durur.

### Etiket paneli (varsayılan kayıt yöntemi)
- Komutlar **nokta–rakam–nokta** şeklinde, 2 saniye içinde yazılır: `.1.` `.2.` `.3.` `.4.`
  - **Neden:** yanlışlıkla basılan tek bir rakam etiketi değiştirmesin.
  - Normal yazıyla da karışmaz: "sürüm 2.1.3" ya da "bitti.1." komut sayılmaz.
- Etiket, yenisi yazılana kadar açık kalır. Her etiket yeni bir **bölüm** başlatır.
- Komuttan sonraki ilk 1,5–4 saniye kaydedilmez, çünkü kişi pozisyon alıyor.
- Bölüm bitince son 1,5 saniye atılır, çünkü kişi komutu yazarken klavyeye bakıyor.
- `.0.` durdurur. `.9.` son bölümü siler (tekrar `.9.` bir öncekini de siler).
- **ESC** ile çıkınca kaydın nereye gideceği sorulur:
  - **G**: gerçek veri seti
  - **D**: deneme
  - **S**: sil (iki kez onay ister)
  - **K**: kayda devam

### Kayıt nereye gider?
```
logs/                  gerçek veri seti (sadece gerçek katılımcılar)
logs_deneme/           denemeler (K00 kodu) - asıl veriye karışmaz
logs_bekleyen/         kayıt sürerken burada; program yarıda kapanırsa kayıt kaybolmaz
logs_silinen/          silinenler buraya taşınır - KALICI SİLME YOK, geri alınabilir

logs/session_20261203_120457_K001/
├── labels.csv            saniyede 5 satır: elle etiket + 13 ölçüm + programın tahmini
├── session_info.json     cihaz, kamera, kalibrasyon, silinen bölümler
├── calibration_*.csv     30 sn taramanın ölçümleri
└── frames/1_ODAKLI/...jpg   2 saniyede bir fotoğraf (+ .npy: 478x3 landmark)
```

### Kalite kontrol
- **`5_KARE_INCELE.bat`**: fotoğraflar tek tek gösterilir. Önce şüpheliler gelir: programın etikete uymadığı kareler ve bulanık olabilecek kareler (Laplacian). Hatalı kare **X** ile işaretlenir, **ESC** ile silinir (çöpe taşınır).
- **`3_VERI_DUZENLE.bat`**: bölüm silme, etiket düzeltme, kayıt taşıma (`veri_yonet.py`).
- **Kural:** kağıda not alma ya da kitaptan okuma kareleri veri setine alınmaz. Bu kareler, ekrana bakarken aşağı bakmaya çok benziyor.

### Şu anki veri seti
- **19 kişi** (K001–K003, K005–K011, K013–K021). K004 ve K012 kullanılmadı.
- **19.186 satır** (saniyede 5 ölçüm) ve **6.604 fotoğraf**.
- Satır sayısı etikete göre: ODAKLI 5.776 · DIKKAT 4.886 · ASAGI 6.180 · YOK 2.344.
- **Fotoğrafsız hali bu depoda:** `veri_seti_olculer/odak_buddy_veri_seti.xlsx` (Excel) ve `.csv`.
  - Her satırda 13 ölçüm, gerçek etiket, programın tahmini ve `test_kisisi` sütunu var.
  - Excel'in sayfaları: veri, sütunlar (her sütunun açıklaması), özet, bilgi.
  - Bu dosyayı yeniden üretmek için: `python veri_seti_disa_aktar.py`.

---

## 5. Modeller ve sonuçlar

### Nasıl ölçtük? (Kişi bazında değerlendirme)
Model, test edildiği kişiyi **eğitimde hiç görmemeli**. Görürse o kişinin yüzünü ezberler ve doğruluk sahte biçimde yüksek çıkar.
- **Sabit test kişileri: K001, K005, K014.** Bu üç kişi eğitimde hiç kullanılmaz ve sonda bir kez ölçülür (`egitim/bolme.py`, `egitim/veri/test_kisileri.json`).
- Kalan 16 kişi üzerinde **4 katlı kişi bazında çapraz doğrulama** yapılır (GroupKFold). Her katta bazı kişiler eğitimde, bazıları sınamada olur.
- Asıl karşılaştırma ölçüsü **doğrulama** sonucudur. Test sonucu daha yüksek çıkıyor, çünkü test kişileri "kolay" çıktı.

### Sonuç tablosu

| Model | Ne yapıyor? | Doğrulama | Makro F1 | Test | Klasör |
|---|---|---|---|---|---|
| **A** Kurallar | 30 sn taramaya göre açı eşikleri + 1 sn çoğunluk oyu | %82,1 | 0,847 | %94,7 | `Modeller/A_Kurallar` |
| **B** Klasik görüntü işleme | CLAHE, hizalama, solvePnP, EAR, Otsu ile gözbebeği, HOG, LBP → PCA → SVM | %76,5 | 0,800 | %93,1 | `Modeller/B_Klasik_Goruntu_Isleme` |
| **B+K** | B + kalibrasyona göre bağıl açılar | %78,5 | 0,817 | %94,1 | 〃 |
| **C** MediaPipe + RF | 13 ölçüm + landmark → Random Forest | %85,6 | 0,879 | %98,0 | `Modeller/C_MediaPipe_RF` |
| **C+K** | C + kalibrasyona göre bağıl açılar | %85,7 | 0,880 | %97,3 | 〃 |
| **D** CNN | MobileNetV3, doğrudan fotoğraftan | %84,8 | 0,864 | %97,1 | `Modeller/D_CNN` |
| **C2sn** ⭐ | 13 ölçüm + **son 2 saniye** → Random Forest | **%93,1** | **0,942** | **%99,4** | `Modeller/C2sn_Zaman_Penceresi` |

**Canlı sistemde C2sn çalışıyor** (`config.KARAR_MODELI = "C2sn"`). Diğer modelleri canlı denemek için ilgili klasördeki `DENE_<ad>.bat` dosyasına çift tıklayın. Her klasörde modelin kodu (`canli.py`), eğitimi (`EGIT.bat`), sonuçları ve Word raporu var.

### Doğruluk farkları neden çıktı?
- **C2sn en iyisi**, çünkü **zamanı** görüyor. Tek bir kare belirsiz olabilir: klavyeye bir anlık bakış ile telefona bakış aynı görünür. Son 2 saniyedeki ortalama, oynaklık ve değişim bu ikisini ayırıyor.
  - Pencere uzadıkça doğruluk artıyor ama tepki gecikiyor:

    | Pencere | Doğrulama | Ortalama gecikme |
    |---|---|---|
    | tek kare | %87,9 | 0,6 sn |
    | 1 sn | %91,6 | 0,7 sn |
    | **2 sn** | **%93,1** | **1,1 sn** |
    | 5 sn | %95,6 | 2,2 sn |

  - **2 sn, doğruluk ile hız arasında en iyi denge.**
- **C, B ve D'den iyi**, çünkü MediaPipe'ın ölçümleri **geometrik** (açılar, oranlar). Bu ölçümler kişiden kişiye pek değişmez.
- **B zayıf**, çünkü 640×480 görüntüde göz yaklaşık 25 piksel. Gözbebeği ve doku (HOG/LBP) bulanık kalıyor ve doku kişiye özgü.
- **D (CNN)** az veriyle zorlanıyor: ağ, bakış yönü yerine kişinin görünüşünü ve arka planı da öğreniyor (kişiye göre %61–100). Ama **veri arttıkça en çok o iyileşiyor**: 13 eğitim kişisinden 16'ya çıkınca %81,8 → %84,8. Ayrıca **en hızlısı** (7 ms) ve MediaPipe gerektirmiyor.
- **A (kurallar)** ODAKLI'da çok iyi, çünkü kişiye özel kalibrasyonu var. Ama klavyeye bakma ile telefona bakmayı ayıramıyor.
- **K (kalibrasyon öznitelikleri)** B'ye +2,0 puan kattı, C'ye katmadı. C'nin ölçümleri zaten kalibrasyona gerek duymayacak kadar güçlü.

### Landmark deneyi: noktalar bir işe yarıyor mu?
Ham 478 noktayı modele vermek **katkı sağlamadı, hatta biraz düşürdü** (yüz şekli kişiye özgü; sadece 13 ölçümle %87,4, noktalar eklenince C %85,6). Bunun yerine noktalardan **9 anlamlı ölçüm** türettik (`egitim/deneyler/landmark_deneyi.py`):

| Ölçüm | Neyi ölçüyor? |
|---|---|
| `yuz_x`, `yuz_y` | Yüzün görüntüdeki konumu |
| `yuz_boyu` | Göz arası mesafe / görüntü genişliği: kameraya yaklaşma ya da uzaklaşma |
| `yuz_oran` | Alın–çene mesafesi / göz arası: baş eğilince yüz kısalır |
| `ear_sag`, `ear_sol` | Göz açıklığı: aşağı bakınca göz kapağı iner |
| `iris_v_sag`, `iris_v_sol` | Her gözde irisin dikey konumu |
| `agiz` | Ağız açıklığı |

Sonuç (6.604 fotoğraflı karede): 13 ölçüm %87,4 → + `yuz_boyu` %91,0 → + 9 ölçüm %93,5. Zaman penceresiyle birlikte: C2sn %92,2 → **C2snL %94,6** (test %99,0). Aynı özniteliklerle gradyan artırma (HistGradientBoosting) %96,3 verdi.
- `yuz_boyu` 19 kişinin hepsinde, kişi başka yere bakınca küçülüyor. Bu gerçek bir davranış: kişi arkasına yaslanıyor ya da dönüyor.
- **Koşul:** kamera her kayıtta aynı yerde olmalı.
- C2snL henüz canlı sisteme **takılmadı** (karar verilecek).

### Hata analizi (`egitim/deneyler/hata_analizi.py`)
- En çok karışanlar: ASAGI ↔ DIKKAT ve ASAGI ↔ ODAKLI (klavyeye bakma ile telefona bakma). KISI_YOK hatasız.
- Hataların yarısı 3 kişide (K009, K021, K011).
- Bölümün ilk 2 saniyesinde hata oranı %11,7, sonrasında ~%5: kişi yeni pozisyona geçiyor.

### Hız
Bu laptopta (i7-7700HQ) bir kare 36,4 ms'den **24,4 ms**'ye indi. Yüz ağı çizimi tek seferde yapıldı ve yüz çizimleri önbelleğe alındı; görüntü piksel piksel aynı kaldı.

Ayrı ayrı süreler: MediaPipe ~13 ms, karar modeli ~2 ms. YOLO ayrı iş parçacığında ~44 ms sürüyor ama saniyede en fazla 4 kez çalışıyor. Pi 5'te 2–4 kat yavaş olması bekleniyor.

---

## 6. Kod haritası: neye nerede bakılır?

| Soru | Dosya |
|---|---|
| Program nereden başlıyor? | `main.py`: kamera, tarama, ekran, argümanlar |
| Yüz noktaları ve açılar nasıl hesaplanıyor? | `focus_detector.py`: MediaPipe, iris → göz açısı (`_eye_gaze`), baş açıları, YOLO'yu birleştirme, katılımcı filtresi |
| Telefon tespiti? | `phone_detector.py`: YOLO11n ONNX, ayrı iş parçacığı |
| 30 sn kalibrasyon ve kurallar (model A)? | `state_classifier.py`: `Calibration.from_sweep`, `raw_label` |
| Canlı karar modeli nasıl seçiliyor? | `model_karar.py` + `Modeller/<model>/canli.py` |
| **Veri seti kaydı** nerede? | `panel.py` (etiket paneli, `.1.` komutları), `data_logger.py` (`labels.csv`, fotoğraflar, `.npy`) |
| Talimatlı kayıt modu? | `collect.py` (`--collect`) |
| Kayıt silme / düzeltme? | `veri_yonet.py`, `kare_incele.py` |
| **Laplacian (bulanıklık)?** | `egitim/ozellikler.py` → `netlik()`; kayıtta `data_logger.py`, incelemede `kare_incele.py` |
| Model B'nin görüntü işleme adımları? | `egitim/ozellikler.py` → `features_B` (adımların görseli: `egitim/adim_adim_gorsel.py`) |
| **Eğitimler** nerede? | `egitim/veri_hazirla.py` (veriyi hazırlar), `egit_klasik.py` (A, B, C), `egit_cnn.py` (D), `egit_zaman.py` (C2sn), `bolme.py` (test kişileri) |
| Deneyler? | `egitim/deneyler/`: zaman penceresi, gecikme, landmark, hata analizi |
| Ekrandaki çizimler? | `overlay.py` (yüz ağı, oklar, kutular), `faces.py` (gülen / kızgın / şaşkın yüz) |
| Bütün eşikler? | `config.py` |
| Raporlar nasıl üretiliyor? | `claude_devam/rapor_olustur.py`, `rehber_olustur.py`, `kilavuz_olustur.py`, `model_klasorleri.py` |

---

## 7. Başlatıcılar (.bat dosyaları)

| Dosya | Ne yapar |
|---|---|
| `0_KURULUM.bat` | Gerekli kütüphaneleri kurar (bir kere) |
| `1_DENEME_BASLAT.bat` | Etiket paneliyle deneme kaydı (K00 → `logs_deneme/`) |
| `2_KAYIT_BASLAT.bat` | Gerçek veri seti kaydı (katılımcı kodu sorar) |
| `3_VERI_DUZENLE.bat` | Kayıtları listele, sil, düzelt, taşı |
| `4_MODEL_EGIT.bat` | Bütün modelleri yeniden eğitir (fotoğraflı veri + eğitim kurulumu gerekir) |
| `5_KARE_INCELE.bat` | Fotoğrafları tek tek gez, hatalıları sil |
| `6_CANLI_DENE.bat` | Programın kendi kararıyla canlı deneme, kayıt yok |
| `Modeller/*/DENE_*.bat` | O modelle canlı deneme |

---

## 8. Ayarlar

Bütün ayarlar `config.py` dosyasında. En önemlileri:

| Ayar | Değer | Ne işe yarar |
|---|---|---|
| `KAMERA` | `None` | Laptopa **USB webcam** taktıysanız ve program dahili kamerayı açıyorsa `1` yapın |
| `KARAR_MODELI` | `"C2sn"` | Canlı sistemin modeli: A, B, BK, C, CK, D, C2sn |
| `CALIBRATION_SECONDS` | 30 | Taramanın süresi |
| `PHONE_CONF` | 0.45 | Telefonun bu güvenle görülmesi "aşağı" sayılır |
| `FRAME_WIDTH` / `FRAME_HEIGHT` | 640 / 480 | Kamera çözünürlüğü (değiştirmeyin, veri bununla toplandı) |

---

## 9. Raspberry Pi 5

Henüz Pi'de denenmedi. Plan:
- **Donanım:** Pi 5 4 GB, USB webcam, 5–7 inç HDMI ekran, Active Cooler (soğutucu), 32 GB+ microSD.
- **Güç:** Pi 5 için resmi adaptör 5V/5A. Telefon şarj aleti (5V/3A) ile çalışır ama USB'ye verilen güç sınırlanabilir. `vcgencmd get_throttled` ile kontrol edin.
- **Kurulum:**
  ```bash
  sudo apt install -y python3-picamera2 python3-venv
  python3 -m venv --system-site-packages venv && source venv/bin/activate
  pip install -r requirements.txt
  python main.py --windowed --no-record
  ```
- **Dikkat edilecekler:**
  - Göz açısı yumuşatması (`EYE_SMOOTH`) kare başına çalışıyor. Pi'de kare hızı çok düşerse kontrol edilmeli.
  - Kamera, laptop kamerasıyla aynı açıda durmalı, çünkü modeller o açıyla toplanan veriyle eğitildi.

---

## 10. GitHub'da neler var, neler yok?

**Var:**
- bütün kodlar;
- **eğitilmiş modeller** (B, BK, C, CK, D, C2sn), MediaPipe ve YOLO model dosyaları;
- **fotoğrafsız veri seti** (Excel + CSV);
- sonuç grafikleri, deney sonuçları;
- kullanım kılavuzu, malzeme listesi, model raporları (A, C, D, C2sn).

**Yok (bilerek):**
- **Fotoğraflar ve yüz noktaları** (`logs*/`): katılımcıların yüzü **kişisel veridir**. Depo gizli olsa bile GitHub'a konmaz. Gerekirse proje sahibinden istenir.
- Gerçek yüz fotoğrafı içeren **Proje Raporu**, **Hocaya Anlatım Rehberi** ve **B model raporu** (Word). Proje sahibinden istenebilir.
- Yeniden üretilebilen ara dosyalar (`egitim/veri/*.npy`).

Bu kurallar `.gitignore` dosyasında yazılı. **Kendi kayıtlarınızı GitHub'a yüklemeyin.** Kayıtlarınızı proje sahibine nasıl göndereceğiniz [EKIP_KAYIT_TALIMATI.md](EKIP_KAYIT_TALIMATI.md) dosyasında anlatılıyor.

> Not: Fotoğraflar depoda olmadığı için `4_MODEL_EGIT.bat` ile bütün modeller yeniden eğitilemez. Fotoğrafsız veriyle eğitim için `python egitim/egit_zaman.py` (C2sn) ya da `python egitim/egit_csv.py` kullanılabilir. Bunlar için `requirements_egitim.txt` gerekir.

---

## 11. Bilinen sınırlar
- Klavyeye bakmak "odaklı" sayılıyor. Bu yüzden klavye hizasında tutulan telefon ayırt edilemiyor.
- 640×480'de iris küçük (göz ~35–40 px), göz açısı titrek olabiliyor.
- Baş çok dönünce iris ölçümü güvenilmez. Bu durumda baş açısı kullanılıyor.
- Ekrandaki yazılarda Türkçe harf yok (OpenCV `putText` kısıtı).
- `labels.csv` dosyasını Excel'de açıp **kaydetmeyin**: ondalık ayırıcıyı bozar. Değişiklikleri `veri_yonet.py` ile yapın.
