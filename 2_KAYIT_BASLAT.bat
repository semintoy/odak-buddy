@echo off
cd /d "%~dp0"
title Odak Buddy - VERI SETI KAYDI
:yeni
cls
echo ==============================================================
echo    ODAK BUDDY - VERI SETI KAYDI
echo ==============================================================
echo.
echo  Katilimci kodu K001, K002, K003 ... gibi olmali (3 haneli).
echo  Her kisiye FARKLI kod ver. K00 deneme kodudur.
echo  Daha once kullanilan kodlar (gercek veri seti ve deneme):
python veri_yonet.py liste
python veri_yonet.py liste --deneme
echo.
set "KISI="
set /p KISI=Katilimci kodunu yaz ve Enter'a bas: 
if "%KISI%"=="" goto yeni
echo.
echo  1) Program acilinca 30 sn ekrani ve klavyeyi gozlerinle tara.
echo  2) Sonra durumu etiketle:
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
echo          G = gercek veri seti   D = deneme   S = sil   K = kayda devam
echo.
echo  Etiket, yenisini yazana kadar acik kalir.
echo  !! Bu siyah pencereyi X ile KAPATMA, programdan ESC ile cik !!
echo.
python main.py --panel --kisi %KISI% --windowed
echo.
echo ==============================================================
echo  %KISI% kaydi bitti ve sectigin yere kaydedildi.
echo  (Secim yapilmadan kapandiysa kayit logs_bekleyen klasorunde bekliyor.)
echo ==============================================================
echo.
choice /c EH /m "Yeni bir katilimci kaydedilsin mi? (E = evet, H = hayir)"
if errorlevel 2 goto son
goto yeni
:son
echo Sonuclari gormek / duzeltmek icin: 3_VERI_DUZENLE.bat
pause
