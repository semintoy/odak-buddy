@echo off
cd /d "%~dp0"
title Odak Buddy - CANLI DENEME (kayit yok)
echo ==============================================================
echo    ODAK BUDDY - CANLI DENEME
echo    Yuzu PROGRAM kendi karariyla gosterir. Hicbir sey kaydedilmez.
echo ==============================================================
echo.
echo  1) Program acilinca 30 sn ekrani ve klavyeyi gozlerinle tara.
echo  2) Sonra dene: ekrana bak (gulen), saga/sola bak (kizgin),
echo     telefona bak / basini eg (kizgin), kameradan cik (saskin).
echo  3) Bitince program penceresinde ESC veya q bas.
echo.
echo  !! Bu siyah pencereyi X ile KAPATMA, programdan ESC ile cik !!
echo.
python main.py --windowed --no-record
echo.
pause
