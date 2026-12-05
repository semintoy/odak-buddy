"""Veri setinin FOTOGRAFSIZ (yalnizca sayisal olcumler + etiketler) halini disa aktarir.

Yuz fotografi ve yuz noktasi (landmark) icermez -> paylasmasi kolay, kisisel veri riski dusuk.
Bu olcumlerle egitilen model, landmark'li C modeli kadar basarili (dogrulama %89,4 / %89,1).

Kullanim (proje klasorunde):  python veri_seti_disa_aktar.py
Cikti: veri_seti_olculer/odak_buddy_veri_seti.xlsx  (Excel: veri, sutunlar, ozet, bilgi sayfalari)
       veri_seti_olculer/odak_buddy_veri_seti.csv   (kod icin: UTF-8, virgulle ayrilmis, ondalik nokta)
"""
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "veri_seti_olculer"
LOGS = ROOT / "logs"

SUTUNLAR = [  # (csv adi, aciklama, sayi mi)
    ("kisi", "Katilimci kodu (isim yok)", False),
    ("oturum", "Kayit oturumu klasoru", False),
    ("bolum", "Etiket bolumu numarasi (her etiket degisikligi yeni bolum)", True),
    ("zaman_sn", "Oturum basindan itibaren saniye", True),
    ("etiket_no", "GERCEK ETIKET (insan girdi): 1 ODAKLI, 2 DIKKAT_DAGINIK, 3 DIKKAT_DAGINIK_ASAGI, 4 KISI_YOK", True),
    ("etiket", "Gercek etiketin adi", False),
    ("ana_etiket", "3 sinifli karsiligi: ODAKLI / DIKKAT_DAGINIK / KISI_YOK", False),
    ("kural_tahmini", "Kural tabanli programin o anki karari (karsilastirma icin, etiket DEGIL)", False),
    ("test_kisisi", "1 = sabit test setindeki kisi (egitimde kullanmayin)", True),
    ("yuz_var", "1 = MediaPipe yuzu buldu", True),
    ("bakis_yaw", "Bakis yatay acisi (bas + goz), derece. + : kisinin soluna", True),
    ("bakis_pitch", "Bakis dikey acisi (bas + goz), derece. + : asagi", True),
    ("goz_yaw", "Gozun bas icindeki yatay acisi (iristen), derece", True),
    ("goz_pitch", "Gozun bas icindeki dikey acisi, derece", True),
    ("bas_yaw", "Bas yatay acisi, derece", True),
    ("bas_pitch", "Bas dikey acisi, derece (+ asagi)", True),
    ("bas_roll", "Bas yana yatma acisi, derece", True),
    ("goz_kirpma_sag", "Goz kirpma skoru 0-1 (MediaPipe blendshape)", True),
    ("goz_kirpma_sol", "Goz kirpma skoru 0-1", True),
    ("gozle_asagi", "Gozle asagi bakma skoru 0-1 (blendshape)", True),
    ("gozler_uzun_kapali", "1 = gozler 1,5 sn'den uzun kapali", True),
    ("telefon_guveni", "YOLO cep telefonu guveni 0-1 (yalniz katilimcinin yanindaki telefon)", True),
    ("katilimci_var", "1 = YOLO katilimciyi goruyor", True),
    ("arkada_kisi", "Arka planda gorulen diger kisi sayisi (karara katilmaz)", True),
    ("netlik", "Laplacian varyansi (bulaniklik olcusu; bos sahnede de dusuktur)", True),
]
KAYNAK = {"bolum": "gorev_no", "etiket_no": "elle_etiket_no", "etiket": "elle_etiket", "ana_etiket": "elle_ana_etiket",
          "kural_tahmini": "detay", "yuz_var": "face_present", "bakis_yaw": "gaze_yaw_deg", "bakis_pitch": "gaze_pitch_deg",
          "goz_yaw": "eye_yaw_deg", "goz_pitch": "eye_pitch_deg", "bas_yaw": "yaw_deg", "bas_pitch": "pitch_deg",
          "bas_roll": "roll_deg", "goz_kirpma_sag": "blink_left", "goz_kirpma_sol": "blink_right",
          "gozle_asagi": "look_down", "gozler_uzun_kapali": "eyes_closed_long", "telefon_guveni": "phone_conf",
          "katilimci_var": "person_count", "arkada_kisi": "other_persons", "netlik": "netlik"}
ANA = {"ODAKLI": "ODAKLI", "DIKKAT_DAGINIK": "DIKKAT_DAGINIK", "DIKKAT_DAGINIK_ASAGI": "DIKKAT_DAGINIK",
       "KISI_YOK": "KISI_YOK"}


