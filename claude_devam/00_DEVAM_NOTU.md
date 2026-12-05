# Odak Buddy: Claude için devam notu

> **Claude'a:** Bu dosya, kullanıcıyla Claude Code'da yapılan uzun bir çalışma oturumunun (2 Aralık 2026) devamıdır.
> Projenin bütün kaynak kodları `01_KAYNAK_KODLAR.md` dosyasında. Kullanıcı nereden devam etmek istediğini söyleyecek.
> Bu notu ve kodu okuyup **kaldığımız yerden** devam et. Baştan başlama, verilmiş kararları yeniden tartışma.

---

## 1. Kullanıcı hakkında

- **Türkçe** konuşuyor. Her zaman Türkçe, sade ve adım adım anlat.
- Teknik değil, öğrenci. Terminal komutu yazmakta zorlanıyor. Bu yüzden çift tıklanan `.bat` dosyaları yapıldı. "Nereye tıklayacağım, neye basacağım" sorusuna her zaman somut, numaralı adımlarla cevap ver.
- 10–15 kişilik bir ekip/katılımcı grubuyla **etiketli veri seti** toplayacak. **Etiket doğruluğu onun için en önemli şey.**
- Windows 10, HP ZBook 15 G4 laptop, **HP HD Camera**. Python 3.14, proje klasörü `C:\Users\hp\Desktop\buddy_proje_mediapipe`.
- Değişiklik yapınca kullanım kılavuzunun (Word) da güncellenmesini istiyor.

## 2. Proje

Raspberry Pi 5 + kamera modülü + ekranla çalışan bir **odak takip sistemi**. Kamera masada çalışan kişiyi izler, MediaPipe ile **nereye baktığını** (göz + baş) ölçer, durumu **etiketli veri** olarak kaydeder ve ekranda bir yüz ifadesi gösterir.

### Etiketler (kullanıcının son kararı, 3 Aralık: numara = paneldeki tuş)

| etiket_no / tuş | Etiket | Ekrandaki yüz | ana_etiket (3 sınıf) | Programın iç durumu |
|---|---|---|---|---|
| 1 (.1.) | ODAKLI | gülen | ODAKLI | ODAKLI (ekran **veya klavye**) |
| 2 (.2.) | DIKKAT_DAGINIK | kızgın | DIKKAT_DAGINIK | SAGA_BAKIYOR, SOLA_BAKIYOR |
| 3 (.3.) | DIKKAT_DAGINIK_ASAGI | kızgın | DIKKAT_DAGINIK | ASAGI_BAKIYOR (telefon/uyuklama) |
| 4 (.4.) | KISI_YOK | şaşkın | KISI_YOK | KISI_YOK |

Önceki 3'lü numaralandırma (1 DIKKAT, 2 ODAKLI, 3 YOK) **kullanıcının isteğiyle kaldırıldı**. Kayıtta `etiket`/`elle_etiket` (4'lü), `ana_etiket`/`elle_ana_etiket` (3'lü) ve `detay` (5'li iç durum) birlikte tutuluyor. `config.CLASSES`, `CLASS_NO`, `MAIN_CLASS`, `CLASS_FACE`, `CLASS_FOR_LABEL`.

### Donanım durumu
- Pi, kamera ve monitör henüz birleştirilmedi. **Kod Pi'de hiç denenmedi.**
- Veri şimdilik **laptop kamerasıyla** toplanıyor. Pi kamerası sonra laptop kamerasının tam üstüne konacak.
- Her oturum `session_info.json` dosyasına cihazı (`laptop`/`pi`) yazar.

## 3. Konuşmada olanlar (sırasıyla)

1. **Kamera takılması:** Laptop kamerası açılışta takılıyor ya da siyah kare veriyordu. Neden: kamerayı kullanan süreç zorla öldürülünce sürücü kilitli kalıyor. Çözüm: Aygıt Yöneticisi → HP HD Camera → Cihazı kaldır → yeniden başlat. Kamera bu kurulumda yalnızca **DirectShow** (`cv2.CAP_DSHOW`) ile görüntü veriyor.
   - **Claude için kural:** Kamerayı açan bir programı kendin çalıştırma (zaman aşımı/öldürme kamerayı kilitler). Kullanıcı kendi çalıştırsın ve **q/ESC** ile kapatsın. Testleri kamerasız yap: kayıtlı kareler (`logs_deneme/session_20261202_151524/frames`), sahte kamera sınıfı ve sahte tuşlarla.
2. **İlk test:** Ekranın sol yarısına bakınca gülen, sağ yarısına bakınca kızgın yüz çıktı. Neden: 3 sn'lik tek noktalı kalibrasyon (yaw = 0,163, baş hafif sola dönük) ve dar ±0,12 eşiği.
3. **Kalibrasyon** önce 4 noktaya (orta, sol, sağ, alt) çevrildi, sonra **kullanıcının önerisiyle 30 sn ekran + klavye taramasına** geçildi. Taranan alan + pay = odaklı bölge. Klavyeye bakmak odaklı sayılıyor. Tarama verisi `calibration_<saat>.csv` olarak, hepsi 2 ODAKLI etiketiyle kaydediliyor.
4. **Kullanıcı isteği: "program asıl gözümü takip etsin, başıma da dikkat etsin".**
   - İris konumu göz köşelerine göre ölçülüp açıya çevriliyor: `asin(kayma/göz_genişliği × EYE_GAIN)`.
   - **Bakış = baş açısı (dönüşüm matrisinden) + göz açısı.** Asıl karar buna göre.
   - Baş için ayrıca daha geniş bir aralık var. Baş çok dönerse gözler ekranda gibi görünse de dikkat dağınık sayılıyor.
   - İşaretler: yaw + = kişinin soluna (aynalanmamış görüntü), pitch + = aşağı. Kayıtlı veride doğrulandı.
5. **3 etiket** düzenine geçildi (yukarıdaki tablo). Elle etiket tuşları 1/2/3.
6. **Kullanıcı:** "Ekrana ve klavyeye bakarken bazen kızgın oluyor; 10–15 kişiyle çalışacağız, doğruluk çok yüksek olsun, etiketi elle girmek daha sağlıklı."
   - **Yönlendirmeli toplama modu (`--collect`)** yazıldı. Program talimat veriyor, **etiket talimattan yazılıyor**. Programın tahmini sadece karşılaştırma için kaydediliyor.
   - 13 görev, yaklaşık 5 dk. Hazırlık süreleri kaydedilmiyor. `r` görevi tekrarlıyor (eski kareler siliniyor, satırlar `gecerli=0`). ESC çıkış.
   - Ayrıca göz açısına yumuşatma eklendi (`EYE_SMOOTH=0.5`) ve kenar payı 5°'den 7°'ye çıkarıldı.
