"""Claude'a verilecek devam paketini gunceller: tum kaynak kodlari tek dosyada toplar.

Kullanim (proje klasorunde):  python claude_devam/paketi_guncelle.py
Cikti: claude_devam/01_KAYNAK_KODLAR.md
"""
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "01_KAYNAK_KODLAR.md"
FILES = [
    "config.py", "main.py", "panel.py", "collect.py", "focus_detector.py", "phone_detector.py",
    "overlay.py", "state_classifier.py", "model_karar.py",
    "data_logger.py", "veri_yonet.py", "camera.py", "faces.py",
    "egitim/ozellikler.py", "egitim/veri_hazirla.py", "egitim/egit_klasik.py", "egitim/egit_cnn.py",
    "egitim/hiz_olc.py", "egitim/sonuc_raporu.py", "egitim/adim_adim_gorsel.py", "egitim/egit_csv.py",
    "egitim/bolme.py", "egitim/deneyler/zamansal_deney.py", "egitim/deneyler/gecikme_deneyi.py",
    "veri_seti_disa_aktar.py", "paylasim_paketi.py", "egitim/egit_zaman.py",
    "Modeller/B_Klasik_Goruntu_Isleme/canli.py", "Modeller/C_MediaPipe_RF/canli.py", "Modeller/D_CNN/canli.py",
    "Modeller/C2sn_Zaman_Penceresi/canli.py", "Modeller/BENI_OKU.txt", "claude_devam/model_klasorleri.py", "6_CANLI_DENE.bat",
    "kare_incele.py", "5_KARE_INCELE.bat",
    "1_DENEME_BASLAT.bat", "2_KAYIT_BASLAT.bat", "3_VERI_DUZENLE.bat", "4_MODEL_EGIT.bat",
    "requirements.txt", "README.md", "PROJE_NOTLARI.md",
    "claude_devam/kilavuz_olustur.py", "claude_devam/rapor_olustur.py",
    "claude_devam/rapor_gorselleri.py", "claude_devam/paketi_guncelle.py",
]
LANG = {".py": "python", ".bat": "bat", ".md": "markdown", ".txt": "text"}

parts = [
    "# Odak Buddy: tum kaynak kodlar\n",
    f"*Olusturulma: {datetime.now():%Y-%m-%d %H:%M}. Bu dosya `paketi_guncelle.py` ile uretilir.*\n",
    "Proje klasoru: `" + str(ROOT) + "`. "
    "Ayrica `models/face_landmarker.task` (MediaPipe modeli, ikili dosya) vardir.\n",
    "## Klasor yapisi\n",
    "```",
    "buddy_proje_mediapipe/",
    *[f"  {f}" for f in FILES],
    "  models/face_landmarker.task",
    "  Odak_Buddy_Kullanim_ve_Kayit_Kilavuzu.docx   (kilavuz_olustur.py uretir)",
    "  logs/          asil veri seti (gercek katilimcilar)",
    "  logs_deneme/   deneme kayitlari (K00 / --deneme)",
    "  logs_silinen/  silinenler (geri alinabilir)",
    "```\n",
]
for name in FILES:
    path = ROOT / name
    if not path.exists():
        continue
    text = path.read_text(encoding="utf-8", errors="replace")
    fence = "````" if "```" in text else "```"
    parts += [f"## `{name}`\n", f"{fence}{LANG.get(path.suffix, '')}", text.rstrip(), fence, ""]
OUT.write_text("\n".join(parts), encoding="utf-8")
print(f"yazildi: {OUT}  ({OUT.stat().st_size // 1024} KB, {len(FILES)} dosya)")
