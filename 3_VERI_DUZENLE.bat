@echo off
cd /d "%~dp0"
title Odak Buddy - VERI LISTELE / SIL / DUZELT
python veri_yonet.py liste
python veri_yonet.py liste --deneme
python veri_yonet.py liste --bekleyen
echo.
echo ==============================================================
echo  KOMUTLAR (asagiya yazip Enter'a bas; K001 yerine kendi kodun):
echo.
echo   python veri_yonet.py goster K001              bolumleri gor
echo   python veri_yonet.py gorev-sil K001 4         4. bolumu sil
echo   python veri_yonet.py gorev-geri K001 4        silinen bolumu geri al
echo   python veri_yonet.py etiket-degistir K001 3 1 3. bolumun etiketi 1 olsun
echo   python veri_yonet.py sil K001                 tum oturumu sil
echo   python veri_yonet.py geri-al K001             silinen oturumu geri al
echo   python veri_yonet.py liste --silinen         silinenleri gor
echo   python veri_yonet.py tasi K001 --asil         denemedeki/bekleyen kaydi gercek veri setine al
echo   python veri_yonet.py tasi K001 --deneme       gercek veri setindeki kaydi denemeye al
echo   python veri_yonet.py kod-degistir ^<oturum^> K002 --asil   deneme kaydini K002 olarak gercek veri setine al
echo.
echo  Etiketler: 1 ODAKLI  2 DIKKAT_DAGINIK  3 DIKKAT_DAGINIK_ASAGI  4 KISI_YOK
echo  Hicbir sey kalici silinmez (logs_silinen klasorune tasinir).
echo  Bitince bu pencereyi X ile kapatabilirsin.
echo ==============================================================
cmd /k