def to_num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main():
    tp = ROOT / "egitim/veri/test_kisileri.json"
    test_people = set(json.loads(tp.read_text(encoding="utf-8"))["test_kisileri"]) if tp.exists() else set()
    rows = []
    for sess in sorted(LOGS.glob("session_*")):
        p = sess / "labels.csv"
        if not p.exists():
            continue
        src = [r for r in csv.DictReader(open(p, encoding="utf-8"))
               if r.get("gecerli", "1") == "1" and r.get("elle_etiket")]
        if not src:
            continue
        t0 = float(src[0]["timestamp"])
        for r in src:
            o = {"kisi": r["kisi"], "oturum": sess.name, "zaman_sn": round(float(r["timestamp"]) - t0, 2),
                 "test_kisisi": 1 if r["kisi"] in test_people else 0}
            for k, s in KAYNAK.items():
                o[k] = r.get(s, "")
            o["ana_etiket"] = o["ana_etiket"] or ANA.get(o["etiket"], "")
            o["katilimci_var"] = min(to_num(o["katilimci_var"]) or 0, 1)
            rows.append(o)
    if not rows:   # fotografli kayitlar bu bilgisayarda yok (or. GitHub / teslim kopyasi)
        if (OUT / "odak_buddy_veri_seti.csv").exists():
            print("logs/ bos: mevcut veri seti (veri_seti_olculer/) degistirilmeden kullaniliyor.")
            return
        raise SystemExit("logs/ klasorunde etiketli kayit yok ve hazir veri seti de bulunamadi.")
    OUT.mkdir(exist_ok=True)
    names = [c[0] for c in SUTUNLAR]
    numeric = {c[0] for c in SUTUNLAR if c[2]}

    with open(OUT / "odak_buddy_veri_seti.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=names)
        w.writeheader()
        w.writerows(rows)

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active
    ws.title = "veri"
    ws.append(names)
    for r in rows:
        ws.append([(to_num(r[n]) if n in numeric else r[n]) for n in names])
    head = PatternFill("solid", fgColor="1F4E79")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = head
    for i, n in enumerate(names, 1):
        ws.column_dimensions[get_column_letter(i)].width = max(10, len(n) + 2)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    s2 = wb.create_sheet("sutunlar")
    s2.append(["Sutun", "Anlami"])
    for n, d, _ in SUTUNLAR:
        s2.append([n, d])
    s2.column_dimensions["A"].width, s2.column_dimensions["B"].width = 20, 100
    for c in s2[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = head

    s3 = wb.create_sheet("ozet")
    labels = ["ODAKLI", "DIKKAT_DAGINIK", "DIKKAT_DAGINIK_ASAGI", "KISI_YOK"]
    per = defaultdict(Counter)
    for r in rows:
        per[r["kisi"]][r["etiket"]] += 1
    s3.append(["kisi", "test_kisisi"] + labels + ["toplam", "sure_dk (yaklasik)"])
    for k in sorted(per):
        tot = sum(per[k].values())
        s3.append([k, 1 if k in test_people else 0] + [per[k][l] for l in labels] + [tot, round(tot / 5 / 60, 1)])
    allc = Counter(r["etiket"] for r in rows)
    s3.append(["TOPLAM", ""] + [allc[l] for l in labels] + [len(rows), round(len(rows) / 5 / 60, 1)])
    for c in s3[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = head
    for c in s3[s3.max_row]:
        c.font = Font(bold=True)

    s4 = wb.create_sheet("bilgi")
    for line in [
        "Odak Buddy - etiketli olcum veri seti (FOTOGRAFSIZ)",
        f"Olusturulma: {datetime.now():%Y-%m-%d %H:%M}",
        f"Satir: {len(rows)} (saniyede 5 olcum), kisi: {len(per)}",
        "Her satir bir andaki olcumler + o anki GERCEK etiket (kisinin etiket panelinden girdigi).",
        "Fotograf ve 478 yuz noktasi bu dosyada YOK (kisisel veri). Yalnizca sayilar ve kisi kodlari.",
        f"Sabit test kisileri: {', '.join(sorted(test_people)) or '-'} (test_kisisi = 1). Model gelistirirken bunlari kullanmayin.",
        "Kisi bazinda bolun: ayni kisinin satirlari ya egitimde ya testte olmali (ardisik satirlar neredeyse aynidir).",
        "Bu olcumlerle Random Forest: dogrulama ~%89 dogruluk (landmark'li C modeliyle ayni).",
        "Kodla kullanmak icin ayni verinin CSV hali: odak_buddy_veri_seti.csv (UTF-8, virgul ayirici, ondalik nokta).",
        "Ornek egitim: python egitim/egit_zaman.py (canli sistemdeki C2sn modeli)",
    ]:
        s4.append([line])
    s4.column_dimensions["A"].width = 120
    wb.save(OUT / "odak_buddy_veri_seti.xlsx")
    print(f"{len(rows)} satir, {len(per)} kisi -> {OUT}")
    for f in OUT.iterdir():
        print(f"  {f.name}: {f.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
