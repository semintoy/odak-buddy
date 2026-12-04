@echo off
cd /d "%~dp0..\.."
title Odak Buddy - EGITIM: model C2sn
echo ==============================================================
echo    MODEL C2sn - yeniden egitim (veri seti yalnizca okunur, kamera kullanilmaz)
echo ==============================================================
echo [1/3] Olcum veri seti (CSV) hazirlaniyor...
python veri_seti_disa_aktar.py || goto hata
echo [2/3] Egitiliyor...
python egitim\egit_zaman.py || goto hata
echo [3/3] Model klasoru ve rapor guncelleniyor (Word dosyalari kapali olmali)...
python claude_devam\model_klasorleri.py || goto hata
echo BITTI.
pause
exit /b 0
:hata
echo HATA olustu, yukaridaki mesaja bak.
pause
exit /b 1
