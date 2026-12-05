#!/bin/bash
# Odak Buddy'yi Raspberry Pi'de robot modunda baslatir: tam ekranda yalnizca yuz ifadesi.
# 30 sn kalibrasyonla baslar (ekrani ve klavyeyi gozlerinle tara). Cikis: q ya da ESC.
cd "$(dirname "$0")/.."
.venv/bin/python main.py --robot 2>&1 | tee pi/son_calisma.log
