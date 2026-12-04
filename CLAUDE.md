# Odak Buddy

Raspberry Pi 5 + kamera + MediaPipe ile odak takibi. Veri seti kaydı ve model eğitimi laptopta; Pi yalnızca canlı modeli çalıştırıp yüz ifadesi gösterecek ("robotik dost", Pi'de kayıt yok).
**Önce `claude_devam/00_DEVAM_NOTU.md` dosyasını oku**: kullanıcı, kararlar, geçmiş, şu anki durum ve sonraki adımlar orada.

## Kısa kurallar
- Kullanıcıyla **Türkçe** konuş. Teknik değil: tıklama/tuş düzeyinde numaralı adımlar ver. Komut yerine `.bat` başlatıcıları tercih edilir.
- Etiketler (numara = paneldeki tuş): **1 ODAKLI** (gülen; ekran + klavye), **2 DIKKAT_DAGINIK** (kızgın), **3 DIKKAT_DAGINIK_ASAGI** (kızgın; telefon/uyku), **4 KISI_YOK** (şaşkın). `ana_etiket` 3 sınıf. İçeride 5 durum var (`config.CLASS_FOR_LABEL`). Bu eşlemeyi koru.
- Veri setindeki etiket **elle** gelir: etiket paneli (`main.py --panel`, `.1.`–`.4.` kombinasyonları, pynput ile her pencerede). `main.py` panelsiz açılınca canlı moddur ve hiçbir şey kaydetmez. Programın tahmini sadece karşılaştırma içindir.
- Asıl veri `logs/` klasöründe, deneme (K00 kodu ya da kayıt sonunda D seçimi) `logs_deneme/` klasöründe. Silme `veri_yonet.py` ile yapılır ve silinenler `logs_silinen/` klasörüne taşınır. **Kalıcı silme yok.**
- **Kamerayı açan programı kendin çalıştırma**, zaman aşımıyla öldürme. HP HD Camera sürücüsü kilitleniyor; düzeltmek için Aygıt Yöneticisi'nden kaldırıp yeniden başlatmak gerekiyor. Kullanıcı çalıştırır ve q/ESC ile kapatır. Testleri kamerasız yap: `logs_deneme/session_20261202_151524/frames` kareleri, sahte kamera ve sahte `cv2.waitKey`.
- Windows'ta kamera yalnızca `cv2.CAP_DSHOW` ile çalışıyor.
- Bilgisayarlı görü dersi projesi: ekranda landmark çizimi (`overlay.py`) ve YOLO11n telefon/kişi tespiti (`phone_detector.py`) var. Teknik değişiklikte `python claude_devam/rapor_olustur.py` ile proje raporunu da güncelle.
- Kod değişince:
  - Word kılavuzunu `python claude_devam/kilavuz_olustur.py` ile yeniden üret (Word'de açıksa kullanıcı önce kapatmalı).
  - Claude paketini `python claude_devam/paketi_guncelle.py` ile güncelle.
  - Durum değiştiyse `claude_devam/00_DEVAM_NOTU.md` dosyasını da güncelle.
- Model eğitimi `egitim/` klasöründe (`4_MODEL_EGIT.bat`). Değerlendirme her zaman **kişi bazında** (leave-one-person-out). B/C öznitelikleri `egitim/ozellikler.py` içinde, canlı sistem de aynı kodu kullanmalı.
