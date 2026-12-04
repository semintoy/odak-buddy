"""Ekip arkadaslarina verilecek paylasim paketini olusturur.

Kullanim (proje klasorunde):  python paylasim_paketi.py
Cikti: Masaustu/Odak_Buddy_Paylasim/  ve  Masaustu/Odak_Buddy_Paylasim.zip

Pakete GIREN veri: veri_seti_olculer/ (FOTOGRAFSIZ olcumler + etiketler, Excel ve CSV).
Pakete GIRMEYENLER: fotografli veri seti (logs*, katilimci yuz fotograflari: kisisel veri ve buyuk),
egitim/veri/*.npy ara dosyalari (yeniden uretilebilir), __pycache__.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DESKTOP = Path.home() / "Desktop"
OUT = DESKTOP / "Odak_Buddy_Paylasim"

KOD = ["main.py", "model_karar.py", "panel.py", "collect.py", "config.py", "camera.py", "focus_detector.py", "phone_detector.py",
       "overlay.py", "faces.py", "state_classifier.py", "data_logger.py", "veri_yonet.py", "kare_incele.py",
       "paylasim_paketi.py", "veri_seti_disa_aktar.py", "requirements.txt", "requirements_egitim.txt", "README.md", "PROJE_NOTLARI.md",
       "CLAUDE.md", "0_KURULUM.bat", "1_DENEME_BASLAT.bat", "2_KAYIT_BASLAT.bat", "3_VERI_DUZENLE.bat", "4_MODEL_EGIT.bat",
       "5_KARE_INCELE.bat", "6_CANLI_DENE.bat"]
BELGELER = ["Odak_Buddy_Proje_Raporu.docx", "Odak_Buddy_Hocaya_Anlatim_Rehberi.docx",
            "Odak_Buddy_Kullanim_ve_Kayit_Kilavuzu.docx", "Odak_Buddy_Malzeme_Listesi.docx"]
MODELLER = ["models/face_landmarker.task", "models/yolo11n.onnx"]

BENI_OKU = """ODAK BUDDY - BENI OKU
=====================

Bu klasor, Odak Buddy projesinin ekip arkadaslarina verilen kopyasidir.
Icinde: program kodlari, hazir modeller, egitilmis modeller, rapor ve kilavuzlar.
VERI SETI: veri_seti_olculer/ klasorunde FOTOGRAFSIZ hali var:
  odak_buddy_veri_seti.xlsx -> Excel'de acin (sayfalar: veri, sutunlar, ozet, bilgi)
  odak_buddy_veri_seti.csv  -> kodla kullanmak icin (ayni veri)
  16 kisi, ~16.600 satir (saniyede 5 olcum), her satirda olcumler + GERCEK etiket.
  Bununla model egitmek:  python egitim/egit_csv.py   (dogrulama ~%89, en iyi modelle ayni seviye)
  Fotograflar ve yuz noktalari kisisel veri oldugu icin KONULMADI; gerekirse proje sahibinden istenir.
  Sabit test kisileri (test_kisisi = 1) egitimde kullanilmamali.

ONCE OKUNACAKLAR (belgeler klasoru)
-----------------------------------
  Odak_Buddy_Hocaya_Anlatim_Rehberi.docx   -> projeyi anlamak ve sunum icin (en once bunu oku)
  Odak_Buddy_Proje_Raporu.docx             -> teknik rapor (sonuclar, yontemler, kaynaklar)
  Odak_Buddy_Kullanim_ve_Kayit_Kilavuzu.docx -> programi kullanma adimlari
  Odak_Buddy_Malzeme_Listesi.docx          -> donanim listesi

KURULUM (Windows, bir kere)
---------------------------
  1. Python yoksa: python.org -> Python 3.14 indir. Kurulumda "Add python.exe to PATH" kutusunu ISARETLE.
     (Projede Python 3.14.8 kullanildi; baska surumde mediapipe kurulmayabilir.)
  2. Bu klasorde  0_KURULUM.bat  dosyasina cift tikla. Gerekli kutuphaneler kurulur.
     - Sadece programi calistirmak icin "H" de (hafif kurulum).
     - Modelleri yeniden egitecekseniz "E" de (PyTorch vb., ~1 GB).
  3. Denemek icin  1_DENEME_BASLAT.bat  dosyasina cift tikla (laptop kamerasi kullanilir).

KULLANIM (ozet)
---------------
  1_DENEME_BASLAT.bat  : deneme kaydi (K00), veri setine karismaz
  2_KAYIT_BASLAT.bat   : gercek kayit (katilimci kodu sorar: K019, K020 ...)
  3_VERI_DUZENLE.bat   : kayitlari listele / sil / duzelt
  4_MODEL_EGIT.bat     : modelleri yeniden egit (veri seti gerekir, egitim kurulumu gerekir)
  5_KARE_INCELE.bat    : bir kaydin fotograflarini tek tek gez, hatalilari sil
  6_CANLI_DENE.bat     : programin kendi karariyla canli deneme (kayit yok)
  Modeller/            : her model (A, B, C, D, C2sn) ayri klasorde: DENE_*.bat ile o modelle canli
                         deneme, EGIT.bat, model raporu (Word). Ayrinti: Modeller/BENI_OKU.txt
  Etiket paneli tuslari: .1. odakli  .2. dikkat daginik  .3. asagi/telefon  .4. ekranda yok
                         .9. son bolumu sil   ESC bitir (G gercek / D deneme / S sil)
  Ayrintilar: Kullanim ve Kayit Kilavuzu.

