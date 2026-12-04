@echo off
cd /d "%~dp0..\.."
title Odak Buddy - EGITIM: model C
echo ==============================================================
echo    MODEL C - yeniden egitim (veri seti yalnizca okunur, kamera kullanilmaz)
echo ==============================================================
set /p H=Veri seti degistiyse once oznitelikler yeniden cikarilmali. Cikarilsin mi? (E/H): 
if /i "%H%"=="E" (python egitim\veri_hazirla.py || goto hata)
echo [2/3] Egitiliyor...
python egitim\egit_klasik.py C CK || goto hata
echo [3/3] Model klasoru ve rapor guncelleniyor (Word dosyalari kapali olmali)...
python claude_devam\model_klasorleri.py || goto hata
echo BITTI.
pause
exit /b 0
:hata
echo HATA olustu, yukaridaki mesaja bak.
pause
exit /b 1
