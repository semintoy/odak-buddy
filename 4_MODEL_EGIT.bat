@echo off
cd /d "%~dp0"
title Odak Buddy - MODEL EGITIMI
echo ==============================================================
echo    ODAK BUDDY - MODELLERI EGIT (gercek veri seti: logs)
echo ==============================================================
echo.
echo  Bu islem gercek veri setindeki tum kisilerle 4 modeli karsilastirir:
echo    A kural tabanli, B klasik goruntu isleme + SVM,
echo    C MediaPipe + Random Forest, D CNN (MobileNetV3)
echo  Sure: B ve C birkac dakika, D (CNN) yaklasik 40-60 dakika.
echo  Bu sirada bilgisayari kapatma. Kamera KULLANILMAZ, pencereyi kapatmak guvenlidir
echo  (ama yarida kalan egitim bastan yapilmali).
echo.
pause
echo [1/4] Veri hazirlaniyor...
python egitim\veri_hazirla.py || goto hata
echo [2/4] A, B, C egitiliyor...
python egitim\egit_klasik.py || goto hata
echo [3/4] D (CNN) egitiliyor... (uzun surer)
python egitim\egit_cnn.py || goto hata
echo      Zaman penceresi modeli (C2sn) egitiliyor...
python veri_seti_disa_aktar.py || goto hata
python egitim\egit_zaman.py || goto hata
echo [4/4] Sonuclar ve grafikler...
python egitim\hiz_olc.py
python egitim\sonuc_raporu.py || goto hata
python egitim\adim_adim_gorsel.py
python claude_devam\rapor_olustur.py
python claude_devam\model_klasorleri.py
echo.
echo ==============================================================
echo  BITTI. Sonuclar: egitim\sonuclar\ozet.md ve grafikler
echo  Proje raporu da guncellendi: Odak_Buddy_Proje_Raporu.docx
echo ==============================================================
pause
exit /b
:hata
echo.
echo  !! HATA olustu. Yukaridaki mesaji Claude'a gonder.
pause