7. **Word kılavuzu** istendi: `Odak_Buddy_Kullanim_ve_Kayit_Kilavuzu.docx` (python-docx ile üretildi, 16 sayfa). İçinde Hızlı başlangıç, 11 bölüm ve katılımcı takip çizelgesi var.
8. **Deneme ayrı olsun, hatalar silinip düzeltilebilsin:**
   - K00 kodu veya `--deneme` bayrağı → `logs_deneme/`. Asıl veri seti `logs/` klasöründe ve sadece gerçek katılımcılar için.
   - `veri_yonet.py` aracı: `liste`, `goster`, `gorev-sil`, `gorev-geri`, `etiket-degistir`, `sil`, `geri-al`, `tasi`. **Kalıcı silme yok**, silinenler `logs_silinen/` klasörüne gidiyor.
   - İlk testin eski oturumu `logs_deneme/` klasörüne taşındı. `logs/` şu an **boş**.
9. **"Nereye basacağım?"** sorusu için çift tıklanan dosyalar yapıldı:
   - `1_DENEME_BASLAT.bat`
   - `2_KAYIT_BASLAT.bat`: kodu sorar; `K\d{2,3}` biçimi zorunlu, kod daha önce kullanıldıysa e/h sorar, sonra "yeni katılımcı?" diye döngüye girer.
   - `3_VERI_DUZENLE.bat`: listeler ve komutları gösterir.
   - Kayıt otomatik, ayrı bir "kaydet" adımı yok.