ONEMLI
------
  - Program calisirken siyah pencereyi X ile KAPATMAYIN; ESC (ya da q) ile cikin. Aksi halde
    laptop kamerasi kilitlenebilir (cozum: Aygit Yoneticisi'nden kamerayi kaldirip yeniden baslatmak).
  - Katilimci kodlari 3 haneli ve herkese farkli olmali. Ekipte AYNI KODU iki kisi kullanmasin:
    kod araligini aranizda paylasin (or. biri K019-K030, digeri K031-K040).
  - Kayitlar logs/ klasorune yazilir; ekipte toplanan kayitlar proje sahibine klasor olarak verilir
    (logs/session_..._K0XX klasorlerini kopyalamak yeterli).

RASPBERRY PI 5
--------------
  sudo apt install -y python3-picamera2
  python3 -m venv --system-site-packages venv && source venv/bin/activate
  pip install -r requirements.txt
  python main.py --panel --kisi K00 --windowed
  Pi'ye bir kamera (USB webcam ya da Pi kamera modulu) baglanmali.
"""

REQ_CALISTIR = """# Programi CALISTIRMAK icin (kayit, panel, kare inceleme, egitilmis B/C modelleri)
mediapipe          # yuz landmark'lari (projede 1.2.3)
opencv-python      # goruntu isleme + YOLO ve CNN'i ONNX ile calistirma
numpy
pynput             # etiket panelinde tuslari her pencerede dinlemek icin
scikit-learn       # model B / C (SVM, Random Forest)
joblib
# Raspberry Pi'de picamera2 pip ile degil apt ile kurulur:
#   sudo apt install -y python3-picamera2
"""

REQ_EGITIM = """# Modelleri yeniden EGITMEK, rapor/rehber uretmek icin (calistirma paketlerine ek olarak)
-r requirements.txt
torch              # CNN (model D) egitimi
torchvision        # MobileNetV3 + ImageNet agirliklari
onnx               # modelleri ONNX'e aktarma
onnxruntime
matplotlib         # grafikler
python-docx        # rapor / kilavuz / rehber uretimi
ultralytics        # (istege bagli) YOLO'yu yeniden ONNX'e aktarmak icin
"""


def copy(rel, dst_root):
    src = ROOT / rel
    if not src.exists():
        print(f"  (yok, atlandi) {rel}")
        return
    dst = dst_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"), dirs_exist_ok=True)
    else:
        shutil.copy2(src, dst)


def main():
    # gereksinim dosyalari projede de guncel olsun
    (ROOT / "requirements.txt").write_text(REQ_CALISTIR, encoding="utf-8")
    (ROOT / "requirements_egitim.txt").write_text(REQ_EGITIM, encoding="utf-8")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    for f in KOD + MODELLER:
        copy(f, OUT)
    for f in BELGELER:
        src = ROOT / f
        if src.exists():
            (OUT / "belgeler").mkdir(exist_ok=True)
            shutil.copy2(src, OUT / "belgeler" / f)
    # egitim: kodlar, egitilmis modeller, sonuclar, sabit test kisileri
    for f in sorted((ROOT / "egitim").glob("*.py")):
        copy(f"egitim/{f.name}", OUT)
    for f in ["egitim/veri/test_kisileri.json", "egitim/veri/ozet.json", "egitim/sonuclar"]:
        copy(f, OUT)
    for m in ["model_B.joblib", "model_BK.joblib", "model_C.joblib", "model_CK.joblib"]:
        copy(f"egitim/modeller/{m}", OUT)
    # CNN yalnizca gercek egitim tamamlandiysa (kucuk deneme modeli paylasilmasin)
    mD = ROOT / "egitim/sonuclar/metrikler_D.json"
    if mD.exists() and json.loads(mD.read_text(encoding="utf-8")).get("cv", {}).get("n", 0) > 1000:
        copy("egitim/modeller/model_D.onnx", OUT)
    else:
        print("  model_D.onnx eklenmedi (CNN egitimi henuz tamamlanmadi)")
    copy("claude_devam", OUT)
    copy("egitim/deneyler", OUT)   # zaman penceresi ve gecikme deneyleri
    copy("Modeller", OUT)          # her model ayri klasorde: canli deneme, egitim, rapor, model dosyasi
    # FOTOGRAFSIZ olcum veri seti (Excel + CSV): yuz icermez, paylasilabilir
    subprocess.run([sys.executable, str(ROOT / "veri_seti_disa_aktar.py")], check=True)
    copy("veri_seti_olculer", OUT)
    (OUT / "BENI_OKU.txt").write_text(BENI_OKU, encoding="utf-8-sig")

    zip_path = shutil.make_archive(str(DESKTOP / "Odak_Buddy_Paylasim"), "zip", OUT.parent, OUT.name)
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"klasor: {OUT}  ({size / 1e6:.0f} MB)")
    print(f"zip   : {zip_path}  ({Path(zip_path).stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
