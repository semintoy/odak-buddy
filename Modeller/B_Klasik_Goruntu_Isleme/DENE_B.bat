@echo off
cd /d "%~dp0..\.."
title Odak Buddy - CANLI DENEME: model B
echo ==============================================================
echo    CANLI DENEME - ekrandaki yuzu MODEL B belirler
echo    Hicbir sey kaydedilmez.
echo ==============================================================
echo  1) 30 sn ekrani ve klavyeyi gozlerinle tara.
echo  2) Dene: ekrana bak (gulen), saga/sola bak (kizgin), telefona bak (kizgin), kameradan cik (saskin).
echo  3) Bitince program penceresinde ESC veya q.
echo  !! Bu siyah pencereyi X ile KAPATMA !!
echo.
python main.py --windowed --no-record --karar B
echo.
pause