10. Kullanıcı bu konuşmayı claude.ai'de sürdürmek için bu paketi istedi.
11. **(3 Aralık) Kullanıcı daha basit bir yöntem istedi: "Etiket paneli" (`panel.py`, `--panel`). Şu an varsayılan bu.**
    - 30 sn taramadan sonra kişi durumu kendisi etiketliyor. Yanlışlıkla basılmasın diye kombinasyon **nokta–rakam–nokta**, 2 sn içinde:
      - **.1.** odaklı → 2 ODAKLI (gülen)
      - **.2.** dikkat dağınık, başka yere bakıyor → 1 DIKKAT_DAGINIK (kızgın, gorev=`p2_dikkat`)
      - **.3.** aşağı: telefon/uyuklama → 1 DIKKAT_DAGINIK (kızgın, gorev=`p3_asagi`)
      - **.4.** ekranda yok → 3 KISI_YOK (şaşkın)
      - **.0.** durdur, **.9.** son bölümü sil, **ESC** çıkış
    - (Güncel durum için madde 12'ye bak.)
    - Her etiket bir "bölüm" (gorev_no). `veri_yonet.py` ile bölüm bölüm silinebiliyor.
    - Hazırlık (`PANEL_LABELS[..]["hazirlik"]`: 1,5–4 sn) kaydedilmiyor. Bölüm bitince son `PANEL_TAIL_TRIM_SEC=1.5` sn atılıyor (kişi komutu yazarken). Etiket yokken hiç kayıt yok.
    - `1_DENEME_BASLAT.bat` ve `2_KAYIT_BASLAT.bat` artık `--panel --windowed` ile açılıyor. `--collect` seçenek olarak duruyor.
    - pynput o an kurulamadı; madde 12'de kuruldu.

12. **(3 Aralık) Kullanıcı:** "pynput'u sen kur, tuşlama benim istediğim olsun, ilk 30 sn hep kalibrasyon olsun, .9. nasıl çalışıyor?"
    - **pynput kuruldu** (kullanıcının açık onayıyla). Panel tuşları her pencerede dinliyor (`panel.GlobalKeys`). pynput yoksa program penceresine geri dönüyor. Dinleyici sadece son birkaç tuşu bellekte tutuyor.
    - Normal yazıyla karışmasın diye: noktadan hemen önce (1 sn içinde, `PANEL_PREV_CHAR_SEC`) harf/rakam varsa komut sayılmıyor ("2.1.3", "bitti.1." komut değil). Rakam dışındaki tuşlar diziyi bozuyor.
    - **Etiket numaraları tuşlarla aynı yapıldı** (yukarıdaki tablo). Toplama modunda telefon/uyuklama görevleri 3, diğer dikkat görevleri 2.
    - **Her açılışta 30 sn tarama** yapılıyor (serbest mod dahil; kayıtlı kalibrasyon artık başlangıçta yüklenmiyor).
    - **.9.:** Her etiket değişikliği yeni bir bölüm başlatıyor. .9. açık olan ya da son bölümü siliyor; tekrar .9. bir öncekini siliyor (geriye doğru yığın). Silinenler `logs_silinen/` klasörüne taşınıyor (`DataLogger.invalidate` artık silmiyor, taşıyor). `veri_yonet.py gorev-geri` ile fotoğraflarıyla geri geliyor.
    - Kullanıcı 3 Aralık 11:04'te eski talimatlı modla bir K00 başlatmış, kayıt yok (boş oturum `logs_deneme/session_20261203_110414_K00`).

13. **(3 Aralık) Kayıt sonu seçim ekranı (kullanıcının fikri):** Panelde ESC → `panel.end_screen` dört düğme: **GERÇEK VERİ SETİ (G)** → `logs/`, **DENEME (D)** → `logs_deneme/`, **SİL (S, iki kez onay)** → `logs_silinen/`, **KAYDA DEVAM (K)**. Fare veya harf tuşu. K00'da "gerçek" düğmesi yok.
    - Panel kaydı sürerken `logs_bekleyen/` klasörüne yazılıyor (`DataLogger(root=config.BEKLEYEN_DIR)`). Taşımayı `main.finalize_session` yapıyor. Seçim yapılmadan kapanırsa kayıt orada kalıyor; `veri_yonet.py liste --bekleyen` / `tasi … --asil|--deneme`.
    - Kullanıcı bugün gerçek veri toplamaya başlıyor. Önerilen kişi başı senaryo (~10 dk): .1. 4 dk (oku/yaz/ekranı tara), .2. 2 dk, .3. 2 dk (telefon kucakta+masada, uyuklama), .4. 1 dk, .1. 1 dk.
    - **Henüz yazılmadı:** model eğitimi ve modelin sisteme takılması. Plan: `logs/` birleştir → `gecerli=1`, etiket `elle_etiket` (ya da 3 sınıf `elle_ana_etiket`) → özellikler (gaze/head açıları, blink, look_down; isteğe bağlı .npy landmark) → küçük sklearn modeli → **kişi bazında** (leave-person-out) test → `models/` klasörüne kaydet → main.py'de kuralların yerine modelle yüz → Pi'ye kopyala. Önce K00 deneme verisiyle uçtan uca denenmesi önerildi.

14. **(3 Aralık) Bilgisayarlı görü dersi için:** kullanıcı landmark'ların görünmesini, YOLO ile telefon tespitini ve teknik bir **proje raporu** istedi. `ultralytics` 8.4.226 kuruldu (PyTorch 2.14 CPU), model `models/yolo11n.pt`.
    - `phone_detector.py`: YOLO11n, sınıflar person(0) + cell phone(67), imgsz 320, conf 0.30, **ayrı iş parçacığında** en fazla 4 Hz; sonuç 1,5 sn'den eskiyse geçersiz. i7-7700HQ'da 320 → ~36 ms.
    - `focus_detector.py` YOLO sonucunu `FaceFeatures` (yolo_ok, phone_conf, person_count, kutular) içine ekliyor.
    - Kurallar: telefon ≥ `PHONE_CONF` 0.45 → ASAGI_BAKIYOR (3); yüz yok + kişi var → yeni iç durum **YUZ_DONUK** (→ 2 DIKKAT_DAGINIK) (`PHONE_RULE`, `PERSON_RULE`).
    - `overlay.py`: yüz ağı (2556 bağlantı), konturlar, iris, baş oku (turuncu), bakış okları (yeşil), YOLO kutuları, bilgi şeridi. Sadece ekranda; kaydedilen kareler ham.
    - `faces.compose`: büyük görünümde solda kamera, sağda yüz (`BIG_CAMERA`). Panelde **.5.** büyüt/küçült, **.6.** yüz ağı; serbest modda **b** / **l**.
    - Kayda eklendi: `yolo_ok`, `phone_conf`, `person_count` sütunları ve her karenin yanında `.yolo.json`.
    - **Rapor:** `Odak_Buddy_Proje_Raporu.docx` (18 sayfa), `claude_devam/rapor_olustur.py` ile üretiliyor. Şekiller `claude_devam/rapor_gorselleri.py` → `rapor_gorseller/`. Bulgular bölümündeki model ve veri tabloları boş, veri toplanınca doldurulacak. Kapakta ders kodu, ekip ve danışman yer tutucuları var.
    - Telefon tespiti gerçek bir telefon görüntüsüyle **henüz doğrulanmadı** (kayıtlı karelerde telefon yok).

15. **(3 Aralık) İlk gerçek deneme ve K001:** Kullanıcı panelle ~4,5 dk deneme yaptı (sınıf ortamı). Program–elle etiket uyumu: .1. %100, .2. %99, .3. %89, .4. %100 (toplam %96). YOLO `.3.` karelerinin 76/108'inde telefonu buldu (en yüksek güven 0,86); `.4.`'te kişi görmedi. `.3.` hataları bölümün ilk ~3 sn'sinde (baş yavaş iniyor); `.3.` hazırlığını 2→3 sn yapma önerildi (henüz yapılmadı). Baş çok dönünce bakış yaw ±130–155° gibi fiziksel olmayan değerler çıkıyor; eğitimde kırpılmalı.
    - Kullanıcının isteğiyle bu deneme **K001** olarak gerçek veri setine alındı: yeni `veri_yonet.py kod-degistir <oturum> <kod> [--asil]` komutu (klasör, CSV, kare adları, session_info). → `logs/session_20261203_120457_K001` (1169 satır, 401 kare).
    - Kodlar artık **3 haneli** (K001, K002…). `main.check_participant_code` aynı numaranın farklı yazılışını (K01/K001) reddediyor. `2_KAYIT_BASLAT.bat` kod sormadan önce kayıtlı kodları listeliyor.

16. **(3 Aralık) K002 kaydı + katılımcı filtresi:** K002 (başka bir kişi, sınıf ortamı, ~2 dk, kısa) gerçek veri setinde. Uyum: .1. %100, .2. %87, .3. **%44** (katılımcı telefonu yanda tutuyor, baş dönük → kurallar "sağa/sola" dedi; etiket doğru), .4. %100. Arka planda başka kişi vardı.
    - Kullanıcı isteği: **YOLO sadece katılımcıyı saysın.** `focus_detector.select_participant`: yüz varsa burnu içeren kutu, yoksa alan ≥ `PERSON_MIN_AREA_FRAC` 0.20 ve merkez x `PERSON_CENTER_RANGE` 0.20–0.80 olan en büyük kutu. Telefonlar katılımcı kutusunun `PHONE_NEAR_MARGIN` 0.25 genişletilmiş halinin içindeyse sayılıyor. Arka plandakiler `other_person_boxes` / `other_phone_boxes` alanlarında, ekranda gri çiziliyor. CSV'de `other_persons`, `other_phones` sütunları var.
    - Kayıtlı veriyle doğrulandı: 519 karede iki kişili 11 karenin hepsi doğru, telefonlu 106 karenin hepsinde telefon korundu.
    - Kullanıcıya kayıtların uzun tutulması (kişi başı 5–10 dk, .1. en uzun) önerildi.

17. **(3 Aralık) Denemeye 5 kayıt:** K003 (4,5 dk), K005, K006 (kısa), K007 (yanlış .4. bölümü .9. ile silinmiş), K008. Fotoğraf kontrolünde etiketler büyük ölçüde doğru. Programın kaçırdıkları: **yukarı bakma kuralı yok** (K003/K007 .2.), telefon kucak hizasında (.3.). **K005 .2.**: katılımcı bazı karelerde kameraya bakıp gülümsüyor (≈1/3); silme kararı kullanıcıda. K007 taramada ekranın çok dışına bakmış (odak ±58°), K005/K006 klavyeyi taramamış. Arka plandaki insanlar katılımcı filtresiyle elendi.
    - K004 hiç kaydedilmedi (kullanıcı emin olamadığı için atladı). `check_participant_code` artık `logs`, `logs_deneme`, `logs_bekleyen` klasörlerinin hepsine bakıyor. `2_KAYIT_BASLAT.bat` deneme kodlarını da listeliyor.
    - **Yapıldı:** K005 .2. silindi (gorev-sil). K003, K005, K006, K007, K008 gerçek veri setine taşındı. **Gerçek veri seti: 7 kişi** (K001–K003, K005–K008), geçerli satırlar: 1 ODAKLI 1673, 2 DIKKAT 1483, 3 ASAGI 1725, 4 YOK 772.
    - Kullanıcı kararı: **"yukarı bakma" kuralı eklenmeyecek.** Yukarı bakma zaten elle etiketlerde 2 DIKKAT_DAGINIK olarak var; model veriden öğrenecek. Kurallar sadece canlı tahmin için.

18. **(3 Aralık) Pi 5 4 GB ve ders için model karşılaştırması (kullanıcı Seçenek 1'i seçti: B + C + D).** Yeni `egitim/` klasörü:
    - `ozellikler.py`: **B (klasik GI)** = CLAHE, afin hizalama, solvePnP (6 nokta + 3B genel model; **başlangıç tahmini şart**, yoksa ayna çözüm, r 0.38 → 0.97), EAR, göz bebeği (maske + Otsu + morfoloji + kontur moment), HOG (göz 756 + yüz 1764), LBP (2×59), Haar (yüz yoksa) + YOLO → 2656 boyut. Yüz konumu MediaPipe landmark'larından. **C** = 13 MediaPipe ölçüsü (açılar ±90 kırpılı) + 956 normalize landmark.
    - `veri_hazirla.py` → `egitim/veri/` (ornekler.csv, ozellikler_B/C.npy, goruntuler_D.npy 224×168). 1970 örnek, 7 kişi.
    - `egit_klasik.py`: A (kayıttaki kural kararı), B = PCA(40/40/20) + RBF SVM, C = PCA(20 landmark) + RF 400. **Leave-one-person-out.** Sonuç: A %88,2 / F1 0,897; B %83,7 / 0,859; C %89,1 / 0,904.
    - `egit_cnn.py`: D = MobileNetV3-Small ImageNet, ince ayar, 8 epoch, augment, LOPO; son model `egitim/modeller/model_D.onnx`. (~40 dk CPU)
    - `hiz_olc.py` (uçtan uca ms/kare), `sonuc_raporu.py` (ozet.md + grafikler), `adim_adim_gorsel.py` (B'nin 14 adımı, `B_adim_adim.png`).
    - **YOLO → ONNX** (`models/yolo11n.onnx`, 320). `phone_detector.OnnxYolo` OpenCV DNN ile çalışıyor (letterbox, (1,84,N) çözümleme, NMS). `config.YOLO_BACKEND="onnx"`. Ultralytics ile %95/%100 aynı, 3 kat hızlı. Pi'de PyTorch gerekmez.
    - `4_MODEL_EGIT.bat`: hepsini sırayla çalıştırıp raporu günceller.
    - Rapor: bölüm 8 (öğrenen modeller + teori), 9 (Pi 5 4 GB), 10 (sonuçlar `egitim/sonuclar/*.json`'dan otomatik). Kılavuz: bölüm 12 (veri seti nerede, eğitim, sonuç okuma).
    - Gözlem: 640×480'de göz ~25 px → klasik göz bebeği/doku bulanık, B'nin zayıflık nedeni. K002 (telefon yanda) en zor kişi.
    - **Son sonuçlar (LOPO, 7 kişi, 1970 örnek):** A %88,2 / F1 0,897 / 14,8 ms; B %83,7 / 0,859 / 26,8 ms (3 sınıfta en iyi %91,9); **C %89,2 / 0,905 / 31,0 ms (önerilen)**; D %80,3 / 0,827 / 8,6 ms (kişiden kişiye %61–100, MediaPipe gerektirmez). C'nin RF'si 400 → 100 ağaç (doğruluk aynı, 52 → 15 ms). D ONNX + OpenCV DNN, PyTorch ile birebir aynı (blob: 1/255 ölçek + ImageNet ortalaması×255, sonra std'ye bölme).
    - **Bulgu:** öğrenen modeller ODAKLI'yı ASAGI sanıyor (C %20, D %26; klavye ↔ telefon). A, kişiye özel kalibrasyon sayesinde ODAKLI'da %100. İyileştirme önerisi: kalibrasyona göre bağıl öznitelikler eklemek.
    - **Henüz yapılmadı:** en iyi modelin (C) canlı sisteme takılması; kalibrasyon öznitelikleri.

19. **(3 Aralık akşam) K009, K010, K011 denemeye kaydedildi.** K010 incelendi ve gerçek veri setine taşındı (.3.'te telefon kameranın en altında, sadece gözle aşağı bakıyor; kural %2 uyum ama etiket doğru). K009 (ikinci .1. bölümünde aşağı bakıyor, gözler kapalıya yakın; .2. ortasında kamera açısı değişmiş) ve K011 (.3.'te aşağı-sola bakıyor, bir karede kalem var) kullanıcının kare incelemesini bekliyor, **denemede**.
    - **Kullanıcı kuralı:** kağıda not alma / kitaptan okuma kareleri **silinir** (veri setine alınmaz).
    - Yeni: `veri_yonet.py kare-sil / kare-geri` (dosyalar çöpe, ±0,25 sn CSV satırları gecerli=0, session_info `silinen_kareler`; gorev-geri silinmiş kareleri geri getirmez) ve `kare_incele.py` + `5_KARE_INCELE.bat` (kare kare gezme, X ile işaretleme, ESC ile silme; önce şüpheli kareler).

20. **(4 Aralık) K013–K018 kaydedildi (K012 yok).** İncelendi, etiketler doğru (düşük uyumlar programın hatası: K013/K017 .1.'de gözle klavyeye bakma → program "aşağı"; K015 .2.'de geniş tarama). K013, K014, K016, K017, K018 gerçek veri setine taşındı. K015'i kullanıcı kendisi taşımış; .3. sonundaki 5 kare (telefonu bırakıp kameraya bakıyor) `kare-sil` ile silindi. **Gerçek veri seti: 14 kişi** (K001–K003, K005–K008, K010, K013–K018). Denemede K009, K011 kullanıcının kare incelemesini bekliyor.
    - Gözlem: bölüm sonunda kişi bir sonraki komutu yazmadan önce davranışı değiştirebiliyor (K015); `PANEL_TAIL_TRIM_SEC` 1,5 → 3 sn yapılabilir (öneri, yapılmadı).
    - Modeller henüz 7 kişiyle eğitildi; 14 kişiyle `4_MODEL_EGIT.bat` yeniden çalıştırılmalı.

21. **(4 Aralık) K009 ve K011 incelendi ve gerçek veri setine taşındı.** K009: kullanıcı .2.'den kamera oynatılırken çekilmiş 8 kareyi sildi (yanlışlıkla silinen 1 telefon karesi geri alındı); K011'de silinecek kare yok. **Gerçek veri seti: 16 kişi** (K001–K003, K005–K011, K013–K018), 5722 fotoğraf (1765 / 1433 / 1853 / 671). Denemede gerçek kayıt kalmadı.

22. **(4 Aralık) 16 kişiyle yeniden eğitim + öğrenme rehberi.**
    - Bölme (kullanıcı seçti, seçenek 2): `egitim/bolme.py`, test kişileri **K001, K005, K014** (%20, seed 42, `egitim/veri/test_kisileri.json`, sabit). Kalan 13 kişide GroupKFold(4) = doğrulama. Son modeller 13 kişiyle eğitilip testte bir kez ölçülüyor. JSON yapısı `{"cv": ..., "test": ...}`.
    - Kalibrasyon öznitelikleri `ozellikler.features_K` / `kalibrasyon_ozeti` (9 bağıl açı) → modeller B, BK, C, CK. Doğrulama: A 81,3; B 78,6; BK 80,1; **C 89,1**; CK 89,1. Test: A 94,7; B 92,6; BK 93,4; C 98,0; CK 97,6. K, B'ye +1,5 puan katkı verdi, C'ye vermedi (bulgu olarak yazıldı). Test doğrulamadan yüksek çünkü test kişileri "kolay".
    - CNN memmap ile eğitiliyor (`egit_cnn.py`, ~1 saat).
    - **Kullanıcı öğrenmek ve hocaya anlatmak istiyor:** `Odak_Buddy_Hocaya_Anlatim_Rehberi.docx` (`claude_devam/rehber_olustur.py`): her yöntem için Ne / Nasıl / Neden / Bizde / Hoca sorarsa, kavram sözlüğü, SSS, sunum akışı, kod haritası, **ders slaytları (C:/Users/hp/Desktop/okul/bilgisayarlıgörü, hafta 1–4) ile eşleşme tablosu** ve "neden kullanmadık" tablosu. Bundan sonra her adımda NEDEN de anlatılmalı.
    - Derste olup eklenen: yalnızca **Laplacian varyansı** (`ozellikler.netlik`, tam kare 320×240; yüzlü karelerde kaydın ortancasına göre <%60 → kare incelemede "bulanık olabilir"; `labels.csv` artık `netlik` sütunu yazıyor). Bulgular: boş duvar düşük çıkıyor (doku), yüzlü karelerin %0,4'ü eşik altı, yarısı gerçekten bulanık; kamera açısı değişimini yakalamıyor. Otsu↔adaptif, Canny, medyan kullanıcıyla konuşulup gereksiz bulundu.
    - Kullanıcı ayrı kamera almayacağını sordu: **Pi'de canlı sistem için kamera gerekli** (USB webcam önerildi); alan kayması uyarısı yapıldı.
    - **En iyi modelin canlı sisteme takılması kullanıcıyla birlikte konuşulup karar verilecek** (kullanıcı açıkça istedi). 4 Aralık sabah kullanıcıyla konuşulup 2 sn modeli takıldı (madde 26).

23. **(4 Aralık) Ekip paylaşım paketi:** `paylasim_paketi.py` → Masaüstü `Odak_Buddy_Paylasim/` + `.zip` (~25 MB): kod, .bat'lar, `0_KURULUM.bat`, `BENI_OKU.txt`, models (face_landmarker.task, yolo11n.onnx), eğitilmiş B/BK/C/CK (+ D, yalnız gerçek eğitim bittiyse), sonuçlar, test_kisileri.json, belgeler/, claude_devam/. **Veri seti (logs) konmadı** (kişisel veri + büyük). `requirements.txt` (çalıştırma: mediapipe, opencv-python, numpy, pynput, scikit-learn, joblib) ve `requirements_egitim.txt` (torch, torchvision, onnx, onnxruntime, matplotlib, python-docx, ultralytics) ayrıldı. CNN bitince paket yeniden üretilmeli.

24. **(4 Aralık) Fotoğrafsız veri seti (Excel/CSV):** `veri_seti_disa_aktar.py` → `veri_seti_olculer/odak_buddy_veri_seti.xlsx` (sayfalar: veri, sutunlar, ozet, bilgi) + `.csv`. 16 kişi, 16.633 satır (5 Hz), ölçümler + gerçek etiket + test_kisisi, yüz/landmark yok → paylaşım paketine eklendi. `egitim/egit_csv.py` (sadece 13 ölçüm, RF): doğrulama %89,0 / F1 0,907, test %96,6. **Bulgu:** landmark'lar C'ye katkı vermiyor (13 ölçümle C %89,4 vs landmark'lı %89,1); en önemli öznitelikler bas_pitch, katilimci_var, bakis_pitch, telefon_guveni. Rapora/rehbere eklenmeli (CNN sonrası son güncellemede). openpyxl kuruldu.

25. **(4 Aralık gece, kullanıcı uyurken; tam yetki, kurallar: veri setine dokunma, geri dönüşsüz iş yapma, sonunda bildir)**
    - Veri seti yedeği: `logs_yedek_20261204` (16.011 dosya, birebir). Kod yedeği: `kod_yedek_20261204` (38 dosya).
    - **CNN (D) 16 kişiyle:** doğrulama %81,8 / F1 0,841, test %94,6; ONNX/OpenCV = PyTorch (fark 1e-5). En hızlı (7 ms), MediaPipe gerektirmez; kişiye göre %71–95.
    - **Son tablo (doğrulama / test):** A 81,3/94,7 · B 78,6/92,6 · BK 80,1/93,4 · **C 89,1/98,0** · CK 89,1/97,6 · D 81,8/94,6. Hız (ms/kare, tek iş parçacığı, MediaPipe dahil): A 12,9, B 23,8, C 26,9, D 7,3; YOLO ONNX 43,7 (ayrı iş parçacığı).
    - **Deney 1 (zaman penceresi, `egitim/deneyler/zamansal_deney.py`):** 13 ölçüm + son N satırın ortalama/std/fark (nedensel). Doğrulama: tek kare 89,0 → 1 sn 92,3 → **2 sn 93,4** → 3 sn 93,9 → 5 sn 95,4 (test 96,6 → 99,4). HistGradientBoosting ≈ RF; çoğunluk oyu pencerenin üstüne katkı vermiyor.
    - **Deney 2 (tepki gecikmesi, `gecikme_deneyi.py`):** 48 geçiş taklidi (her kişi kendini görmemiş modelle): ortalama gecikme tek kare 0,4 sn, 1 sn 0,6, **2 sn 1,0** (%90'ı 1,8 sn), 5 sn 2,2 (%90'ı 4,8 sn). Öneri: 2 sn.
    - **Aday model** `egitim/deneyler/aday_model_C_2sn.joblib` (dict: model, oznitelikler, pencere_satir=10, hz=5), test %99,4, 13 ms. (4 Aralık sabah kullanıcı onayıyla TAKILDI, bkz. madde 26.) Canlıya takmak için: FaceFeatures'tan 13 ölçüm (açılar ±90 kırpılı) → 5 Hz halka tampon → pencere öznitelikleri (`zamansal_deney.window_feats` mantığı) → predict.
    - **Kod temizliği** (kullanıcı: "temiz, anlaşılır, kullanılmayan şey olmasın"): silinen `config.LABELS`, `overlay.legend_lines`, `--recalibrate`, `Calibration.load/save` + `config.CALIBRATION_FILE` (calibration.json artık yazılmıyor; kalibrasyon session_info'da), iki kullanılmayan import. Kamerasız regresyon testi geçti.
    - Rapor bölüm 10.4 (zaman/gecikme), rehberde "Zaman penceresi" yöntemi eklendi. Paylaşım paketi CNN + deneylerle yeniden üretildi.
    - Gece özeti Claude Docs belgesinde: https://claude.ai/artifact/HFkrZ1wYVTBYeLWXLNzKLq

26. **(4 Aralık sabah) 2 sn modeli canlı sisteme takıldı** (kullanıcı: "tamam tak, deneme modunda bakalım").
    - `model_karar.py`: `ModelClassifier(StateClassifier)` — kurallar her karede çalışır (kayıt + "uyukluyor"), 5 Hz'de 13 ölçüm 10'luk tampona, `[şimdi, ort, std, şimdi−en eski]` → RF; 1 sn'den uzun kesintide tampon sıfırlanır. 2 = dikkat dağınık → yüz yoksa YUZ_DONUK, değilse bakış yönüne göre SAGA/SOLA. `make_classifier(cal)`: model yoksa/açılamazsa kurallar.
    - (Madde 27'de yeniden düzenlendi: ayar artık `config.KARAR_MODELI`, model `Modeller/C2sn_Zaman_Penceresi/`.) `config.MODEL_PATH` MediaPipe'ındır, karıştırma.
    - Kayıt: `etiket/detay/anlik_detay/reason` **kuralın** tahmini olarak kaldı (A modeli `veri_hazirla` → `kural_tahmin` bununla ölçülüyor); yeni sütun `model_detay` (sona eklendi; veri_yonet dosyanın kendi sütunlarını kullandığı için eski oturumlar etkilenmez).
    - Doğrulama: canlı yol = toplu yol, test kişilerinin 2806 satırında %100 aynı karar (%99,4 doğru); kamerasız panel testi geçti.
    - Yeni başlatıcı `6_CANLI_DENE.bat` (`main.py --windowed --no-record`): panelde yüz kullanıcının etiketini gösterdiği için programın kendi kararını görmek isteyen kullanıcıya eklendi.

27. **(4 Aralık) Her model ayrı klasörde, hepsi canlı denenebilir** (kullanıcı: hocaya "diğer modelleri göster" denirse diye; her model için kod/eğitim/rapor ayrı dosyalansın).
    - `Modeller/<klasör>/`: `DENE_<ad>.bat` (`main.py --windowed --no-record --karar <ad>`), `EGIT.bat`, `canli.py` (elle yazılır: `Karar(OgrenenModel)` sınıfı, `tahmin(frame, f, now) -> (no, güven)`), model dosyası, `sonuclar/`, `<ad>_Model_Raporu.docx` (kodlar Ek A'da). Klasörler A_Kurallar, B_Klasik_Goruntu_Isleme (B, BK), C_MediaPipe_RF (C, CK), D_CNN, C2sn_Zaman_Penceresi.
    - Üretici: `python claude_devam/model_klasorleri.py` (model dosyalarını `egitim/modeller/`'den kopyalar, raporları üretir; `canli.py`'ye dokunmaz). `4_MODEL_EGIT.bat` sonunda çalışır.
    - `model_karar.py`: ortak `OgrenenModel(StateClassifier)` (kurallar her karede; 5 Hz tahmin; tek kare modellerde 1 sn çoğunluk oyu, C2sn'de yok), `make_classifier(cal, ad)` klasörden `canli.py`'yi importlib ile yükler, hata olursa kurallar. `config.KARAR_MODELI = "C2sn"`; `main.py --karar`. `classifier.update(f, now, frame)` (frame B ve D için).
    - Ekran: `[<model adı> %güven]  etiket ...` (main.py).
    - `egitim/egit_zaman.py`: C2sn'nin kalıcı eğitimi (CV 0,934 / test 0,994, gece ile aynı) → `egitim/modeller/model_C2sn.joblib`, `metrikler_C2sn.json`. `zamansal_deney.py` artık `load/window_feats/rf/F`'yi buradan alır. `egit_klasik.py` argümanla seçilebilir (`A B BK C CK`).
    - Doğrulama: canlı `canli.py` kodları kaydedilmiş öznitelikler üzerinde 80/80 aynı karar (B'de SVM için `predict` kullanılmalı; `predict_proba` argmax'ı 2/80 farklıydı). 7 modelin hepsi kamerasız gerçek akıştan geçti; karar süresi 4–11 ms.
    - `models/odak_modeli_2sn.joblib` ve `USE_FOCUS_MODEL/FOCUS_MODEL_PATH` kaldırıldı.
    - Rapor 10.5 (farkların nedenleri), 10.6 (model klasörleri); rehber 7.1/7.2 güncel.

28. **(4 Aralık) Landmark'lardan türetilmiş ölçümler + hız** (kullanıcı: "işe yarayan landmark ekleyemez miyiz", "raporla, önemli"; "kasma var, Pi'de artar mı").
    - `egitim/deneyler/landmark_deneyi.py` → `sonuc_landmark.json`: 9 ölçüm (yuz_x, yuz_y, **yuz_boyu** = göz arası/genişlik, yuz_oran, ear_sag/sol, iris_v_sag/sol, agiz). Fotoğraflı 5.722 karede doğrulama: 13 ölçüm 0,894 → +yuz_boyu 0,934 → +9 ölçüm 0,940; C2sn (aynı kareler) 0,940 → **C2snL 0,957** (test 0,990). yuz_boyu 16 kişinin hepsinde DIKKAT/ASAGI'da küçük (gerçek davranış), |yaw| ile r=−0,65. Kişiye göre oranlama (oturum ortancası) daha kötü (0,926) → mutlak değer; koşul: Pi kamerası aynı konumda.
    - **C2snL canlıya TAKILMADI** (kullanıcı kararı bekleniyor). Takmak için: `Modeller/C2snL_.../canli.py` (pencere + `landmark_olculeri(f.landmarks)`), eğitim fotoğraflı satırlarda. Öneri: data_logger her satıra 9 ölçümü yazsın (gelecek kayıtlar 3x veri).
    - Rapor 10.7 (landmark), 10.8 (hız); rehberde YONTEM "Landmark'lardan anlamlı ölçümler" + bölüm 8 hız maddeleri.
    - **Hız:** profil (bu PC, kare başına): MediaPipe 12,9, yüz ağı çizimi 13,0, ekran 8,5, model 1,9 ms. `overlay.py` tek `cv2.polylines` (TESS_IDX/CONTOUR_IDX), `faces.py` yüz önbelleği (`_FACE_CACHE`, `_render_face`) → 36,4 → 24,4 ms; eski/yeni çizim piksel piksel aynı. (overlay/faces'ın değişiklik öncesi kopyası kod_yedek_20261204'te; bu kopya gece temizliği SONRASI hali.)
    - Pi riski (ölçülmedi): `_eye_gaze` EMA'sı (EYE_SMOOTH) kare başına → kare hızı düşerse göz açısı yumuşatması zamanda uzar; Pi'de fps çok farklıysa zamana bağlı yap ve doğrulama kaydıyla kontrol et.
    - Dosya kapatma: egit_zaman/landmark_deneyi `with open` kullanıyor.
29. **(4 Aralık) GitHub (gizli depo) hazırlığı** (kullanıcı: "her şeyi açıklayarak GitHub'a yükle, ekip aynı şekilde veri kaydetsin, sadece izin verdiklerim görsün"; "veri seti Excel olarak gitsin, aynı eğitilmiş modeli kullansınlar").
    - Proje klasöründe `git init` (dal `main`, yerel kimlik "Odak Buddy"). `.gitignore`: `logs*/`, yedekler, **gerçek yüz içeren** `Odak_Buddy_Proje_Raporu.docx`, `Odak_Buddy_Hocaya_Anlatim_Rehberi.docx`, `B_Model_Raporu.docx`, `rapor_gorseller/`, `B_adim_adim.png`, `egitim/veri/*` ara dosyalar, `model_D.pt`, `01_KAYNAK_KODLAR.md`. Depoda: kod, eğitilmiş modeller, fotoğrafsız veri seti (xlsx+csv), kılavuz, malzeme listesi, A/C/D/C2sn raporları.
    - Yeni `README.md` (GitHub ana sayfası: ne/neden/nasıl, akış şeması, sonuçlar, kod haritası) ve `EKIP_KAYIT_TALIMATI.md` (kurulum, kod aralıkları K100–K199 / K200–K299 …, kayıt ortamı, 10 dk senaryo, kare inceleme, kayıtları Drive/USB ile proje sahibine gönderme; GitHub'a değil).
    - `0_KURULUM.bat` artık kök klasörde (paylasim_paketi kopyalıyor). `config.KAMERA` (None = otomatik; USB webcam için 1), `main.py` bunu kullanıyor.
    - Yükleme: gh CLI kuruldu (winget), kullanıcı `gh auth login` yapacak, `gh repo create --private`, ekip `Settings → Collaborators` ile eklenecek.

30. **(5 Aralık) K019, K020, K021 kaydedildi, incelendi, gerçek veri setine taşındı; modeller 19 kişiyle yeniden eğitildi** (kullanıcı: "al, taşı, yeniden eğit, GitHub'ı güncelle").
    - Yeni 3 kişi (görülmemiş) üzerinde canlı C2sn %93,0, kurallar %86,7. K020 .3.'te telefon kucakta, kadraj dışında → en zor.
    - Eski modeller/sonuçlar: `model_yedek_20261205_16kisi/` (gitignore). Test kişileri aynı (K001, K005, K014); geliştirme 16 kişi.
    - Doğrulama / test: A 82,1/94,7 · B 76,5/93,1 · BK 78,5/94,1 · C 85,6/98,0 · CK 85,7/97,3 · **D 84,8/97,1** (13→16 kişi +3 puan) · **C2sn 93,1/99,4**. Doğrulamanın düşmesi yeni zor kişilerden; test sabit ve kötüleşmedi.
    - Deneyler yeniden: zaman (tek kare 87,9 → 2 sn 93,1 → 5 sn 95,6), gecikme 57 geçiş (2 sn ort. 1,1 sn), landmark (13 ölçüm 87,4 → +yuz_boyu 91,0 → C2snL 94,6; HGB 96,3), hata analizi (yarısı K009/K021/K011). `zamansal_deney.py` artık 3/5 sn ve birleşik pencereyi de yazıyor (`sonuc_zamansal_ek.json`); `gecikme_deneyi.py` `egit_zaman`'ı kullanıyor.
    - Rapor/rehber/model raporları/README sayıları güncellendi; GitHub güncellendi.
31. **(5 Aralık) Raspberry Pi 5 kurulum denemesi: açılmadı.**
    - Eski Lexar bellek bozuk (aynı blokta G/Ç hatası); dosyaları Masaüstü `USB_Lexar_yedek`. Yeni SanDisk 64 GB'a Raspberry Pi OS 64-bit yazıldı (Imager; hostname `odakbuddy`, kullanıcı `buddy`, SSH yalnız anahtar: laptop `~/.ssh/id_ed25519`, ev Wi-Fi'si, cloud-init). `config.txt` sonuna `usb_max_current_enable=1` eklendi.
    - Pi (gerçek Pi 5; fotoğraflar `C:/Users/hp/mediapipe_projem/pi5_fotolar`) Apple 20 W ile prizde, bellek mavi portta: ağda yok; `cmdline.txt` hâlâ `resize` içeriyor ve rootfs 5 GB → Linux hiç başlamadı (bootloader USB'yi açmıyor). Imager "Bootloader → USB Boot" denendi: hızlı yeşil yanıp sönme yok. Kullanıcı microSD almak istemiyor; mikro HDMI kablo yok. Öneri: mikro HDMI kablo (teşhis) / resmi 27 W adaptör / microSD.
    - **Kullanıcının netleştirdiği amaç (5 Aralık):** Pi'de kayıt yapılmayacak. Pi yalnızca laptopta eğitilen modeli (C2sn) çalıştırıp kullanıcının durumuna göre anlık yüz ifadesi gösterecek ("minik robotik dost"). Pi'de gerekenler: kurulum + MediaPipe kontrolü, "sadece yüz" tam ekran modu, açılışta kendiliğinden başlama, hız/göz yumuşatması kontrolü. Etiket paneli/pynput Pi'de gerekmez.
    - Laptop: USB-C (Thunderbolt) ve HDMI çıkışı çalışmıyor; Windows 31.07.2026'da kurulmuş, o tarihten beri harici monitör hiç tanınmamış → HP sürücüleri (chipset, Thunderbolt, grafik, BIOS) eksik olabilir; HP Support Assistant önerildi.

32. **(5 Aralık) Kod temizliği + kod haritası** (kullanıcı: "hoca kodunda ne yazdın, şu nerede diyecek; temiz, net kod").
    - Yedek: git etiketi `temizlik_oncesi_20261205`.
    - Kaldırılanlar (hiç kullanılmamıştı; 19 kaydın hepsi panelle): `collect.py` (talimatlı mod) + `config.COLLECT_*`; serbest modda kayıt ve 1–4 elle etiket tuşları; `--collect`, `--no-record`, `--deneme`, `--no-preview` argümanları; YOLO'nun ultralytics yedek yolu (`YOLO_BACKEND`, `YOLO_MODEL_PATH`); modellerin kullanmadığı `yaw_ratio/pitch_ratio/dyaw/dpitch` (CSV sütunları ve `Calibration.yaw/pitch`; eski kayıtlarda duruyor, kod sütunları adla okuduğu için sorun yok); `SAVE_IMAGES/SAVE_LANDMARKS`; `FaceFeatures.participant_box`, `YoloResult.age`, `Camera.reconnects`; `PROJE_NOTLARI.md`, `paylasim_paketi.py` (GitHub'la gereksiz), `egitim/egit_csv.py` (egit_zaman ile aynı iş).
    - `main.py`: iki mod — canlı mod (`run_live`, kayıt yok; tuşlar q k b l p d) ve `--panel --kisi` (kayıt). `DataLogger` yalnız panel için (her zaman `logs_bekleyen/`). `beep` panel.py'de. `faces.put_center` (önceden `_put_center`). `IMAGE_EVERY_SEC = 0.5` (önceden "2 sn'de bir" yazan belgeler düzeltildi). Yanlış yorumlar düzeltildi (data_logger sütun açıklaması eski numaralamaydı; veri_yonet etiket-degistir örneği).
    - `paketi_guncelle.py` dosya listesini artık `git ls-files`'tan alıyor.
    - Yeni `KOD_HARITASI.md`: 3 yolculuk (veri seti çekme / model öğrenme / canlı karar) adım adım dosya → fonksiyon + ders konuları tablosu. README §6 ve rehber §11 buna işaret ediyor. Kılavuz (bölüm 4.2, 5, 6, 7.1, 8, 9, 11, dosyalar) ve rapor güncellendi.
    - Kullanıcı temizlik sonrası 6_CANLI_DENE.bat ile kamerayla denedi: çalışıyor (5 Aralık).
    - Test: kamerasız uçtan uca (sahte kamera + zamanlı tuşlar, geçici klasör): panel kaydı (.1., .2., .9., .3., ESC→D) ve canlı mod (hiç dosya yazmadı) geçti; 7 modelin hepsi canlı yoldan çalıştı; veri_yonet gerçek veride çalışıyor.

## 4. Şu anki durum

- Kod Windows'ta hazır. Testlerin hepsi **kamerasız** yapıldı: kayıtlı kareler + sahte kamera ve tuşlar, ayrıca kuralların birim testleri.
- **Kullanıcı etiket panelini (her pencerede tuş, 4 numaralı etiket) henüz kamerayla denemedi.**
- Sıradaki adım: kullanıcı `1_DENEME_BASLAT.bat` ile K00 denemesi (etiket paneli) yapacak ve `python veri_yonet.py goster K00` çıktısını paylaşacak. Görev süreleri, talimatlar ve programın doğruluğu buna göre ayarlanacak.

## 5. Sonraki adımlar (yapılacaklar)

1. K00 denemesini değerlendir: görevler anlaşılır mı, süreler uygun mu, `program_ayni` oranları, yanlış kızgın yüz var mı.
2. Gerekirse `config.py` ayarları: `GAZE_*_MARGIN_DEG`, `HEAD_*`, `EYE_GAIN`, `EYE_SMOOTH`, `COLLECT_PROTOCOL`.
3. 10–15 katılımcıyla gerçek kayıt (K01…K15). Kişisel veri: onam alınması ve kod–isim eşleşmesinin ayrı tutulması önerildi.
4. Raspberry Pi 5 kurulumu ve FPS testi. Picamera2 kodu hazır ama denenmedi.
5. Toplanan veriyle model eğitimi: `gecerli=1` satırlar, etiket olarak `elle_etiket`, **eğitim/test ayrımı kişi bazında**. Girdi olarak `.npy` (478×3 landmark) veya CSV özellikleri kullanılabilir.
6. Veri yetmezse hazır veri setleri: BIWI, MPIIFaceGaze, UTA-RLDD, DAiSEE (ayrıntı `PROJE_NOTLARI.md`).

## 6. Bilinen sınırlar ve dikkat

- Klavyeye bakmak odaklı sayıldığı için klavye hizasında tutulan telefon ayırt edilemiyor.
- 640x480'de iris küçük (göz genişliği ~35–40 px), göz açısı titrek. Gerekirse 1280x720'ye çıkılabilir, ama Pi'de hız düşer.
- Baş çok dönünce iris ölçümü güvenilmez. O durumda baş kuralı devreye giriyor.
- OpenCV `putText` Türkçe harf çizemiyor, ekrandaki metinler ASCII.
- Toplama modunun yazma görevinde tüm tuşlar yazıya gidiyor (`r` çalışmıyor, sadece ESC).
- `labels.csv` dosyası Excel ile kaydedilmemeli.

## 7. Dosya haritası

Güncel harita: kök klasördeki KOD_HARITASI.md (dosya → fonksiyon, üç yolculuk, ders konuları).

## 8. Claude için çalışma kuralları

- Türkçe yanıt ver. Kullanıcıya her zaman "neye tıklayacağım / neye basacağım" düzeyinde adımlar ver.
- 4 numaralı etiketi (numara = tuş), 3'lü `ana_etiket` ve 5'li iç durum eşlemesini koru.
- Etiket doğruluğu öncelikli: veri setine giren her şey talimattan gelsin. Program tahminini etiket olarak kullanma.
- Deneme verisi asıl veriye (`logs/`) karışmasın. Kalıcı silme yapma.
- Kamerayı kullanan programı zorla kapatma, kapatılmasını da önerme.
- Kodu değiştirirsen kullanıcıya neyi değiştirdiğini söyle ve Word kılavuzunun da güncellenmesi gerektiğini hatırlat.


33. (5 Ara) Pi robot modu hazirlandi: `main.py --robot` (tam ekran, yalniz yuz, kayit yok), `pi/` klasoru (PI_KURULUM.sh: apt picamera2 + .venv --system-site-packages + requirements_pi.txt [scikit-learn==1.9.1, model bu surumle], acilista autostart; PI_BASLAT.sh; PI_OKU.txt). Kamerasiz test gecti; Pi uzerinde HENUZ denenmedi (Pi acilmiyor, micro-HDMI + 27 W adaptor bekleniyor). Pi'de ilk is: MediaPipe'in Pi'deki Python surumuyle kurulup kurulmadigi.
34. (5 Ara) Teslim paketi yalniz CALISTIRMA icin: kayit/duzenleme/egitim baslaticilari ve kayit kilavuzu pakette yok (kodlar duruyor); kokte 3_RASPBERRY_PI_KURULUMU.txt. Paketten test: robot modu Pi kutuphaneleriyle (torch/pynput/openpyxl yok) + 7 modelin canli modu gecti.
35. (5 Ara) Arkadasin PR #1 testleri (test/leak_check.py, nested_cv.py) birlestirildi; 19 kisiyle sonuc test/SONUC_19_KISI.md: sizinti yok, durust ~%92, secim iyimserligi ~0, 2 sn 1 sn den biraz iyi (anlamli degil) -> C2sn 2 sn de kaldi.
36. (5 Ara) Rapora 10.10 (bagimsiz dogrulama testleri: 7 tablo) ve rehbere 7.3 + soru-cevap eklendi; ozet ve 12/14 deki eskimis cumleler guncellendi.
