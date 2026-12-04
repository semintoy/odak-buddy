@echo off
cd /d "%~dp0"
title Odak Buddy - DENEME (K00)
echo ==============================================================
echo    ODAK BUDDY - DENEME  (K00)
echo    Kayitlar logs_deneme klasorune gider, ASIL VERI SETINE KARISMAZ.
echo ==============================================================
echo.
echo  1) Program acilinca 30 sn ekrani ve klavyeyi gozlerinle tara.
echo  2) Sonra durumunu kendin etiketle:
echo.
echo  KOMUTLAR (hangi pencerede olursan ol yazabilirsin):
echo     .1.  1 odakli calisiyor           (gulen yuz)
echo     .2.  2 dikkat daginik             (kizgin yuz)
echo     .3.  3 asagi: telefon / uyuklama  (kizgin yuz)
echo     .4.  4 ekranda yok                (saskin yuz)
echo     .0.  etiketi durdur
echo     .5.  kamera goruntusunu buyut/kucult   .6.  yuz agi (landmark) ac/kapat
echo     .9.  son bolumu sil (tekrar .9. = bir oncekini de sil)
echo     ESC  bitir: ekranda secim cikar (program penceresinde)
echo          D = deneme olarak kaydet   S = sil   K = kayda devam
echo.
echo  Etiket, yenisini yazana kadar acik kalir.
echo  !! Bu siyah pencereyi X ile KAPATMA, programdan ESC ile cik !!
echo.
python main.py --panel --kisi K00 --windowed
echo.
echo ==============================================================
echo  Bitti. Kayit otomatik kaydedildi (logs_deneme klasoru).
echo  Sonucu gormek / silmek icin: 3_VERI_DUZENLE.bat
echo ==============================================================
pause
