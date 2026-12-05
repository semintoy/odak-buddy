#!/bin/bash
# Odak Buddy - Raspberry Pi 5 kurulumu (bir kere calistirilir, internet gerekir, ~10 dk)
#   Terminalde:  bash ~/odak_buddy/pi/PI_KURULUM.sh
# Ne yapar?
#   1) Pi kamerasi kutuphanesini (picamera2) apt ile kurar
#   2) Proje klasorunde bir Python ortami (.venv) acar ve gereken kutuphaneleri kurar
#   3) Pi acilinca Odak Buddy'nin kendiliginden baslamasini ayarlar
set -e
cd "$(dirname "$0")/.."
KLASOR="$(pwd)"
echo "== Odak Buddy klasoru: $KLASOR"

echo "== 1/3 Pi kamerasi kutuphanesi"
sudo apt update
sudo apt install -y python3-picamera2 python3-venv

echo "== 2/3 Python ortami ve kutuphaneler"
# --system-site-packages: apt ile kurulan picamera2 ortamin icinden de gorunsun
python3 -m venv --system-site-packages .venv
.venv/bin/pip install --upgrade pip
if ! .venv/bin/pip install -r pi/requirements_pi.txt; then
    echo
    echo "!! Kutuphaneler kurulamadi. En sik sebep: MediaPipe bu Python surumunu desteklemiyor."
    echo "   Python surumu: $(python3 --version)"
    exit 1
fi

echo "== 3/3 Acilista otomatik baslatma"
chmod +x pi/PI_BASLAT.sh
mkdir -p ~/.config/autostart
sed "s|KLASOR|$KLASOR|g" pi/odak-buddy.desktop > ~/.config/autostart/odak-buddy.desktop

echo
echo "== Kontrol"
.venv/bin/python -c "import mediapipe, cv2, sklearn, joblib; from picamera2 import Picamera2; print('kutuphaneler tamam')"
echo
echo "KURULUM BITTI. Denemek icin:  bash $KLASOR/pi/PI_BASLAT.sh"
echo "Pi bir sonraki acilista Odak Buddy'yi kendisi baslatir (kapatmak: q ya da ESC)."
