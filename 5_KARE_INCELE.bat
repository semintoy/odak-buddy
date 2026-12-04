@echo off
cd /d "%~dp0"
title Odak Buddy - KARE INCELEME
python veri_yonet.py liste
python veri_yonet.py liste --deneme
echo.
echo ==============================================================
echo  KARE INCELEME: bir kaydin fotograflarini tek tek gez, hatalilari sil
echo  Once programin etikete UYMADIGI (supheli) kareler gosterilir.
echo.
echo   D / sag ok : sonraki      A / sol ok : onceki     W / S : 10 kare
echo   X          : SIL olarak isaretle (tekrar basinca kaldirir)
echo   ESC        : bitir, isaretlileri sil (geri alinabilir)
echo   Q          : hicbir sey silmeden cik
echo ==============================================================
echo.
set "KISI="
set /p KISI=Incelenecek katilimci kodu (orn. K011): 
if "%KISI%"=="" goto son
set "BOLUM="
set /p BOLUM=Sadece bir bolum icin numarasini yaz (hepsi icin bos birak, Enter): 
if "%BOLUM%"=="" (python kare_incele.py %KISI%) else (python kare_incele.py %KISI% --bolum %BOLUM%)
echo.
python veri_yonet.py goster %KISI%
:son
pause
