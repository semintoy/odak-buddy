@echo off
cd /d "%~dp0"
title Odak Buddy - KURULUM
echo ==============================================================
echo    ODAK BUDDY - KURULUM (bir kere yapilir)
echo ==============================================================
python --version || goto pythonyok
echo.
echo [1/2] Programi calistirmak icin gerekenler kuruluyor...
python -m pip install -r requirements.txt || goto hata
echo.
choice /c EH /m "Modelleri yeniden EGITMEK de istiyor musun? (PyTorch vb., ~1 GB indirir) E/H"
if errorlevel 2 goto bitti
echo [2/2] Egitim icin gerekenler kuruluyor...
python -m pip install -r requirements_egitim.txt || goto hata
:bitti
echo.
echo ==============================================================
echo  KURULUM TAMAM. Denemek icin: 1_DENEME_BASLAT.bat
echo ==============================================================
pause
exit /b
:pythonyok
echo.
echo  !! Python bulunamadi. python.org adresinden Python 3.14 kur,
echo     kurulumda "Add python.exe to PATH" kutusunu ISARETLE, sonra bunu tekrar calistir.
pause
exit /b
:hata
echo.
echo  !! Kurulumda hata olustu. Yukaridaki mesaji ekibe / Claude'a gonder.
pause
