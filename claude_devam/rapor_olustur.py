"""Odak Buddy PROJE RAPORU (.docx) uretir (Bilgisayarli Goru dersi).

Kullanim (proje klasorunde):
    python claude_devam/rapor_gorselleri.py   # sekilleri yeniden uretmek icin (istege bagli)
    python claude_devam/rapor_olustur.py
Word'de rapor aciksa once kapat.
"""
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT = sys.argv[1] if len(sys.argv) > 1 else str(
    Path(__file__).resolve().parent.parent / "Odak_Buddy_Proje_Raporu.docx")
ACCENT = RGBColor(0x1F, 0x4E, 0x79)
FONT = "Calibri"

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, side, Cm(2.2))

st = doc.styles
st["Normal"].font.name = FONT
st["Normal"].font.size = Pt(11)
st["Normal"].paragraph_format.space_after = Pt(6)
st["Normal"].paragraph_format.line_spacing = 1.15
for name, size in (("Title", 26), ("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)):
    s = st[name]
    s.font.name = FONT
    s.font.size = Pt(size)
    s.font.bold = True
    s.font.color.rgb = ACCENT
    rf = s.element.get_or_add_rPr().find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        s.element.get_or_add_rPr().append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs"):
        rf.set(qn(a), FONT)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rf.get(qn(a)) is not None:
            del rf.attrib[qn(a)]
    pf = s.paragraph_format
    pf.space_before = Pt(18 if name == "Heading 1" else 12)
    pf.space_after = Pt(6)
    pf.keep_with_next = True


def shade(el, color):
    tcPr = el.get_or_add_tcPr() if hasattr(el, "get_or_add_tcPr") else el.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def rich(p, text):
    """**kalin** ve `kod` isaretlerini destekler."""
    import re
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**"):
            p.add_run(part[2:-2]).bold = True
        elif part.startswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(0x8B, 0x1A, 0x1A)
        else:
            p.add_run(part)
    return p


def H(text, level=1):
    doc.add_heading(text, level)


def P(text):
    return rich(doc.add_paragraph(), text)


def B(items, style="List Bullet"):
    for it in items:
        p = doc.add_paragraph(style=style)
        p.paragraph_format.space_after = Pt(3)
        rich(p, it)


def _new_num():
    """List Number icin 1'den yeniden baslayan yeni bir numaralandirma."""
    numbering = doc.part.numbering_part.numbering_definitions._numbering
    style_num = doc.styles["List Number"].element.pPr.numPr.numId.val
    abs_id = numbering.num_having_numId(style_num).abstractNumId.val
    num = numbering.add_num(abs_id)
    ov = OxmlElement("w:lvlOverride")
    ov.set(qn("w:ilvl"), "0")
    so = OxmlElement("w:startOverride")
    so.set(qn("w:val"), "1")
    ov.append(so)
    num.append(ov)
    return num.numId


def N(items):
    num_id = _new_num()
    for it in items:
        p = doc.add_paragraph(style="List Number")
        p.paragraph_format.space_after = Pt(3)
        numPr = p._p.get_or_add_pPr().get_or_add_numPr()
        numPr.get_or_add_ilvl().val = 0
        numPr.get_or_add_numId().val = num_id
        rich(p, it)


def CODE(lines):
    for i, line in enumerate(lines):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_after = Pt(0) if i < len(lines) - 1 else Pt(8)
        pf.space_before = Pt(4) if i == 0 else Pt(0)
        pf.left_indent = Cm(0.4)
        shade(p._p, "F2F2F2")
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"
        r.font.size = Pt(10)


def NOTE(text, color="FFF4CE"):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]
    shade(c._tc, color)
    c.width = Cm(16.6)
    rich(c.paragraphs[0], text)
    c.paragraphs[0].paragraph_format.space_after = Pt(2)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def T(header, rows, widths):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        shade(c._tc, "1F4E79")
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.font.size = Pt(10)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            p = cells[i].paragraphs[0]
            rich(p, str(v))
            for r in p.runs:
                r.font.size = Pt(10)
            if ri % 2 == 1:
                shade(cells[i]._tc, "EEF3F8")
    t.autofit = False
    grid = t._tbl.tblGrid
    for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[i] * 567)))
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        trPr.append(cs)
    hdr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    hdr.append(th)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


from docx.shared import Cm as _Cm
GORSEL = Path(__file__).resolve().parent / "rapor_gorseller"
_fig = [0]
_tab = [0]


def PAGEBREAK():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def IMG(name, width_cm, caption):
    path = GORSEL / name
    if not path.exists():
        P(f"[Şekil eksik: {name}. `python claude_devam/rapor_gorselleri.py` çalıştırın.]")
        return
    doc.add_picture(str(path), width=_Cm(width_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    _fig[0] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"Şekil {_fig[0]}. {caption}")
    r.italic = True
    r.font.size = Pt(9.5)


def IMG2(path, width_cm, caption):
    """Rapor_gorseller disindaki bir dosyadan sekil."""
    path = Path(path)
    if not path.exists():
        P(f"[Şekil eksik: {path.name}]")
        return
    doc.add_picture(str(path), width=_Cm(width_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    _fig[0] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"Şekil {_fig[0]}. {caption}")
    r.italic = True
    r.font.size = Pt(9.5)


# ---- egitim sonuclari (egitim/sonuclar/*.json) ----
import json as _json
ROOT_DIR = Path(__file__).resolve().parent.parent
MODEL_NAMES = {"A": "A. Kurallar", "B": "B. Klasik GI + SVM", "BK": "B+K (kalibrasyonlu)",
               "C": "C. MediaPipe + RF", "CK": "C+K (kalibrasyonlu)", "D": "D. CNN (MobileNetV3)"}
CLS = ["ODAKLI", "DIKKAT_DAGINIK", "DIKKAT_DAGINIK_ASAGI", "KISI_YOK"]
results = {}
for _k in MODEL_NAMES:
    _p = ROOT_DIR / "egitim" / "sonuclar" / f"metrikler_{_k}.json"
    if _p.exists():
        _d = _json.loads(_p.read_text(encoding="utf-8"))
        if "cv" in _d and _d["cv"].get("n", 0) > 1000:   # tamamlanmamis (deneme) egitimleri gosterme
            results[_k] = _d
_tp = ROOT_DIR / "egitim" / "veri" / "test_kisileri.json"
TEST_PEOPLE = _json.loads(_tp.read_text(encoding="utf-8"))["test_kisileri"] if _tp.exists() else []
_oz = ROOT_DIR / "egitim" / "veri" / "ozet.json"
_ozd = _json.loads(_oz.read_text(encoding="utf-8")) if _oz.exists() else {}
ds_counts, ds_n, ds_people = _ozd.get("etiketler", {}), _ozd.get("n", 0), _ozd.get("kisiler", [])
yolo_ms_onnx, yolo_ms_ul = 71, 225
_hp = ROOT_DIR / "egitim" / "sonuclar" / "hiz.json"
hiz = _json.loads(_hp.read_text(encoding="utf-8")) if _hp.exists() else {}


def e2e_ms(k):
    if not hiz:
        return None
    mp = hiz.get("mediapipe_ms", 0)
    b = mp + hiz.get("B_oznitelik_ms", 0) + hiz.get("B_tahmin_ms", 0)
    c = mp + hiz.get("C_oznitelik_ms", 0) + hiz.get("C_tahmin_ms", 0)
    return {"A": mp, "B": b, "BK": b, "C": c, "CK": c, "D": hiz.get("D_onnx_opencv_ms")}[k]


def CAP(text):
    _tab[0] += 1
    p = doc.add_paragraph()
    r = p.add_run(f"Tablo {_tab[0]}. {text}")
    r.bold = True
    r.font.size = Pt(9.5)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(2)


def FORMUL(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.font.name = "Cambria Math"
    r.font.size = Pt(11.5)
    r.italic = True


# ================================================================ KAPAK
for _ in range(5):
    doc.add_paragraph()
p = doc.add_paragraph(style="Title")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run("Odak Buddy")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Göz ve Baş Takibiyle Çalışma Odağı Tespiti ve\nEtiketli Görüntü Veri Seti Oluşturma")
r.font.size = Pt(16)
r.bold = True
r.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("MediaPipe Face Landmarker + YOLO11 · Raspberry Pi 5")
r.font.size = Pt(12)
for _ in range(4):
    doc.add_paragraph()
for line in ("Bilgisayarlı Görü Dersi — Proje Raporu", "[Ders kodu / dönem]", "[Ekip üyeleri]",
             "[Danışman]", "Aralık 2026"):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(line)
    r.font.size = Pt(12)
PAGEBREAK()

# ================================================================ OZET
H("Özet")
P("Bu projede, masada bilgisayarla çalışan bir kişinin **odak durumunu** tek bir kameradan gerçek zamanlı "
  "olarak tespit eden ve bu sırada **etiketli bir görüntü veri seti** oluşturan bir sistem geliştirilmiştir. "
  "Sistem; Google MediaPipe Face Landmarker ile yüzde 478 adet 3B nokta (iris noktaları dahil), 52 yüz ifadesi "
  "katsayısı (blendshape) ve 4×4 baş dönüşüm matrisini çıkarır; iris konumundan gözün bakış açısını, dönüşüm "
  "matrisinden baş açısını hesaplar ve ikisini toplayarak kişinin **nereye baktığını** bulur. Buna ek olarak "
  "Ultralytics **YOLO11n** nesne tespit ağı ile görüntüde **cep telefonu** ve **kişi** aranır. Kişiye özel "
  "30 saniyelik bir kalibrasyonla \"ekran + klavye\" bölgesi öğrenilir ve her an dört "
  "etiketten birine karar verilir: **1 ODAKLI, 2 DIKKAT_DAGINIK, 3 DIKKAT_DAGINIK_ASAGI (telefon/uyuklama), 4 KISI_YOK**. "
  "Sonuç ekranda bir yüz ifadesiyle (gülen / kızgın / şaşkın) gösterilir. Veri toplama için, kişinin durumu "
  "nokta–rakam–nokta tuş kombinasyonlarıyla (.1. .2. .3. .4.) kendisinin etiketlediği bir **etiket paneli** "
  "tasarlanmıştır. Her kayıt satırında ham kare, landmark dizisi, YOLO kutuları ve 30'dan fazla ölçüm saklanır. "
  "Toplanan 19 kişilik veriyle (%20 kişi ayrı test seti) öğrenen modeller eğitilmiş ve kural tabanlı sistemle kişi bazında "
  "çapraz doğrulamayla karşılaştırılmıştır: **klasik görüntü işleme** öznitelikleri (CLAHE, solvePnP, EAR, Otsu + morfoloji ile göz bebeği, "
  "HOG, LBP) + SVM; MediaPipe öznitelikleri + Random Forest; ve ham kareden öğrenen bir CNN (MobileNetV3). "
  "En iyi sonucu, 13 ölçümün son 2 saniyesine bakan Random Forest (C2sn) vermiştir (kişi bazında doğrulama "
  "%93,1, test %99,4); canlı sistemde ekrandaki yüzü bu model belirler. Bağımsız doğrulama testleri "
  "(etiket karıştırma, iç içe çapraz doğrulama, kişi bazında Wilcoxon) veri sızıntısı olmadığını ve sonucun "
  "şişirilmediğini göstermiştir; canlı kullanıma benzer koşullarda yeni bir kişide beklenen doğruluk ~%92'dir. "
  "Hedef donanım Raspberry Pi 5 (4 GB) olduğundan YOLO ve CNN ONNX biçimine aktarılıp PyTorch'suz, OpenCV DNN ile "
  "çalıştırılmaktadır.")
P("**Anahtar kelimeler:** bakış tahmini, yüz landmark tespiti, iris takibi, baş pozu, nesne tespiti, YOLO, "
  "MediaPipe, dikkat takibi, veri seti oluşturma, Raspberry Pi.")
PAGEBREAK()

H("İçindekiler")
N(["Giriş ve amaç", "Sistem tasarımı (donanım, yazılım, mimari)", "Görüntü işleme hattı",
   "Kişiye özel kalibrasyon", "Karar kuralları ve yumuşatma", "Veri toplama metodolojisi",
   "Veri seti formatı", "Öğrenen modeller (B, B+K, C, C+K, D) ve değerlendirme",
   "Raspberry Pi 5 (4 GB) için uyarlama", "Bulgular", "Geliştirme sürecinde karşılaşılan sorunlar", "Sınırlılıklar",
   "Etik ve kişisel veriler", "Sonuç ve gelecek çalışmalar", "Kaynaklar", "Ekler"])
PAGEBREAK()

# ================================================================ 1
H("1. Giriş ve amaç")
P("Çevrim içi ders, uzaktan çalışma ve bireysel çalışma ortamlarında kişinin dikkatinin ne zaman dağıldığını "
  "nesnel olarak ölçmek; hem kullanıcıya anlık geri bildirim vermek hem de dikkat araştırmaları için veri "
  "üretmek açısından değerlidir. Bu projenin amaçları şunlardır:")
N([
    "Tek bir RGB kameradan, ek sensör kullanmadan kişinin **ekrana mı, başka yere mi, aşağıya mı** baktığını ya da "
    "**hiç orada olmadığını** gerçek zamanlı tespit etmek.",
    "Sonucu kullanıcıya basit bir görsel geri bildirimle (yüz ifadesi) göstermek.",
    "10–15 katılımcıdan **yüksek doğrulukta elle etiketlenmiş** bir görüntü + landmark veri seti toplamak.",
    "Bu veriyle öğrenen bir model eğitip kural tabanlı sistemle karşılaştırmak.",
    "Sistemi düşük maliyetli gömülü bir platformda (**Raspberry Pi 5**) çalıştırmak.",
])
CAP("Sistemin tanıdığı durumlar ve ekrandaki geri bildirim")
T(["No / tuş", "Etiket", "Tanım", "Ekrandaki yüz", "ana_etiket (3 sınıf)"], [
    ["1 (.1.)", "ODAKLI", "Ekrana veya klavyeye bakıyor", "Gülen (yeşil)", "ODAKLI"],
    ["2 (.2.)", "DIKKAT_DAGINIK", "Sağa, sola, yukarı veya başka yere bakıyor; yüzü dönük", "Kızgın (kırmızı)", "DIKKAT_DAGINIK"],
    ["3 (.3.)", "DIKKAT_DAGINIK_ASAGI", "Aşağı bakıyor: telefon, uyuklama (gözler uzun süre kapalı)", "Kızgın (kırmızı)", "DIKKAT_DAGINIK"],
    ["4 (.4.)", "KISI_YOK", "Kişi kamerada yok (2 sn'den uzun)", "Şaşkın (sarı)", "KISI_YOK"],
], [1.8, 3.6, 5.6, 2.6, 3.0])

# ================================================================ 2
H("2. Sistem tasarımı")
H("2.1 Donanım", 2)
T(["Bileşen", "Kullanım"], [
    ["Raspberry Pi 5", "Hedef platform (sistem henüz Pi üzerinde test edilmedi; bkz. bölüm 9)"],
    ["Raspberry Pi kamera modülü", "Hedef kamera; Picamera2 kütüphanesiyle"],
    ["Ekran", "Yüz ifadesi geri bildirimi"],
    ["Geliştirme bilgisayarı", "HP ZBook 15 G4, Intel Core i7-7700HQ (4 çekirdek / 8 iş parçacığı, 2.8 GHz), Windows 10; dahili HP HD Camera"],
], [5.0, 11.6])
P("Veri şimdilik geliştirme bilgisayarının dahili kamerasıyla toplanmaktadır. Pi kamerası daha sonra bu "
  "kameranın hemen üstüne yerleştirilecek, böylece kayıt ve kullanım koşulları (açı, uzaklık) aynı kalacaktır. "
  "Her oturum hangi cihazla çekildiğini kaydeder.")
H("2.2 Yazılım", 2)
CAP("Kullanılan yazılımlar ve sürümler")
T(["Yazılım", "Sürüm", "Görevi"], [
    ["Python", "3.14.8", "Programlama dili"],
    ["OpenCV (cv2)", "5.1.0", "Görüntü alma (DirectShow), çizim, pencere, JPEG kayıt"],
    ["MediaPipe Tasks", "1.2.3", "Face Landmarker: 478 nokta, iris, blendshape, dönüşüm matrisi"],
    ["Ultralytics", "8.4.226", "YOLO11n nesne tespiti (kişi, cep telefonu)"],
    ["PyTorch", "2.14.1 (CPU)", "YOLO çıkarımı"],
    ["NumPy", "2.5.3", "Sayısal işlemler, landmark dizileri"],
    ["pynput", "1.8.2", "Etiket panelinde tuşları her pencerede dinleme"],
    ["scikit-learn", "—", "Model B (PCA + SVM) ve C (PCA + Random Forest)"],
    ["torchvision", "0.29.2", "Model D: MobileNetV3-Small (ImageNet ağırlıkları)"],
    ["ONNX / onnxruntime", "1.23.2 / 1.32.0", "YOLO ve CNN'in PyTorch'suz çalıştırılması için dışa aktarım"],
    ["Picamera2", "(Pi'de, apt)", "Raspberry Pi kamera modülü"],
    ["python-docx, matplotlib", "—", "Rapor ve şekil üretimi"],
], [4.2, 2.8, 9.6])
H("2.3 Mimari", 2)
P("Proje üç aşamadan oluşur: veri seti çekme, model öğrenme ve canlı sistem. İlk ikisi laptopta yapılır; "
  "canlı sistem laptopta ve Raspberry Pi'de çalışır (Pi'de kayıt yapılmaz).")
IMG("sekil0_genel_akis.png", 16.5, "Projenin genel akışı: veri seti çekme → model öğrenme → canlı sistem.")
P("Canlı sistemde bir karenin işlenmesi aşağıdaki gibidir. MediaPipe ana döngüde, YOLO ayrı bir iş parçacığında "
  "çalışır; kayıt yalnızca etiket paneli açıkken yapılır.")
IMG("sekil1_akis.png", 16.5, "Canlı sistemin veri akışı (bir kare). Kesikli ok: ölçümler yalnızca panelde kayda yazılır.")
CAP("Yazılım modülleri")
T(["Modül", "Görevi"], [
    ["main.py", "Ana program: 30 sn kalibrasyon; canlı mod (kayıt yok) ya da etiket paneli; oturum sonu taşıma"],
    ["camera.py", "Kamera soyutlaması: Picamera2 / OpenCV-DSHOW, siyah/donmuş kare tespiti, yeniden bağlanma"],
    ["focus_detector.py", "MediaPipe çıkarımı; baş açıları, iris → göz açısı, bakış; YOLO sonucunu ekler"],
    ["phone_detector.py", "YOLO11n ile kişi ve cep telefonu tespiti (arka plan iş parçacığı)"],
    ["state_classifier.py", "Kalibrasyon (yüzdelik + pay), kurallar, 1 sn çoğunluk yumuşatması"],
    ["overlay.py", "Yüz ağı, iris, baş/bakış okları, YOLO kutularının çizimi"],
    ["panel.py", "Etiket paneli (.1.–.4., .9., .0.), oturum sonu seçim ekranı"],
    ["data_logger.py", "CSV, JPG, .npy, .yolo.json, oturum bilgisi; geçersiz bölüm yönetimi"],
    ["veri_yonet.py", "Kayıtları listeleme, silme/geri alma, etiket düzeltme, taşıma"],
    ["faces.py", "Yüz ifadeleri ve ekran düzeni"],
    ["model_karar.py, Modeller/*/canli.py", "Ekrandaki yüzü belirleyen modelin seçilmesi ve canlı tahmin"],
    ["egitim/", "Veri hazırlama, öznitelikler (ozellikler.py), model eğitimleri, deneyler"],
    ["config.py", "Tüm eşikler ve ayarlar (Ek A)"],
], [4.2, 12.4])

# ================================================================ 3
H("3. Görüntü işleme hattı")
H("3.1 Görüntü alma ve kalite kontrolü", 2)
B([
    "Çözünürlük **640×480**, BGR. Pi'de Picamera2 (`RGB888` biçimi bellekte BGR sırasındadır), bilgisayarda "
    "OpenCV. Kullanılan dizüstü kamerası Windows'ta yalnızca **DirectShow** arka ucuyla görüntü verdiği için "
    "`cv2.CAP_DSHOW` kullanılır.",
    "**Siyah kare tespiti:** ortalama parlaklık < 12 ve standart sapma < 4.",
    "**Donmuş kare tespiti:** ardışık iki küçültülmüş kare arasındaki ortalama mutlak fark < 0,05.",
    "Bu durum 2 sn sürerse kamera yeniden açılır; bu sırada **etiket üretilmez ve veri setine yazılmaz**, "
    "ekranda uyarı gösterilir. Panelde açık bölüm geçersiz sayılır.",
])
H("3.2 MediaPipe Face Landmarker", 2)
P("MediaPipe Face Landmarker iki aşamalı bir hattır: önce hafif bir yüz dedektörü (BlazeFace) yüzü bulur, "
  "ardından bir regresyon ağı yüz yüzeyini **478 adet 3B noktayla** (468 yüz ağı + 10 iris noktası) tahmin eder "
  "[1–3]. Model ayrıca **52 blendshape** katsayısı (ör. `eyeBlinkLeft`, `eyeLookDownRight`) ve kanonik yüz "
  "modelinden görüntüdeki yüze olan **4×4 dönüşüm matrisini** verir. `VIDEO` çalışma kipinde ardışık karelerde "
  "takip kullanıldığından dedektör her karede çalışmaz. Kullanılan model dosyası `face_landmarker.task` (3,8 MB).")
H("3.3 Baş pozu", 2)
P("Dönüşüm matrisinin 3×3 dönme kısmı R'den Euler açıları hesaplanır:")
FORMUL("pitch = atan2(R₂₁, R₂₂),   yaw = atan2(−R₂₀, √(R₀₀² + R₁₀²)),   roll = atan2(R₁₀, R₀₀)")
P("İşaret kuralı kayıtlı veride doğrulanmıştır: burun ucunun yanaklar arasındaki yatay konumundan hesaplanan "
  "basit ölçüyle (yaw_ratio) yaw açısı arasındaki korelasyon **r = 0,96**, burun–göz dikey ölçüsüyle pitch arasında "
  "**r = 0,79**'dur (655 kare). Buna göre **yaw > 0: kişinin soluna**, **pitch > 0: aşağı**.")
H("3.4 İristen göz bakış açısı", 2)
P("Her göz için iki göz köşesi (sağ göz 33–133, sol göz 362–263) ve 5 iris noktasının ortalaması (iris "
  "merkezi) alınır. Köşeleri birleştiren eksen boyunca ve ona dik yönde iris kayması, göz genişliği W'ye "
  "bölünerek boyutsuz u (yatay) ve v (dikey) bulunur. Ölçüm piksel uzayında yapılır (en–boy oranı korunur), "
  "göz eğik olsa da (roll) doğru çalışır.")
FORMUL("u = ((c_iris − c_göz) · ê) / W ,    v = ((c_iris − c_göz) · ê⊥) / W")
P("Göz küresi R ≈ 12 mm yarıçaplı bir küre, görünen göz genişliği W ≈ 30 mm kabul edilirse iris kayması d = R·sin θ "
  "olur; buradan göz dönüş açısı:")
FORMUL("θ_göz = asin( clip(u · W/R, −1, 1) ),     W/R = EYE_GAIN ≈ 2,5")
IMG("sekil2_iris.png", 15.5, "İris kaymasından göz dönüş açısının hesaplanması.")
B([
    "İki gözün değeri, **göz genişliğiyle ağırlıklandırılarak** birleştirilir (kameraya daha dik bakan, daha geniş "
    "görünen göz daha güvenilirdir).",
    "Dikey eksende, düz bakarken irisin köşe çizgisine göre doğal konumu `EYE_V_NEUTRAL = −0,03` çıkarılır.",
    "Göz kırpılırken (blink skoru eşiğin %70'inden büyükse) iris güvenilmez olduğundan **son geçerli değer** tutulur.",
    "640×480'de göz genişliği yalnızca ~35–40 pikseldir; titreşimi azaltmak için üstel yumuşatma uygulanır: "
    "θ ← 0,5·θ_yeni + 0,5·θ_eski (`EYE_SMOOTH`).",
])
H("3.5 Bakış yönü", 2)
P("Kişinin gerçekte nereye baktığı, başın yönü ile gözün baş içindeki yönünün toplamı olarak yaklaşık hesaplanır:")
FORMUL("bakış_yaw = baş_yaw + göz_yaw ,     bakış_pitch = baş_pitch + göz_pitch")
P("Böylece baş düz dururken yalnızca gözle yana bakma da, baş dönükken gözlerin ekrana geri çevrilmesi de "
  "doğru yorumlanır.")
H("3.6 Göz kapanması ve aşağı bakma", 2)
B([
    "**Göz kapalı skoru** = (eyeBlinkLeft + eyeBlinkRight)/2. Skor ≥ 0,55 ve bu durum **1,5 sn'den uzun** sürerse "
    "\"uyukluyor\" kabul edilir (normal göz kırpması ~0,1–0,4 sn).",
    "**Gözle aşağı bakma** = (eyeLookDownLeft + eyeLookDownRight)/2; eşik kalibrasyonla kişiye göre ayarlanır.",
])
H("3.7 YOLO11n ile telefon ve kişi tespiti", 2)
P("YOLO (You Only Look Once), görüntüyü tek ileri geçişte işleyen tek aşamalı bir nesne dedektörüdür [4]. "
  "Projede Ultralytics'in **YOLO11n** (nano) modeli kullanılmıştır [5]: COCO veri setinin [6] 80 sınıfı üzerinde "
  "eğitilmiş, 5,4 MB'lık, gömülü sistemlere uygun en küçük sürüm. Yalnızca iki sınıf kullanılır: **0 = person** "
  "ve **67 = cell phone**.")
B([
    "Giriş boyutu **320 piksel** (`YOLO_IMGSZ`), en düşük güven **0,30**.",
    "**ONNX + OpenCV DNN:** model ONNX biçimine aktarılmış ve PyTorch/ultralytics olmadan OpenCV'nin DNN modülüyle çalıştırılır (letterbox ön işleme, çıktı (1, 84, N) çözümleme, sınıf başına NMS). Ultralytics ile aynı sonuçları verir ve 3 kat daha hızlıdır; Raspberry Pi'de bellek ve hız sorununu çözer.",
    "Ana döngü yavaşlamasın diye YOLO **ayrı bir iş parçacığında** çalışır: ana döngü her karede en yeni kareyi "
    "bırakır, YOLO en fazla saniyede 4 kez (`YOLO_EVERY_SEC = 0,25`) en güncel kareyi işler. 1,5 sn'den eski "
    "sonuç geçersiz sayılır.",
    "**Telefon kuralı:** görüntüde ≥ 0,45 güvenle telefon varsa durum DIKKAT_DAGINIK_ASAGI (telefon) olur.",
    "**Kişi kuralı:** yüz 2 sn'den uzun görünmüyor ama YOLO kişiyi görüyorsa kişi yerindedir, yüzü dönüktür → "
    "**KISI_YOK değil DIKKAT_DAGINIK**. Bu, MediaPipe'ın tek başına ayırt edemediği bir durumdur.",
    "**Katılımcı filtresi:** ortamda başka insanlar olabileceği için YOLO yalnızca katılımcıyı sayar. Yüz görünüyorsa katılımcı, burun ucunu içeren kişi kutusudur; yüz yoksa görüntünün en az %20'sini kaplayan ve merkezi yatayda 0,20–0,80 aralığında olan en büyük kutudur. Telefonlar yalnızca katılımcı kutusunun %25 genişletilmiş halinin içindeyse sayılır. Eşikler kayıtlı veriden seçilmiştir: katılımcı kutuları görüntünün %41–88'ini kaplıyor (merkez 0,31–0,71), arka plandaki kişiler en fazla %16 (merkez 0,89–0,96). K001/K002 verisindeki 519 karede iki kişili 11 karenin tamamında katılımcı doğru seçilmiş, telefonlu 106 karenin tamamında telefon korunmuştur.",
    "Tespit kutuları her kaydedilen karenin yanına `.yolo.json` olarak yazılır (katılımcı, telefon, arka plandaki kişi/telefon ayrı); CSV'de telefon güveni, katılımcı (0/1) ve arka plandaki kişi/telefon sayıları tutulur.",
])
H("3.8 Görselleştirme", 2)
P("Ekranda (kaydedilen karelerde değil) şunlar çizilir: 2556 bağlantılı yüz ağı, yüz/göz/kaş/dudak konturları, "
  "iris halkaları, burun ucundan **baş yönü oku** (turuncu), her gözden **bakış yönü oku** (yeşil), YOLO kişi "
  "(mavi) ve telefon (kırmızı) kutuları ile anlık açılar ve YOLO süresini gösteren bilgi şeridi. Veri setine "
  "kaydedilen kareler **ham** kalır; çizim yalnızca gösterim içindir.")
IMG("sekil3_landmark_1.png", 11.5, "Kayıtlı bir kare üzerinde MediaPipe landmark'ları, iris, baş (turuncu) ve bakış (yeşil) yönleri ile YOLO kişi kutusu (mavi).")
IMG("sekil3_landmark_2.png", 11.5, "Baş sağa dönükken aynı çizimler; baş ve bakış okları sola (görüntüde) yönelmiştir.")

# ================================================================ 4
H("4. Kişiye özel kalibrasyon")
P("Kamera ekranın üstünde, altında ya da yanında olabilir; kişilerin oturuşu ve ekran boyutu farklıdır. Bu yüzden "
  "sabit açı eşikleri yerine her açılışta **30 saniyelik bir tarama** yapılır: kişi ekranı ve klavyeyi gözleriyle "
  "baştan başa (köşeler, kenarlar, klavyenin uçları) tarar. Bu sürede (ilk 1 sn atılarak) her karede bakış ve "
  "baş açıları toplanır.")
FORMUL("[alt, üst] = [ P₁ − pay , P₉₉ + pay ]  ,  en az  ortanca ± min_yarı_genişlik")
CAP("Kalibrasyondan türetilen sınırlar")
T(["Sınır", "Hesap", "Pay"], [
    ["Bakış yaw aralığı", "P₁ … P₉₉", "± 7°, en az ortanca ± 8°"],
    ["Bakış pitch üst sınırı (aşağı)", "P₉₉", "+ 7°"],
    ["Baş yaw aralığı", "P₁ … P₉₉", "± 12°, en az ortanca ± 15°"],
    ["Baş pitch üst sınırı", "P₉₉", "+ 12°"],
    ["Gözle aşağı bakma eşiği", "max(0,55; P₉₉ + 0,15)", "—"],
], [5.5, 5.0, 6.1])
B([
    "Uçtaki %1'lik örneklerin atılması, tarama sırasındaki anlık sapmaların bölgeyi genişletmesini önler.",
    "Klavye de tarandığı için klavyeye bakmak **odaklı** sayılır.",
    "Baş için pay göze göre geniş tutulur: normal baş hareketleri kızgın yüze yol açmaz, ama baş belirgin "
    "döndüğünde gözler ekranda görünse bile dikkat dağınık sayılır.",
    "Tarama örnekleri oturum klasörüne `calibration_<saat>.csv` olarak kaydedilir; bunlar kesin **1 ODAKLI** "
    "etiketli ek veridir.",
])

# ================================================================ 5
H("5. Karar kuralları ve yumuşatma")
P("Her kare için aşağıdaki kurallar **sırayla** uygulanır; ilk sağlanan kural kararı verir (karar nedeni "
  "`reason` sütununa yazılır):")
N([
    "Yüz yok: 2 sn'den kısaysa önceki karar korunur (anlık kayıp). Daha uzunsa: YOLO kişi görüyorsa **YUZ_DONUK** "
    "(→ 2 DIKKAT_DAGINIK), görmüyorsa **KISI_YOK** (→ 4).",
    "YOLO telefon güveni ≥ 0,45 → **ASAGI_BAKIYOR / telefon** (→ 3).",
    "Bakış yaw ya da baş yaw öğrenilen aralığın sağında/solunda → **SAGA / SOLA_BAKIYOR** (→ 2).",
    "Gözler 1,5 sn'den uzun kapalı → **ASAGI_BAKIYOR / uyukluyor** (→ 3).",
    "Bakış pitch üst sınırın altında (aşağıda) ya da gözle aşağı bakma eşiği aşıldı → **ASAGI_BAKIYOR** (→ 3).",
    "Baş pitch üst sınırı aşıldı → **ASAGI_BAKIYOR** (→ 3).",
    "Hiçbiri değilse → **ODAKLI** (→ 1).",
])
P("**Yumuşatma:** Ekranda gösterilen durum, son 1 saniyedeki anlık kararların **çoğunluğudur** (çoğunluk "
  "oylaması). Böylece göz kırpma ya da tek karelik hatalar yüzün titremesine yol açmaz. Kayıtta hem anlık "
  "(`anlik_detay`) hem yumuşatılmış (`detay`) karar tutulur.")
CAP("İç durumlardan etiketlere eşleme")
T(["İç durum (detay)", "Etiket", "Yüz"], [
    ["ODAKLI", "1 ODAKLI", "gülen"],
    ["SAGA_BAKIYOR, SOLA_BAKIYOR, YUZ_DONUK", "2 DIKKAT_DAGINIK", "kızgın"],
    ["ASAGI_BAKIYOR (telefon, uyuklama, aşağı bakış)", "3 DIKKAT_DAGINIK_ASAGI", "kızgın"],
    ["KISI_YOK", "4 KISI_YOK", "şaşkın"],
], [8.0, 5.0, 3.6])

# ================================================================ 6
H("6. Veri toplama metodolojisi")
P("Kural tabanlı sistemin kararları **veri setinde etiket olarak kullanılmaz**; yalnızca karşılaştırma için "
  "kaydedilir. Veri setindeki etiket her zaman **insan tarafından** verilir. Bunun için iki yöntem geliştirilmiştir.")
H("6.1 Etiket paneli (varsayılan yöntem)", 2)
P("Program açılınca 30 sn kalibrasyon yapılır, ardından kişi durumunu kendisi etiketler. Çalışırken yanlışlıkla "
  "bir rakama basılırsa etiket bozulmasın diye her komut **nokta – rakam – nokta** dizisidir ve 2 sn içinde "
  "yazılmalıdır.")
CAP("Etiket paneli komutları")
T(["Komut", "Anlamı"], [
    [".1. / .2. / .3. / .4.", "Etiketi 1 ODAKLI / 2 DIKKAT_DAGINIK / 3 DIKKAT_DAGINIK_ASAGI / 4 KISI_YOK yap (yeni bölüm başlar)"],
    [".0.", "Etiketi durdur (kayıt yapılmaz)"],
    [".9.", "Son bölümü sil; tekrarlanırsa geriye doğru bir öncekini siler"],
    [".5. / .6.", "Kamera görüntüsünü büyüt-küçült / yüz ağı çizimini aç-kapat"],
    ["ESC", "Bitir → kayıt yeri seçimi: GERÇEK VERİ SETİ / DENEME / SİL / KAYDA DEVAM"],
], [3.8, 12.8])
B([
    "**Her pencerede çalışır:** tuşlar pynput ile işletim sistemi düzeyinde dinlenir; kişi başka bir uygulamada "
    "(kelime işlemci, tarayıcı) çalışırken de etiket değiştirebilir. Dinleyici yalnızca son 4 tuşu bellekte tutar, "
    "hiçbir yere yazmaz.",
    "**Yanlış tetiklenmeyi önleme:** noktadan hemen önce (1 sn içinde) harf/rakam yazılmışsa dizi komut sayılmaz "
    "(ör. \"sürüm 2.1.3\" ya da \"bitti.1.\"). Rakam dışı tuşlar diziyi bozar. Bu kurallar birim testleriyle "
    "doğrulanmıştır.",
    "**Geçiş tamponları:** komuttan sonraki ilk 1,5–4 sn (etikete göre; kişi pozisyon alırken) kaydedilmez. Bir bölüm "
    "bittiğinde son **1,5 sn** atılır, çünkü kişi bir sonraki komutu yazmak için klavyeye bakmaktadır ve bu kareler "
    "önceki etikete ait değildir. Bunun için kayıtlar 1,5 sn'lik bir kuyrukta bekletilip öyle diske yazılır.",
    "**Etiket yokken hiçbir şey kaydedilmez.**",
    "**Bölümler:** her etiket değişikliği yeni bir bölüm (gorev_no) başlatır; bölümler tek tek silinip geri alınabilir.",
])
IMG("sekil4_panel.png", 16, "Etiket paneli: solda landmark'lı kamera görüntüsü, sağda etiketin yüz ifadesi, üstte komutlar ve etiket başına toplanan süreler.")
H("6.2 Oturum yönetimi ve veri bütünlüğü", 2)
B([
    "Kayıt sürerken her şey önce `logs_bekleyen/` klasörüne yazılır; ESC sonrası seçime göre `logs/` (gerçek veri "
    "seti), `logs_deneme/` ya da `logs_silinen/` klasörüne taşınır. Program seçimsiz kapanırsa (elektrik, kamera "
    "kopması) kayıt kaybolmaz.",
    "CSV her satırdan sonra diske yazılır (flush).",
    "**Hiçbir şey kalıcı silinmez**: silinen bölüm ve oturumlar çöp klasörüne taşınır, `veri_yonet.py` ile geri alınır.",
    "**Bulanık kare tespiti (Laplacian varyansı):** her karenin netliği, 320×240'a küçültülmüş gri görüntünün Laplacian (ikinci türev) yanıtının varyansıyla ölçülür. Sahnenin dokusuna bağlı olduğu için (boş duvar = düşük, ama bulanık değil) yalnızca yüzlü karelerde ve kaydın kendi ortancasına göre yorumlanır; %60'ın altındakiler kare incelemede öne getirilir. Veride: 5051 yüzlü karenin ~20'si (%0,4) eşiğin altında, yaklaşık yarısı gerçekten bulanık (hızlı baş/kamera hareketi). Kamera açısı değişimini yakalamaz.",
    "**Kare kare inceleme:** her kayıt sonrası fotoğraflar tek tek gezilir (önce kural sisteminin etikete uymadığı şüpheli kareler); hatalı kareler (ör. kağıda not alma) tek tek silinir, o kareye ait ±0,25 sn'lik CSV satırları da eğitimden çıkarılır. Kural: kağıda not alma / kitaptan okuma kareleri veri setine alınmaz.",
    "Deneme kodu **K00** her zaman deneme sayılır ve gerçek veri setine alınamaz. Katılımcı kodu K\\d{2,3} biçiminde "
    "olmak zorundadır; aynı kod tekrar kullanılırsa program uyarır.",
])
H("6.3 Kayıt protokolü", 2)
P("Katılımcılar arasında tutarlılık için kişi başı ~10 dk'lık bir senaryo önerilmiştir: .1. 4 dk (okuma, yazma, "
  "ekranı tarama), .2. 2 dk (sağa/sola/yukarı bakma, yandakiyle konuşma), .3. 2 dk (telefon kucakta ve masada, "
  "uyuklama), .4. 1 dk (kalkıp gitme), .1. 1 dk. Işık ve kamera konumu oturumlar boyunca sabit tutulur.")

# ================================================================ 7
H("7. Veri seti formatı")
CODE([
    "logs/                                   gerçek veri seti",
    "└── session_<tarih>_<saat>_K01/",
    "    ├── session_info.json               kişi, cihaz, kamera, kalibrasyon, eşikler, geçersiz bölümler",
    "    ├── labels.csv                      saniyede 5 satır",
    "    ├── calibration_<saat>.csv          30 sn tarama (1 ODAKLI)",
    "    └── frames/",
    "        ├── 1_ODAKLI/                   K01_01_p1_odakli_<ms>.jpg + .npy + .yolo.json",
    "        ├── 2_DIKKAT_DAGINIK/",
    "        ├── 3_DIKKAT_DAGINIK_ASAGI/",
    "        └── 4_KISI_YOK/",
    "logs_deneme/  logs_bekleyen/  logs_silinen/",
])
B([
    "**.jpg**: ham kamera karesi (JPEG kalite 85), 0,5 sn'de bir.",
    "**.npy**: aynı karenin 478×3 normalize landmark dizisi (x, y görüntüye oranlı; z göreli derinlik).",
    "**.yolo.json**: telefon ve kişi kutuları [x1, y1, x2, y2, güven] (piksel).",
])
CAP("labels.csv başlıca sütunları")
T(["Sütun", "Açıklama"], [
    ["kisi, mod, gorev, gorev_no, gecerli", "Katılımcı; kayıt yöntemi (panel); bölüm adı ve no; 0 = silinmiş bölüm"],
    ["elle_etiket_no, elle_etiket, elle_ana_etiket", "**Gerçek etiket** (insan); 4'lü ve 3'lü"],
    ["etiket_no, etiket, ana_etiket, detay, anlik_detay, reason", "Kural tabanlı sistemin kararı ve nedeni"],
    ["gaze_yaw_deg, gaze_pitch_deg", "Bakış açısı (baş + göz), derece"],
    ["eye_yaw_deg, eye_pitch_deg, eyes_valid", "Gözün baş içindeki açısı; iris ölçümü geçerli mi"],
    ["yaw_deg, pitch_deg, roll_deg", "Baş açıları"],
    ["yaw_ratio, pitch_ratio, dyaw, dpitch", "Basit geometrik baş ölçüleri; yalnızca 5 Aralık öncesi kayıtlarda (hiçbir model kullanmadığı için kaldırıldı)"],
    ["blink_left, blink_right, look_down, eyes_closed_long", "Blendshape göz ölçüleri"],
    ["yolo_ok, phone_conf, person_count, other_persons, other_phones", "YOLO sonuçları (yalnızca katılımcı; arka plandakiler ayrı sayılır)"],
    ["face_present, timestamp, datetime, image_file", "Diğer"],
], [6.6, 10.0])

# ================================================================ 8
H("8. Öğrenen modeller")
P("Kural tabanlı sistem (A) bir başlangıç noktasıdır; eşikleri elle seçilmiştir. Toplanan elle etiketli veriyle "
  "üç öğrenen model eğitilmiş ve hepsi **aynı veri ve aynı test düzeniyle** karşılaştırılmıştır. Modeller, "
  "görüntünün nasıl temsil edildiği bakımından farklıdır: B **klasik görüntü işleme** ile elle tasarlanmış "
  "öznitelikler, C MediaPipe'ın derin ağlarından gelen öznitelikler, D ise ham pikselden uçtan uca öğrenen bir "
  "evrişimli sinir ağı (CNN) kullanır.")
CAP("Karşılaştırılan modeller")
T(["Model", "Girdi / öznitelik", "Sınıflandırıcı", "Eğitim"], [
    ["A. Kural tabanlı", "MediaPipe bakış/baş açıları, göz ölçüleri, YOLO", "Kalibrasyonlu eşik kuralları (bölüm 5)", "Yok"],
    ["B. Klasik görüntü işleme", "CLAHE, solvePnP baş pozu, EAR, Otsu+morfoloji ile göz bebeği, HOG, LBP, Haar + YOLO", "PCA + RBF çekirdekli SVM", "sklearn"],
    ["C. MediaPipe öznitelikleri", "13 ölçü (bakış/baş açıları, blendshape, YOLO) + 478 normalize landmark", "PCA + Random Forest (100 ağaç)", "sklearn"],
    ["B+K / C+K", "B / C + kişiye özel kalibrasyon öznitelikleri (bölüm 8.4)", "aynı", "sklearn"],
    ["D. CNN", "Ham kare 224×168 RGB", "MobileNetV3-Small (ImageNet ön-eğitimli, ince ayar)", "PyTorch → ONNX"],
], [3.2, 6.2, 4.2, 3.0])

H("8.1 Model B: klasik görüntü işleme hattı", 2)
P("Yüzün ve gözlerin **yeri** MediaPipe landmark'larından alınır (konumlandırma); bunun dışındaki tüm adımlar klasik "
  "görüntü işleme yöntemleridir. Her kare için 2656 boyutlu bir öznitelik vektörü üretilir (`egitim/ozellikler.py`).")
IMG2(ROOT_DIR / "egitim/sonuclar/B_adim_adim.png", 16.5,
     "Model B'nin görüntü işleme adımları tek bir kare üzerinde (egitim/adim_adim_gorsel.py).")
T(["Adım", "Yöntem", "Açıklama"], [
    ["1. Ön işleme", "Gri ton, **CLAHE** [17], 3×3 Gauss", "Kontrast sınırlı uyarlamalı histogram eşitleme: görüntü 8×8 karoya bölünür, her karoda histogram eşitlenir (kırpma sınırı 2,0); ışık farkları ve gölgeler azalır."],
    ["2. Hizalama", "Afin dönüşüm", "İki göz merkezi 96×96 yüz görüntüsünde sabit noktalara (0,30·W; 0,38·H) ve (0,70·W; 0,38·H) gelecek şekilde döndürme + ölçekleme + öteleme."],
    ["3. Baş pozu", "**solvePnP** (Levenberg–Marquardt)", "6 yüz noktası (burun, çene, göz dış köşeleri, ağız köşeleri) ile genel 3B yüz modeli arasındaki yeniden izdüşüm hatası, iğne deliği kamera modeliyle (f ≈ görüntü genişliği) en aza indirilir; dönme vektörü Rodrigues ile matrise, oradan Euler açılarına çevrilir."],
    ["4. Göz açıklığı", "**EAR** [18]", "EAR = (‖p₂−p₆‖ + ‖p₃−p₅‖) / (2‖p₁−p₄‖). Göz kapandıkça 0'a yaklaşır."],
    ["5. Göz bebeği", "Maskeleme, **Otsu** [16], **morfoloji**", "Göz ROI 60×30'a ölçeklenir; göz konturu dışı maskelenir. Otsu eşiği yalnız göz içi piksellerden hesaplanır (sınıflar arası varyansı en büyükleyen eşik); ters ikili görüntüye 3×3 eliptik çekirdekle açma (gürültü) ve kapama (boşluk) uygulanır; en büyük konturun moment merkezi göz bebeği konumudur (u, v ∈ [−0,5; 0,5])."],
    ["6. Doku: HOG", "**HOG** [14]", "Sobel gradyanları; 8×8 hücrelerde 9 yönlü gradyan histogramı, 16×16 bloklarda L2 normalizasyonu. Göz şeridi 64×32 → 756, yüz 64×64 → 1764 boyut."],
    ["7. Doku: LBP", "**LBP** [15]", "Her piksel 8 komşusuyla karşılaştırılıp 8 bitlik koda çevrilir; düzgün (en fazla 2 geçişli) 58 kod + 1 diğer = 59 kutulu histogram, her göz için."],
    ["8. Yüz yoksa", "**Viola–Jones / Haar** [13]", "İntegral görüntü üzerinde Haar benzeri öznitelikler + AdaBoost kaskadı ile yüz aranır (yüz dönük olabilir)."],
    ["9. Sınıflandırma", "**PCA** + **SVM** [19]", "HOG ve LBP blokları standartlaştırılıp PCA ile 40/40/20 boyuta indirilir (az örnek, çok boyut). RBF çekirdekli SVM (C = 10, sınıf ağırlıklı) en geniş paylı ayırıcı yüzeyi bulur."],
], [2.6, 3.4, 10.6])
P("**Doğrulama:** Klasik solvePnP ile hesaplanan baş açıları MediaPipe'ın açılarıyla karşılaştırıldı. İlk sürümde "
  "başlangıç tahmini verilmeyen yinelemeli çözüm zaman zaman ayna (yanlış) çözüme düşüyordu (yaw için r = 0,38). Yüzün "
  "kameranın önünde olduğu başlangıç tahmini verilince uyum **yaw r = 0,97, pitch r = 0,97, roll r = 0,96** oldu. "
  "Göz bebeği tüm yüzlü karelerde bulundu; EAR, MediaPipe göz kırpma skoru ile ters orantılı (r = −0,56) ve "
  "aşağı bakarken düşük (ODAKLI 0,24 → ASAGI 0,16).")

H("8.2 Model C: MediaPipe öznitelikleri + Random Forest", 2)
B([
    "13 ölçü: yüz var mı, bakış yaw/pitch, göz yaw/pitch, baş yaw/pitch/roll (±90°'ye kırpılıp normalize edilir; baş "
    "çok dönünce iris ölçümü fiziksel olmayan değerler verebiliyordu), iki göz kırpma ve aşağı bakma blendshape'i, "
    "YOLO telefon güveni ve katılımcı var/yok.",
    "478 landmark: burun ucuna göre ötelenip göz arası mesafeye bölünür (konum ve ölçekten bağımsız yüz şekli, 956 "
    "boyut), PCA ile 20 boyuta indirilir.",
    "**Random Forest** [20]: 100 karar ağacı (50, 100, 200 ve 400 ağaç denendi; doğruluk değişmedi, 400 ağaç Pi için "
    "yavaştı: kare başına 52 ms → 100 ağaçla ~15 ms), her biri verinin önyükleme (bootstrap) örneğinde ve rastgele öznitelik "
    "alt kümeleriyle eğitilir; sonuç çoğunluk oyudur. Sınıf ağırlıklı, yaprak başına en az 2 örnek.",
])
H("8.3 Model D: evrişimli sinir ağı (CNN)", 2)
B([
    "**MobileNetV3-Small** [21]: derinlemesine ayrılabilir evrişimler, sıkıştır-uyar (SE) blokları ve h-swish "
    "aktivasyonuyla mobil cihazlar için tasarlanmış ~1,5 milyon parametreli ağ. ImageNet [22] üzerinde ön-eğitimli "
    "ağırlıklarla başlanır (**transfer öğrenme**); son katman 4 sınıfa göre değiştirilir ve tüm ağ ince ayarlanır.",
    "Girdi: tüm kare 224×168 (en-boy oranı korunur). Böylece ağ yüzün yanında telefonu, gövdeyi ve kişinin "
    "yokluğunu da görür.",
    "**Veri artırma:** yatay çevirme (etiketler yönden bağımsız), parlaklık/kontrast/doygunluk değişimi, ±5° döndürme, "
    "%5 öteleme, ±%7 ölçekleme.",
    "**Eğitim:** sınıf ağırlıklı çapraz entropi (+0,05 etiket yumuşatma), AdamW (lr 5·10⁻⁴, ağırlık azaltma 10⁻⁴), "
    "OneCycle öğrenme hızı, 8 epoch, yığın 32, yalnızca CPU.",
    "Son model ONNX biçimine aktarılır; Raspberry Pi'de PyTorch olmadan OpenCV DNN ile çalışır.",
])
H("8.4 Kişiye özel kalibrasyon öznitelikleri (B+K, C+K)", 2)
P("Kural tabanlı sistem her kişinin 30 sn'lik ekran + klavye taramasını kullanır; öğrenen modeller ise ilk "
  "denemede (7 kişi) bu bilgiye sahip değildi ve en çok \"klavyeye bakma (ODAKLI)\" ile \"telefona bakma (ASAGI)\" "
  "durumlarını karıştırıyordu. Hipotez: aynı bakış açısı bir kişide klavye, başka bir kişide telefon olabilir; "
  "açıları kişinin kendi taramasına göre **bağıl** ifade etmek bu farkı gidermelidir. Bu yüzden 9 ek öznitelik "
  "tanımlanmıştır (`ozellikler.features_K`):")
B([
    "Bakış ve baş yaw açısının kişinin odak bölgesine göre konumu: (açı − bölge ortası) / (bölge yarı genişliği); "
    "−1…1 bölgenin içi, |x| > 1 dışı.",
    "Bakış ve baş pitch açısının odak bölgesinin alt sınırına (klavye) ve taramadaki ortanca açıya göre farkı (°/30).",
    "Gözle aşağı bakma skorunun taramadaki ortancaya göre farkı.",
    "B+K'da bakış yerine solvePnP baş açıları kullanılır (klasik hat korunur).",
])
P("Her model kalibrasyonlu ve kalibrasyonsuz olarak eğitilmiş, böylece bu bilginin etkisi ayrıca ölçülmüştür "
  "(ablasyon deneyi).")

H("8.5 Değerlendirme yöntemi: eğitim / doğrulama / test", 2)
B([
    f"**Test seti:** kişilerin %20'si (**{', '.join(TEST_PEOPLE)}**) en başta, sabit bir rastgele tohumla (seed 42) "
    "ayrılmış ve `egitim/veri/test_kisileri.json` dosyasına yazılmıştır. Bu kişiler model geliştirme ve seçim "
    "sırasında hiç kullanılmaz; ileride yeni katılımcılar eklense de test seti aynı kalır.",
    "**Geliştirme seti (kalan kişiler):** modeller burada **4 katlı kişi bazında çapraz doğrulama** (GroupKFold) ile "
    "karşılaştırılır. Kişiler 4 gruba ayrılır; her turda 3 grupla eğitilip kalan grupla doğrulanır (~%75 / %25). "
    "Model seçimi yalnızca bu **doğrulama** sonuçlarına göre yapılır.",
    "**Son değerlendirme:** her model geliştirme setinin tamamıyla eğitilir ve test kişilerinde **bir kez** ölçülür.",
    "**Neden kişi bazında?** Aynı kişinin yarım saniye arayla çekilen kareleri neredeyse aynıdır. Kareler rastgele "
    "bölünseydi aynı kişinin benzer kareleri hem eğitimde hem testte olur, model ezberlediği için başarı yapay olarak "
    "yüksek çıkardı. Kişi bazında bölme, sistemin **yeni bir kullanıcıda** ne kadar başarılı olacağını ölçer.",
    "**Metrikler:** doğruluk, sınıf başına F1, **makro F1** (sınıflar dengesiz olduğu için her sınıf eşit ağırlıkta), "
    "karışıklık matrisi; ayrıca 2 ve 3 birleştirilerek 3 sınıflı doğruluk.",
    "Hiperparametreler sabit ve makul değerlerde tutulmuştur (arama yapılmamıştır); yalnızca Random Forest ağaç "
    "sayısı hız için 400'den 100'e indirilmiştir (doğruluk değişmedi).",
])

# ================================================================ 9
H("9. Raspberry Pi 5 (4 GB) için uyarlama")
CAP("Pi 5 için bileşen bazında değerlendirme (Pi değerleri tahmini; Pi'de ölçülecek)")
T(["Bileşen", "Bu bilgisayarda", "Pi 5 için önlem"], [
    ["MediaPipe Face Landmarker", "her kare", "Mobil cihazlar için tasarlanmıştır (XNNPACK); tahmini 15–30 kare/sn"],
    ["YOLO11n", f"ONNX/OpenCV ≈ {yolo_ms_onnx} ms, ultralytics ≈ {yolo_ms_ul} ms (CNN eğitimi sürerken ölçüldü)",
     "**PyTorch kullanılmaz:** model ONNX'e aktarıldı (`models/yolo11n.onnx`, 320 piksel) ve OpenCV DNN ile çalışır; ayrı iş parçacığında en fazla 4 Hz"],
    ["Model B / C", "birkaç ms (aşağıdaki tablo)", "sklearn modeli (joblib), çok hafif"],
    ["Model D (CNN)", "≈ 14 ms (PyTorch)", "ONNX + OpenCV DNN"],
    ["pynput", "—", "X11 masaüstü gerekir; Wayland'de panel yalnız program penceresini dinler"],
], [3.6, 5.6, 7.4])
P("ONNX/OpenCV YOLO ile ultralytics YOLO, 40 telefonlu karede karşılaştırıldı: telefon kararı %95, kişi sayısı "
  "%100 aynı; telefon güveni ortalama 0,06 farklı (ön işlemedeki küçük dolgu farkı). Kurulum (Pi): "
  "`sudo apt install python3-picamera2`; `pip install mediapipe opencv-python pynput scikit-learn joblib`. "
  "Ultralytics ve PyTorch yalnızca eğitim bilgisayarında gerekir. **Kamera:** canlı sistem karar için "
  "kameraya ihtiyaç duyar; Pi'ye bir USB web kamerası ya da Pi kamera modülü bağlanır (kod ikisini de otomatik destekler). "
  "Veri dizüstü kamerasıyla toplandığı için farklı bir kamerada (renk, netlik, açı farkı) başarı bir miktar düşebilir; "
  "kamera dizüstü kamerasına benzer konuma (ekranın üstü, göz hizası) yerleştirilmeli ve Pi'de kısa bir doğrulama kaydı alınmalıdır.")

# ================================================================ 10
H("10. Bulgular")
H("10.1 Veri seti", 2)
CAP("Elle etiketli veri seti (gerçek veri seti, logs/)")
T(["", "1 ODAKLI", "2 DIKKAT_DAGINIK", "3 DIKKAT_DAGINIK_ASAGI", "4 KISI_YOK", "Toplam"], [
    ["Fotoğraf (eğitim örneği)"] + [str(ds_counts.get(c, "")) for c in CLS] + [str(ds_n)],
    ["Katılımcı", "", "", "", "", f"{len(ds_people)} ({', '.join(ds_people)})"],
], [3.6, 2.2, 2.8, 3.2, 2.2, 2.6])
P("Kayıtlar 3 Aralık 2026'da sınıf, laboratuvar ve ev ortamlarında dizüstü bilgisayar kamerasıyla yapılmıştır; kişi başı "
  "2–6,5 dakika. Her kayıt sonrası kareler tek tek incelenmiş, hatalı kareler (kamera oynatılırken, bölüm sonunda "
  "davranış değişmişken) silinmiştir. Her fotoğrafın yanında 478 landmark (.npy) ve YOLO kutuları (.json) vardır.")
H("10.2 Model karşılaştırması", 2)
if results:
    def _rows(part):
        out = []
        for k, d in results.items():
            r = d[part]
            ms = e2e_ms(k)
            out.append([MODEL_NAMES[k], f"{r['dogruluk']:.3f}", f"{r['makro_f1']:.3f}"] +
                       [f"{v:.2f}" for v in r["sinif_f1"].values()] +
                       [f"{r['dogruluk_3sinif']:.3f}", "—" if ms is None else f"{ms:.1f}"])
        return out
    _hdr = ["Model", "Doğruluk", "Makro F1", "ODAKLI F1", "DIKKAT F1", "ASAGI F1", "YOK F1", "3 sınıf doğr.", "ms / kare"]
    _w = [3.4, 1.6, 1.6, 1.5, 1.5, 1.5, 1.5, 1.8, 1.6]
    _first = next(iter(results.values()))
    CAP(f"DOĞRULAMA: geliştirme seti, 4 katlı kişi bazında çapraz doğrulama ({_first['cv']['n']} örnek, "
        f"{len(_first['cv']['kisi_dogruluk'])} kişi). Model seçimi bu tabloya göre yapılır.")
    T(_hdr, _rows("cv"), _w)
    CAP(f"TEST: hiç kullanılmamış {', '.join(TEST_PEOPLE)} ({_first['test']['n']} örnek); modeller geliştirme "
        "setinin tamamıyla eğitildi, bir kez ölçüldü.")
    T(_hdr, _rows("test"), _w)
    P("**ms / kare:** bir kare için uçtan uca süre, bu bilgisayarda tek iş parçacığıyla (A, B ve C MediaPipe süresini "
      "de içerir; D yalnızca ham kareye ihtiyaç duyar, MediaPipe gerektirmez). YOLO ayrı iş parçacığında çalıştığı için "
      "dahil değildir. Raspberry Pi 5'te 2–4 kat daha yavaş olması beklenir.")
    if hiz:
        CAP("Bileşen süreleri (ms / kare, tek iş parçacığı)")
        T(["Bileşen", "Süre"], [[k_.replace("_ms", "").replace("_", " "), f"{v:.1f}"] for k_, v in hiz.items()
                                if isinstance(v, (int, float))], [10.0, 6.6])
    IMG2(ROOT_DIR / "egitim/sonuclar/karsilastirma.png", 15.5, "Modellerin doğrulama ve test skorları.")
    IMG2(ROOT_DIR / "egitim/sonuclar/karisiklik_matrisleri.png", 16.5,
         "Doğrulama karışıklık matrisleri (satır: gerçek etiket, sütun: tahmin; satıra göre normalize, parantez içinde adet).")
    IMG2(ROOT_DIR / "egitim/sonuclar/kisi_dogruluk.png", 16.5,
         "Her kişi için doğruluk (kişi eğitimde yokken; * test kişisi).")
    _cv = {k: d["cv"] for k, d in results.items()}
    best = max(_cv, key=lambda k: _cv[k]["makro_f1"])
    H("10.3 Tartışma", 2)
    _items = [
        f"Doğrulamada en yüksek makro F1: **{MODEL_NAMES[best]}** ({_cv[best]['makro_f1']:.3f}, doğruluk "
        f"{_cv[best]['dogruluk']:.3f}); testte doğruluk {results[best]['test']['dogruluk']:.3f}.",
        "**Test sonuçları doğrulamadan yüksektir.** Rastgele seçilen 3 test kişisinin kayıtları görece temizdir (kural "
        "sistemi bile bu kişilerde %95 doğrudur). Az sayıda test kişisiyle bu tür dalgalanma beklenir; bu yüzden modeller "
        "doğrulama sonuçlarına göre karşılaştırılmış, test sonucu yalnızca son kontrol olarak verilmiştir.",
    ]
    if "BK" in _cv and "B" in _cv:
        _items.append(f"**Kalibrasyon bilgisinin etkisi (ablasyon):** B → B+K doğrulama doğruluğu "
                      f"{_cv['B']['dogruluk']:.3f} → {_cv['BK']['dogruluk']:.3f}" +
                      (f"; C → C+K {_cv['C']['dogruluk']:.3f} → {_cv['CK']['dogruluk']:.3f}." if "CK" in _cv else ".") +
                      " Kişiye özel bilgi klasik modele bir miktar yardımcı olmuş, MediaPipe öznitelikli modele katkı "
                      "sağlamamıştır: C zaten 478 landmark'tan yüz şeklini ve bakışı kişiden bağımsız biçimde öğrenebilmektedir. "
                      "Beklenen iyileşmenin çıkmaması da bir bulgudur.")
    _items += [
        "**Klasik görüntü işleme (B)** baş pozu ve göz açıklığını güvenilir ölçse de 640×480 kamerada göz ~25 piksel "
        "olduğundan göz bebeği ve doku öznitelikleri bulanıktır; gözlük yansımaları Otsu eşiklemesini zorlaştırır.",
        "Kişiler arası fark büyüktür (bkz. kişi bazında grafik); bazı kişilerde tüm modeller zorlanır (ör. telefonu yanda "
        "ya da kameranın altında tutanlar).",
        "**478 landmark'ın katkısı (ablasyon):** C modelinden landmark'lar çıkarılıp yalnızca 13 ölçüm (bakış/baş açıları, "
        "göz skorları, YOLO) kullanıldığında doğrulama doğruluğu düşmemiş, aksine artmıştır (%85,6 → %87,4). Karar için gereken bilgi bu "
        "birkaç geometrik ölçümde yoğunlaşmaktadır; Random Forest'a göre en önemli öznitelikler baş eğimi (pitch), katılımcının "
        "görünürlüğü, bakışın dikey açısı ve telefon güvenidir. Bu yüzden fotoğrafsız ölçüm veri seti (Excel/CSV) "
        "paylaşılabilir ve en iyi modelle aynı seviyede model eğitmeye yeterlidir. Ancak landmark'lardan **elle türetilen "
        "anlamlı ölçümler** (özellikle yüz büyüklüğü) belirgin katkı sağlar (bkz. 10.7).",
        "3 sınıfa indirildiğinde (2 ve 3 birleşik) farklar küçülür; asıl zorluk dikkat dağınıklığının türünü ayırmaktır.",
    ]
    if "D" in _cv:
        _items.append(f"**CNN (D)** doğrulamada {_cv['D']['dogruluk']:.3f} doğruluğa ulaşmıştır; MediaPipe gerektirmez "
                      "ve en hızlı modeldir. Ham pikselden öğrenen bir ağın kişi/ortam farklarına genelleşmesi için daha çok "
                      "katılımcı gerekir.")
    B(_items)
else:
    P("[Sonuçlar henüz üretilmedi: `4_MODEL_EGIT.bat`]")
H("10.4 Zaman bilgisi ve tepki gecikmesi (ek deney)", 2)
_dz = ROOT_DIR / "egitim" / "deneyler"
_z = _json.loads((_dz / "sonuc_zamansal.json").read_text(encoding="utf-8"))["sonuclar"] if (_dz / "sonuc_zamansal.json").exists() else {}
_ze = _json.loads((_dz / "sonuc_zamansal_ek.json").read_text(encoding="utf-8")) if (_dz / "sonuc_zamansal_ek.json").exists() else {}
_g = _json.loads((_dz / "sonuc_gecikme.json").read_text(encoding="utf-8")) if (_dz / "sonuc_gecikme.json").exists() else {}
if _z and _g:
    P("Yukarıdaki modeller her kareye tek başına bakar. Dikkat dağınıklığı ise zamana yayılan bir durumdur. Bu deneyde "
      "fotoğrafsız ölçüm veri setiyle (5 Hz) her satıra son 1–5 saniyenin ölçümlerinin ortalaması, standart sapması ve "
      "değişimi eklendi (yalnızca geçmiş kareler: canlı sistemde de hesaplanabilir) ve Random Forest aynı kişi bazında "
      "düzenle değerlendirildi. Ayrıca her pencere uzunluğunun durum değişimine ne kadar geç tepki verdiği ölçüldü: "
      "kayıtta geçiş anları atıldığı için ardışık iki bölüm uç uca eklenerek 57 geçiş taklit edildi.")
    _rows = []
    for lab, zk, gk in (("tek kare", "tek kare, RF (temel)", "tek kare"), ("1 sn", "pencere 1 sn, RF", "1 sn"),
                        ("2 sn", "pencere 2 sn, RF", "2 sn"), ("5 sn", None, "5 sn")):
        r = _z.get(zk) if zk else _ze.get("pencere 5 sn, RF")
        g = _g.get(gk, {})
        if r:
            _rows.append([lab, f"{r['cv_dogruluk']:.3f}", f"{r['test_dogruluk']:.3f}",
                          f"{g.get('ortalama_gecikme_sn', 0):.1f} sn", f"{g.get('yuzde90_gecikme_sn', 0):.1f} sn"])
    CAP("Zaman penceresinin etkisi: doğruluk ↔ tepki gecikmesi")
    T(["Pencere", "Doğrulama doğruluk", "Test doğruluk", "Ortalama gecikme", "Geçişlerin %90'ı"], _rows,
      [2.8, 3.4, 3.0, 3.6, 3.8])
    B([
        "Son 2 saniyeyi görmek doğrulama doğruluğunu %87,9'dan %93,1'e çıkarır; bedeli ortalama ~1 sn tepki gecikmesidir. "
        "Pencere uzadıkça doğruluk artar (5 sn: %95,6) ama gecikme de artar (geçişlerin %10'unda ~5 sn).",
        "Gradyan artırma (HistGradientBoosting) Random Forest'tan anlamlı biçimde iyi değildir; tahminlerin ayrıca çoğunluk "
        "oyuyla yumuşatılması pencere özniteliklerinin üstüne katkı sağlamaz.",
        "Seçilen model **C2sn**: 13 ölçüm + son 2 sn pencere, Random Forest (`egitim/egit_zaman.py`; doğrulama %93,1, "
        "test %99,4). Canlı sisteme takıldı (`Modeller/C2sn_Zaman_Penceresi/canli.py`): ekrandaki yüzü bu model belirler; "
        "kurallar her karede yine çalışır ve kayıtta karşılaştırma için tutulur (`detay` = kural, `model_detay` = model). "
        "Model açılamazsa ya da `config.KARAR_MODELI = \"A\"` ise program kurallarla çalışır. Canlı hesap, eğitimdeki "
        "toplu hesapla test kişilerinin 2806 satırında birebir aynı kararı verdi.",
    ])
else:
    P("[Deney sonuçları bulunamadı: `python egitim/deneyler/zamansal_deney.py` ve `gecikme_deneyi.py`]")

H("10.5 Modeller arası farkların nedenleri", 2)
P("Hepsi aynı kişiler ve aynı bölmeyle ölçüldü (16 geliştirme kişisinde kişi bazında 4 katlı doğrulama). C2sn fotoğrafsız "
  "ölçüm veri setinin tüm satırlarında (saniyede 5) ölçüldü; aynı veride tek kare Random Forest %87,9 verir, yani C2sn'nin "
  "farkını yaratan yalnızca zaman bilgisidir.")
CAP("Doğruluk farklarının nedenleri")
T(["Model", "Doğrulama", "Nedeni"], [
    ["C2sn (canlı)", "%93,1",
     "C'nin avantajları + son 2 sn: göz kırpma, anlık baş hareketi gibi tek karelik yanıltmalara kanmaz; uzun süren "
     "telefon bakışını net görür; std özniteliği kıpırdanmayı yakalar."],
    ["C", "%85,6",
     "MediaPipe'ın doğru ölçümleri (büyük veriyle eğitilmiş yüz ağı: iris, baş pozu, blendshape) + verilerden öğrenen "
     "Random Forest. 478 nokta katkı vermez (yalnız 13 ölçümle daha iyi: %87,4). Tek kareye bakar."],
    ["D (CNN)", "%84,8",
     "Ham pikselden öğrenir; 16 kişi / ~5.600 görüntü hâlâ az, kişinin görünüşünü kısmen ezberler (kişiye göre %61–100); 13'ten 16 eğitim kişisine çıkınca %81,8 → %84,8 oldu. "
     "224×168 girişte göz birkaç piksel: yana bakmayı en zor ayırır (DIKKAT F1 0,78), telefonu iyi görür (ASAGI F1 0,86)."],
    ["A (kurallar)", "%82,1",
     "Elle seçilmiş keskin eşikler; ölçümleri tek tek denetler, birlikte değerlendiremez."],
    ["B (klasik GI)", "%76,5",
     "Baş pozu iyi (solvePnP, r = 0,97) ama göz bebeği tespiti (Otsu + morfoloji) düşük çözünürlükte ışık ve gözlüğe "
     "duyarlı; HOG/LBP görünüş öznitelikleri kişiye özgü, yeni kişiye zor genellenir (ODAKLI F1 0,72)."],
    ["+K", "B +2,0 / C 0",
     "Kişisel tarama referansı kaba ölçümlere (B) yardım eder; C'nin ölçümleri zaten iyi."],
], [2.6, 2.2, 11.8])
B([
    "**İyi ölçüm iyi modelden önce gelir:** C ve C2sn'nin üstünlüğü büyük ölçüde MediaPipe'ın doğru ölçümlerinden gelir.",
    "**Veri azsa ham pikselden öğrenmek zordur:** CNN az kişiyle kişileri ezberler; 13'ten 16 eğitim kişisine çıkınca en çok o iyileşti (+3 puan).",
    "**Dikkat zamana yayılan bir durumdur:** 2 sn pencere +5,2 puan getirir, bedeli ~1 sn gecikmedir.",
])

H("10.6 Her model için ayrı klasör ve canlı deneme", 2)
P("Sunumda her modelin canlı gösterilebilmesi için her model `Modeller/` altında ayrı klasördedir: `DENE_<ad>.bat` (o "
  "modelle canlı deneme, kayıt yok), `EGIT.bat` (yalnızca o modeli yeniden eğitir), `canli.py` (modelin canlı koddaki "
  "karşılığı), eğitilmiş model, sonuçlar ve kodları ekli model raporu (Word). Ortak kısım `model_karar.py`: kurallar her "
  "karede çalışır, öğrenen model saniyede 5 kez tahmin eder, tek kare modellerde son 1 sn çoğunluk oyu alınır. Her modelin "
  "canlı kodu, eğitimde kaydedilen öznitelikler üzerinde 80 test örneğinin 80'inde eğitimdeki kararın aynısını verdi. "
  "Ekranda karar veren modelin adı ve güveni yazar (ör. \"C2sn son 2 sn + RF %87\").")
T(["Klasör", "Model", "Doğrulama", "Karar süresi*"], [
    ["A_Kurallar", "A", "%82,1", "~0 ms"],
    ["B_Klasik_Goruntu_Isleme", "B, B+K", "%76,5 / %78,5", "~11 ms"],
    ["C_MediaPipe_RF", "C, C+K", "%85,6 / %85,7", "~8 ms"],
    ["D_CNN", "D", "%84,8", "~4 ms"],
    ["C2sn_Zaman_Penceresi", "C2sn (canlı)", "%93,1", "~7 ms"],
], [5.2, 3.0, 3.6, 3.4])
P("*MediaPipe (~13 ms) hariç, yalnızca karar; bu bilgisayarda. Canlı sistemin modeli `config.KARAR_MODELI` ile seçilir.")

H("10.7 Landmark'lardan türetilen anlamlı ölçümler (ek deney)", 2)
_lp = ROOT_DIR / "egitim" / "deneyler" / "sonuc_landmark.json"
_L = _json.loads(_lp.read_text(encoding="utf-8")) if _lp.exists() else {}
if _L:
    P("Ham 478 noktanın C'ye katkı vermemesinin nedeni, faydalı bilginin noktaların içinde dağınık ve kişiye özgü yüz "
      "şekliyle karışık olmasıdır. Bu deneyde noktalardan dikkatle ilişkili olabilecek **9 geometrik ölçüm elle "
      "türetildi** (öznitelik mühendisliği) ve aynı bölmeyle denendi (`egitim/deneyler/landmark_deneyi.py`):")
    B(["**yüz konumu** (x, y): telefona eğilince yüz kadrajda aşağı kayar;",
       "**yüz büyüklüğü**: iki göz merkezi arası mesafe / görüntü genişliği (baş dönünce izdüşümde kısalır, kişi geri "
       "yaslanınca küçülür);",
       "**yüz oranı**: alın–çene mesafesi / göz arası (baş eğilince yüz dikeyde kısalır);",
       "**göz açıklık oranı (EAR)** her göz için (aşağı bakınca göz kapağı iner);",
       "**irisin dikey konumu** her gözde ayrı; **ağız açıklığı** (esneme / konuşma)."])
    _r = lambda k: _L.get(k, {})
    _rows = [[ad, f"%{_r(k).get('cv_dogruluk', 0) * 100:.1f}".replace(".", ","),
              f"{_r(k).get('cv_makro_f1', 0):.3f}".replace(".", ","),
              f"%{_r(k).get('test_dogruluk', 0) * 100:.1f}".replace(".", ",")] for ad, k in (
        ("Tek kare: 13 ölçüm (temel)", "13 olcum (temel)"),
        ("Tek kare: 13 ölçüm + yalnız yüz büyüklüğü", "13 olcum + yuz_boyu"),
        ("Tek kare: 13 ölçüm + 9 landmark ölçümü", "13 olcum + 9 landmark olcusu"),
        ("2 sn pencere (C2sn)", "[foto] 2 sn pencere (C2sn)"),
        ("**2 sn pencere + 9 landmark ölçümü (C2snL)**", "[foto] 2 sn pencere + landmark (C2snL)"))]
    CAP("Türetilmiş landmark ölçümlerinin etkisi (aynı 6.604 fotoğraflı karede, kişi bazında doğrulama)")
    T(["Öznitelikler", "Doğrulama doğruluk", "Makro F1", "Test doğruluk"], _rows, [7.6, 3.2, 2.6, 3.2])
    _o = _L.get("yuz_boyu_odakliya_gore", {})
    _d = [v["DIKKAT"] for v in _o.values() if "DIKKAT" in v]
    _a = [v["ASAGI"] for v in _o.values() if "ASAGI" in v]
    B([
        "**En etkili ölçüm yüz büyüklüğüdür:** tek başına doğruluğu %87,4'ten %91'e çıkarır; Random Forest önem "
        "sıralamasında birinci sıradadır. Diğer 8 ölçüm tek tek küçük, birlikte ek katkı verir.",
        (f"**Veri hatası değil, gerçek davranış:** {len(_o)} kişinin hepsinde, kişinin kendi ODAKLI haline göre yüz "
         f"DIKKAT karelerinde %{(1 - max(_d)) * 100:.0f}–{(1 - min(_d)) * 100:.0f}, ASAGI karelerinde "
         f"%{(1 - max(_a)) * 100:.0f}–{(1 - min(_a)) * 100:.0f} daha küçük görünür. Yüz büyüklüğü baş açısıyla "
         "ilişkilidir (|yaw| ile r = −0,65) ama aynı değildir: MediaPipe açılarının kaçırdığı geri yaslanma / uzaklaşmayı "
         "da yakalar.") if _d and _a else "",
        "**2 sn penceresiyle birlikte** doğruluk %92,2'den %94,6'ya çıkar: zaman bilgisi ile geometrik bilgi birbirini "
        "tamamlar.",
        "**Koşul:** yüz büyüklüğü kameranın uzaklığına bağlıdır. Kişiye göre oranlamak (oturum ortancasına bölmek) denendi "
        "ve daha kötü çıktı (16 kişilik deneyde %92,6); bütün kayıtlar aynı kamera konumundan yapıldığı için mutlak değer kullanılır. Pi "
        "kamerası laptop kamerasının yerine (aynı yükseklik ve uzaklık) konmalıdır.",
        "**Sınırlama:** landmark'lar yalnızca fotoğraflı karelerde (yarım saniyede bir) saklandığı için C2snL 6.604 kareyle "
        "eğitilebildi; ölçümler kayıtların her satırına yazılırsa üç kat daha çok veriyle eğitilebilir.",
    ])
    P("**Sonuç:** Ham landmark'ları modele vermek katkı sağlamazken, landmark'lardan geometrik olarak anlamlı ölçümler "
      "türetmek en büyük tek iyileşmeyi sağlamıştır. Öznitelik mühendisliğinin, az veriyle çalışan klasik öğrenmede "
      "belirleyici olduğunu gösterir.")
else:
    P("[Sonuç bulunamadı: `python egitim/deneyler/landmark_deneyi.py`]")

H("10.8 Hız iyileştirmesi (doğruluğa etkisi yok)", 2)
P("Bir karenin işlenme süresi aşamalara ayrılarak ölçüldü. Sürenin yarıdan fazlasının yalnızca **ekrana çizim** olduğu "
  "görüldü; çizim karara girmediği için hızlandırmak doğruluğu etkilemez. İki değişiklik yapıldı ve eski/yeni çizimler "
  "piksel piksel karşılaştırılarak **görüntünün birebir aynı** olduğu doğrulandı:")
B(["**Yüz ağı:** 2.556 çizgi ayrı ayrı `cv2.line` ile çizilirken tek bir `cv2.polylines` çağrısına geçildi (çizim toplamı 13 ms → 3,6 ms; kalanı iris, oklar ve yazılar).",
   "**Yüz ifadesi:** gülen / kızgın / şaşkın yüz her karede yeniden çizilmek yerine bir kez çizilip saklanıyor; her "
   "karede yalnızca alt yazı yenileniyor (8,5 ms → ~6 ms)."])
CAP("Kare başına süre (bu bilgisayarda, ms)")
T(["Aşama", "Önce", "Sonra", "Karara etkisi"], [
    ["MediaPipe (yüz ölçümü)", "12,9", "12,8", "Gerekli"],
    ["Yüz ağı çizimi", "13,0", "3,6", "Yok (yalnız görsel)"],
    ["Ekranı oluşturma", "8,5", "6,0", "Yok (yalnız görsel)"],
    ["Model (C2sn, saniyede 5 kez)", "1,9", "1,8", "Karar"],
    ["**Toplam**", "**36,4 (~27 kare/sn)**", "**24,4 (~41 kare/sn)**", ""],
], [5.6, 3.6, 3.6, 3.8])
P("YOLO ayrı iş parçacığında saniyede en fazla 4 kez çalışır ve ana döngüyü bekletmez. Karar zaten saniyede 5 ölçümle "
  "verildiği için Pi'de kare hızı 10–15'e düşse bile doğruluk korunur; yalnız görüntü akıcılığı azalır. Pi'de ek "
  "önlemler (ölçtükten sonra): yüz ağı çizimini kapatmak (`.6.` / `l`), YOLO'yu saniyede 2'ye indirmek.")

H("10.9 Diğer ölçümler", 2)
B([
    "YOLO11n (PyTorch, giriş 320) ≈ 36 ms; ONNX + OpenCV DNN ile 3 kat daha hızlı.",
    "Katılımcı filtresi: 519 karede iki kişili 11 karenin tamamında katılımcı doğru seçildi; telefonlu 106 karenin "
    "tamamında telefon korundu.",
    "İlk 7 kişiyle yapılan ön karşılaştırmada (bırak-bir-kişi-dışarıda doğrulama) sıralama benzerdi: C %89, A %88, "
    "B %84, D %80.",
])

H("10.10 Sonuçların güvenilirliği: bağımsız doğrulama testleri", 2)
P("Bulunan doğruluklar yüksektir (C2sn doğrulama %93,1, test %99,4). Bu bölüm şu soruyu cevaplar: **bu rakamlar gerçek "
  "mi, yoksa değerlendirme düzeninden kaynaklanan bir hatayla şişirilmiş mi?** Kontrolleri, modeli geliştirmeyen bir "
  "ekip arkadaşımız bağımsız olarak yazmıştır (`test/leak_check.py`, `test/nested_cv.py`). Testler eğitim kodunu, "
  "modelleri ve veri setini değiştirmez; yalnızca fotoğrafsız ölçüm veri setini okur. İlk sürüm 13 geliştirme kişisiyle "
  "yazılmış, burada güncel veriyle (19 kişi, 16 geliştirme kişisi, 19.186 satır) yeniden çalıştırılmıştır.")
CAP("Sorulan sorular ve kullanılan testler")
T(["Soru", "Test", "Sonuç (19 kişi)"], [
    ["Model etiketi gerçekten ölçümlerden mi öğreniyor, yoksa bir açıktan mı (sızıntı)?",
     "Etiket karıştırma (permütasyon) testi, 20 tekrar", "**Sızıntı yok:** 0,931 → 0,274 (şans 0,324)"],
    ["Değerlendirme canlı kullanımdan daha kolay mı?", "Temiz ve canlıya benzer pencerelerle puanlama",
     "Biraz kolay: 0,931 → **0,921** (−1,0 puan)"],
    ["Pencere uzunluğunu aynı kişilere bakarak seçmek sonucu şişirdi mi?", "İç içe kişi bazında çapraz doğrulama, 5 tekrar",
     "**Hayır:** seçim iyimserliği +0,1 / +0,0 puan"],
    ["Pencereler arasındaki farklar gerçek mi, gürültü mü?", "Kişi bazında eşleştirilmiş Wilcoxon işaretli sıralar testi",
     "Pencere > tek kare anlamlı; 2 sn ↔ 1 sn anlamlı değil"],
], [5.6, 5.0, 6.0])

H("Etiket karıştırma (sızıntı) testi", 3)
P("Eğitim katlarında her kişinin **bölüm etiketleri kendi içinde rastgele karıştırılır** (kişinin etiket dağılımı korunur, "
  "yalnızca hangi bölümün hangi etiketi aldığı bozulur). Model bu yanlış etiketlerle eğitilir ve **gerçek** etiketlerle "
  "puanlanır. Ölçümlerle etiket arasında gerçek bir ilişki öğreniliyorsa başarı şans düzeyine düşmelidir. Kişi kimliği, "
  "oturum ya da sıra gibi etiketi dolaylı olarak ele veren bir bilgi (sızıntı) varsa, karıştırılmış etiketlerle de "
  "yüksek başarı görülürdü.")
CAP("Etiket karıştırma testi (C2sn, 2 sn pencere, 16 geliştirme kişisinde 4 katlı kişi bazında doğrulama)")
T(["", "Doğruluk"], [
    ["Gerçek etiketlerle", "**0,931**"],
    ["Karıştırılmış etiketlerle, 20 tekrarın ortalaması", "0,274"],
    ["Karıştırılmış etiketlerle, 20 tekrarın en iyisi", "0,613"],
    ["Şans düzeyi (hep en sık sınıfı söylemek)", "0,324"],
    ["Permütasyon p değeri", "0,048 (20 tekrarla elde edilebilecek en küçük değer: 1/21)"],
], [9.0, 7.6])
P("Karıştırılmış etiketlerle başarı şansın da altına iner; gerçek etiketlerle elde edilen 0,931'e hiçbir tekrar "
  "yaklaşmaz. **Sonuç: veri sızıntısı yoktur; model bakış, baş ve göz ölçümlerinden gerçekten öğrenmektedir.**")

H("Temiz ve canlıya benzer pencereler", 3)
P("Kayıtta her etiket değişiminden sonraki hazırlık süresi kaydedilmez ve bölüm sonu 1,5 sn kırpılır. Bu yüzden veri "
  "setindeki 57 etiket değişiminin hepsinde en az **3,2 sn** boşluk vardır ve pencere 1 sn'den uzun boşlukta sıfırlandığı "
  "için değerlendirilen hiçbir pencere iki farklı etiketi birlikte içermez (**temiz** pencere). Canlı kullanımda ise "
  "kişi durum değiştirdiğinde pencere bir süre iki durumu birlikte görür. **Canlıya benzer** puanlamada aynı modeller, "
  "etiket değişimlerinde sıfırlanmayan (yalnızca yeni oturumda sıfırlanan) pencerelerle ölçülmüştür. Bu da bir üst "
  "sınırdır: kişinin hareket ettiği gerçek geçiş anları veride hiç yoktur.")
CAP("Pencere uzunluğuna göre doğruluk: temiz ve canlıya benzer puanlama (16 geliştirme kişisi)")
T(["Pencere", "Temiz", "Canlıya benzer", "Canlıya benzer, KISI_YOK hariç", "Kişi başı ortalama [%95 GA]"], [
    ["tek kare", "0,876", "0,876", "0,859", "0,882 [0,837–0,923]"],
    ["1 sn", "0,916", "0,912", "0,904", "0,913 [0,877–0,947]"],
    ["**2 sn (C2sn)**", "**0,931**", "**0,921**", "**0,921**", "**0,923 [0,897–0,948]**"],
    ["5 sn", "0,956", "0,930", "0,947", "0,932 [0,915–0,948]"],
], [2.6, 2.0, 2.8, 4.2, 5.0])
P("Güven aralığı (GA), kişiler üzerinden 10.000 kez yeniden örnekleme (bootstrap) ile hesaplanmıştır. Canlıya benzer "
  "puanlamada pencere uzadıkça kayıp büyür (2 sn: −1,0 puan; 5 sn: −2,6 puan), çünkü uzun pencere durum değişiminden "
  "sonra eski durumu daha uzun süre görür.")

H("Pencere farkları anlamlı mı? (Wilcoxon testi)", 3)
P("Her kişi için bir doğruluk değeri hesaplanır ve iki pencere **aynı kişiler üzerinde** eşleştirilmiş Wilcoxon işaretli "
  "sıralar testiyle karşılaştırılır. Birim satır değil kişidir; böylece aynı kişinin birbirine çok benzeyen binlerce "
  "satırı farkı yapay olarak anlamlı göstermez (n = 16).")
CAP("Pencereler arası eşleştirilmiş Wilcoxon testi (kişi bazında, n = 16)")
T(["Karşılaştırma", "Puanlama", "Ortalama fark", "Daha iyi / kötü / eşit kişi", "p", "Yorum"], [
    ["1 sn – tek kare", "temiz", "+3,6 puan", "12 / 4 / 0", "0,003", "anlamlı"],
    ["2 sn – 1 sn", "temiz", "+1,6 puan", "11 / 4 / 1", "0,053", "sınırda"],
    ["5 sn – 2 sn", "temiz", "+2,7 puan", "11 / 4 / 1", "0,041", "anlamlı"],
    ["1 sn – tek kare", "canlıya benzer", "+3,1 puan", "11 / 4 / 1", "0,012", "anlamlı"],
    ["**2 sn – 1 sn**", "canlıya benzer", "+1,0 puan", "10 / 6 / 0", "0,323", "anlamlı değil"],
    ["5 sn – 2 sn", "canlıya benzer", "+0,9 puan", "7 / 9 / 0", "0,782", "anlamlı değil"],
], [3.0, 2.6, 2.4, 3.6, 1.4, 2.6])
P("Zaman penceresi kullanmak tek kareye göre kesin olarak daha iyidir. Pencereler kendi aralarında ise canlıya benzer "
  "koşullarda istatistiksel olarak ayırt edilemez; 2 sn her ölçümde 1 sn'den biraz öndedir.")
CAP("Kişi başı canlıya benzer doğruluk (16 geliştirme kişisi)")
_kisi = ["K002", "K003", "K006", "K007", "K008", "K009", "K010", "K011", "K013", "K015", "K016", "K017", "K018",
         "K019", "K020", "K021"]
_pp = {"tek kare": [0.80, 0.92, 0.98, 0.99, 0.90, 0.83, 0.69, 0.88, 0.97, 0.92, 0.94, 0.86, 0.97, 0.92, 0.71, 0.83],
       "1 sn": [0.82, 0.95, 0.99, 0.99, 0.89, 0.85, 0.77, 0.94, 0.98, 0.97, 0.93, 0.97, 0.99, 0.92, 0.84, 0.82],
       "2 sn": [0.88, 0.95, 0.98, 0.99, 0.85, 0.87, 0.83, 0.93, 0.95, 0.98, 0.95, 0.98, 0.98, 0.92, 0.88, 0.85],
       "5 sn": [0.90, 0.94, 0.95, 0.97, 0.95, 0.90, 0.91, 0.84, 0.93, 0.98, 0.93, 0.96, 0.96, 0.92, 0.91, 0.96]}
T(["Kişi"] + list(_pp), [[k] + [f"{_pp[w][i]:.2f}".replace(".", ",") for w in _pp] for i, k in enumerate(_kisi)],
  [3.0, 3.4, 3.4, 3.4, 3.4])
P("Kişiler arası fark, pencereler arası farktan büyüktür: tek karede K010 %69, K007 %99. Pencere en çok zor kişilere "
  "yardım eder (K010: %69 → %83 → %91).")

H("İç içe çapraz doğrulama: seçim iyimserliği", 3)
P("Pencere uzunluğu, doğruluğu raporlanan **aynı kişilerin** doğrulama sonuçlarına bakılarak seçilmiştir. Birkaç seçenekten "
  "en iyisini aynı veride seçmek kazananı olduğundan iyi gösterebilir. İç içe çapraz doğrulamada dış döngü kişilerin bir "
  "grubunu ayırır; iç döngü yalnızca **kalan kişilerle** dört pencereyi (tek kare, 1, 2, 5 sn) karşılaştırıp en iyisini "
  "seçer; seçilen pencere ayrılan kişilerde ölçülür. Ayrılan kişiler seçimi hiç etkilemediği için bu, \"pencereyi "
  "doğrulamayla seç, sonra kullan\" sürecinin dürüst tahminidir. Kişi bölmesi 5 farklı rastgele tohumla tekrarlanmıştır "
  "(dış 4 × iç 3 kat).")
CAP("İç içe çapraz doğrulama (5 tekrarın ortalaması, parantezde aralık)")
T(["", "Temiz puanlama", "Canlıya benzer puanlama"], [
    ["Sabit 2 sn (C2sn)", "0,931 (0,927–0,939)", "0,921 (0,916–0,929)"],
    ["4 pencerenin en iyisi (iyimser)", "0,954 (0,949–0,961)", "0,928 (0,922–0,935)"],
    ["İç içe, temiz doğrulamaya göre seçim (dürüst)", "0,953 (0,949–0,961)", "0,927 (0,922–0,935)"],
    ["**Seçim iyimserliği**", "**+0,1 puan**", "**+0,0 puan**"],
], [6.6, 5.0, 5.0])
P("Seçimden kaynaklanan şişme yok denecek kadar azdır (13 kişilik ilk sürümde +0,6–0,7 puandı; kişi sayısı arttıkça "
  "kapandı). Saf doğruluğa göre seçim hep 5 sn'yi seçer. 2 sn ise doğruluk ile tepki gecikmesi arasındaki denge için "
  "bilerek seçilmiştir (bölüm 10.4): 5 sn bazı geçişlerde 5 sn geç kalır.")

H("Test kişileri ve 1 sn / 2 sn kararı", 3)
CAP("Sabit test kişileri (K001, K005, K014), son model tüm geliştirme kişileriyle eğitildi")
T(["Pencere", "Temiz", "Canlıya benzer", "K001", "K005", "K014", "Ortalama tepki gecikmesi"], [
    ["1 sn", "0,985", "0,981", "0,98", "0,98", "0,98", "0,7 sn"],
    ["**2 sn (C2sn)**", "**0,994**", "**0,984**", "0,98", "0,98", "0,99", "1,1 sn"],
], [2.8, 1.8, 2.6, 1.6, 1.6, 1.6, 4.6])
P("İlk sürümde (13 kişi) 2 sn ile 1 sn eşit bulunmuş ve daha hızlı tepki verdiği için 1 sn önerilmişti. 19 kişide 2 sn "
  "her ölçümde 1 sn'den biraz daha iyidir (fark anlamlı değil); 1 sn'nin tek kazancı ~0,4 sn daha hızlı tepkidir. "
  "Bu yüzden **canlı sistem 2 sn'de bırakılmıştır.**")
NOTE("**Özet:** Veri sızıntısı yoktur ve pencere seçimi sonucu şişirmemiştir. Kişi bazında doğrulamada bulunan %93,1 "
     "gerçektir. Canlı kullanıma benzer koşullarda yeni bir kişide beklenen doğruluk **~%92**'dir (kişiler arası %95 "
     "güven aralığı %90–95). Test kişilerinde görülen %99,4, bu üç kişinin kolay olmasından kaynaklanır; genel başarı "
     "olarak %92–93 rakamı kullanılmalıdır. **Ölçülemeyenler:** kişinin hareket ettiği gerçek geçiş anları, Raspberry Pi "
     "kamerasının konumu ve hızı, oynanmış değil doğal davranış ve etiket hataları. Bunları yalnızca gerçek kullanımın "
     "kaydı ölçebilir.", "E2F0D9")

# ================================================================ 11
H("11. Geliştirme sürecinde karşılaşılan sorunlar ve çözümleri")
T(["Sorun", "Neden", "Çözüm"], [
    ["Kamera açılışta takılıyor / siyah kare", "Kamerayı kullanan süreç zorla kapatılınca sürücü kilitleniyor",
     "Aygıt Yöneticisi'nden kaldırıp yeniden başlatma; programdan her zaman q/ESC ile çıkış; siyah/donmuş kare tespiti"],
    ["Ekranın sağ yarısına bakmak \"sağa bakıyor\" sayılıyordu", "3 sn tek noktalı kalibrasyon (baş hafif sola dönük, yaw_ratio = 0,163) ve dar ±0,12 eşik",
     "Önce 4 noktalı, sonra 30 sn ekran + klavye taraması; yüzdelik + pay ile bölge"],
    ["Yalnızca gözle yana bakmanın kaçırılması", "Karar yalnızca baş yönüne dayanıyordu", "İris tabanlı göz açısı; bakış = baş + göz"],
    ["Ekrana/klavyeye bakarken ara ara kızgın yüz", "İris titreşimi, dar paylar", "Göz açısı yumuşatma, paylar 5° → 7°; etiketi insan verir"],
    ["Etiketlerin güvenilirliği", "Kural sistemi hata yapabilir", "Etiketi insan verir (etiket paneli); geçiş tamponları; .9. ile silme"],
    ["Rakam tuşlarına yanlışlıkla basma", "Kişi çalışırken yazı yazıyor", "Nokta–rakam–nokta kombinasyonu + önceki karakter kuralı"],
    ["Kişi başını tamamen çevirince \"kişi yok\"", "Yüz bulunamıyor", "YOLO kişi tespiti → YUZ_DONUK (dikkat dağınık)"],
    ["Arka plandaki insanların sayılması", "Kayıtlar sınıfta yapıldı; YOLO arkadaki kişileri de buluyordu", "Katılımcı filtresi (yüz içeren / büyük ve ortadaki kutu), yakındaki telefonlar"],
], [4.4, 5.2, 7.0])

# ================================================================ 12
H("12. Sınırlılıklar")
B([
    "Klavyeye bakmak odaklı sayıldığından, klavye hizasında tutulan telefon yalnızca YOLO telefonu görürse ayırt edilir.",
    "YOLO11n COCO ile eğitilmiştir; elde kısmen kapalı ya da kenardan görünen telefonları kaçırabilir. Telefon "
    "tespiti gerçek telefon görüntüleriyle henüz ölçülmemiştir.",
    "640×480'de göz yalnızca ~35–40 px genişliğindedir; irisin 1 piksellik kayması ≈ 3,6° göz açısına karşılık gelir, bu yüzden göz açısı gürültülüdür. Gözlük yansımaları iris tespitini bozabilir.",
    "Bakış = baş + göz toplamı birinci dereceden bir yaklaşımdır; kamera–ekran geometrisi açıkça modellenmez, "
    "kişiye özel kalibrasyonla telafi edilir.",
    "EYE_GAIN = 2,5 anatomik ortalamaya dayanır; kişiden kişiye değişir.",
    "Sistem Raspberry Pi üzerinde henüz test edilmemiştir.",
    "Veri seti küçüktür (19 kişi, 6.604 fotoğraf, 19.186 ölçüm satırı); kişi başı süreler kısa ve farklıdır. Sonuçlar katılımcı sayısı arttıkça değişebilir.",
    "Kayıtta geçiş anları atıldığı için değerlendirme canlı kullanımdan biraz kolaydır; canlıya benzer puanlamada C2sn "
    "%93,1 yerine %92,1 verir (bölüm 10.10). Gerçek geçişler ve doğal (oynanmamış) davranış ölçülmemiştir.",
    "Model B'de yüzün yeri MediaPipe landmark'larından alınır; tamamen klasik bir konumlandırma (Haar + LBF landmark) karşılaştırılmamıştır.",
    "Hiperparametre araması yapılmamıştır.",
    "Elle etiketler de insan hatası içerebilir (geç basma); geçiş tamponları bunu azaltır ama tamamen gidermez.",
])

# ================================================================ 13
H("13. Etik ve kişisel veriler")
B([
    "Kayıtlar katılımcıların yüz görüntülerini içerir; bu kişisel veridir (KVKK). Her katılımcıdan **yazılı onam** "
    "alınır; verinin ders projesi kapsamında kullanılacağı açıklanır.",
    "Dosyalarda isim yerine **K001, K002 …** kodları kullanılır; kod–isim eşleşmesi ayrı ve güvenli tutulur.",
    "Etiket panelindeki klavye dinleyicisi yalnızca son birkaç tuşu bellekte tutar; yazılanlar kaydedilmez.",
    "Katılımcı istediğinde verisi silinebilir (`veri_yonet.py sil`).",
    "Hazır veri setlerinin çoğu yalnızca akademik/ticari olmayan kullanıma açıktır; kullanılırsa kaynak gösterilmelidir.",
])

# ================================================================ 14
H("14. Sonuç ve gelecek çalışmalar")
P("Tek kameralı, gerçek zamanlı bir odak takip sistemi; MediaPipe ile yüz/iris landmark çıkarımı, geometrik baş "
  "ve göz açısı hesabı, YOLO11n ile telefon ve kişi tespiti, kişiye özel kalibrasyon ve kural tabanlı karar "
  "katmanıyla gerçekleştirilmiştir. Yüksek doğrulukta elle etiketli veri toplamak için yanlış tetiklenmeye "
  "dayanıklı bir etiket paneli ve geri alınabilir bir veri yönetim düzeni geliştirilmiştir. Toplanan veriyle klasik "
  "görüntü işleme, MediaPipe öznitelikleri ve CNN tabanlı üç öğrenen model kişi bazında karşılaştırılmıştır "
  "(bölüm 10).")
N([
    "Katılımcı sayısını artırıp modelleri yeniden eğitmek (`4_MODEL_EGIT.bat`).",
    "C2sn modelinin Raspberry Pi 5 üzerinde hızını ölçmek ve gerçek kullanımın (doğal davranış, gerçek geçişler) "
    "kaydıyla doğruluğunu ölçmek.",
    "YOLO'nun telefon için ince ayarı (kendi telefon görüntülerimizle).",
    "Daha yüksek çözünürlük veya göz bölgesi kırpıntısıyla daha hassas bakış tahmini.",
])

# ================================================================ KAYNAKLAR
H("Kaynaklar")
for i, ref in enumerate([
    "Kartynnik, Y., Ablavatski, A., Grishchenko, I., Grundmann, M. (2019). Real-time Facial Surface Geometry from Monocular Video on Mobile GPUs. arXiv:1907.06724.",
    "Ablavatski, A., Vakunov, A., Grishchenko, I., Raveendran, K., Zhdanovich, M. (2020). Real-time Pupil Tracking from Monocular Video for Digital Puppetry. arXiv:2006.11341.",
    "Bazarevsky, V., Kartynnik, Y., Vakunov, A., Raveendran, K., Grundmann, M. (2019). BlazeFace: Sub-millisecond Neural Face Detection on Mobile GPUs. arXiv:1907.05047.",
    "Redmon, J., Divvala, S., Girshick, R., Farhadi, A. (2016). You Only Look Once: Unified, Real-Time Object Detection. CVPR.",
    "Jocher, G., Qiu, J. (2024). Ultralytics YOLO11. https://github.com/ultralytics/ultralytics",
    "Lin, T.-Y. vd. (2014). Microsoft COCO: Common Objects in Context. ECCV.",
    "Fanelli, G., Dantone, M., Gall, J., Fossati, A., Van Gool, L. (2013). Random Forests for Real Time 3D Face Analysis. IJCV (BIWI Kinect Head Pose).",
    "Zhang, X., Sugano, Y., Fritz, M., Bulling, A. (2017). It's Written All Over Your Face: Full-Face Appearance-Based Gaze Estimation. CVPRW (MPIIFaceGaze).",
    "Ghoddoosian, R., Galib, M., Athitsos, V. (2019). A Realistic Dataset and Baseline Temporal Model for Early Drowsiness Detection. CVPRW (UTA-RLDD).",
    "Gupta, A., D'Cunha, A., Awasthi, K., Balasubramanian, V. (2016). DAiSEE: Towards User Engagement Recognition in the Wild. arXiv:1609.01885.",
    "Google. MediaPipe Face Landmarker — Tasks API dokümantasyonu. https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker",
    "OpenCV. https://opencv.org",
    "Viola, P., Jones, M. (2001). Rapid Object Detection using a Boosted Cascade of Simple Features. CVPR.",
    "Dalal, N., Triggs, B. (2005). Histograms of Oriented Gradients for Human Detection. CVPR.",
    "Ojala, T., Pietikäinen, M., Mäenpää, T. (2002). Multiresolution Gray-Scale and Rotation Invariant Texture Classification with Local Binary Patterns. IEEE TPAMI.",
    "Otsu, N. (1979). A Threshold Selection Method from Gray-Level Histograms. IEEE Trans. SMC.",
    "Zuiderveld, K. (1994). Contrast Limited Adaptive Histogram Equalization. Graphics Gems IV.",
    "Soukupová, T., Čech, J. (2016). Real-Time Eye Blink Detection using Facial Landmarks. CVWW.",
    "Cortes, C., Vapnik, V. (1995). Support-Vector Networks. Machine Learning.",
    "Breiman, L. (2001). Random Forests. Machine Learning.",
    "Howard, A. vd. (2019). Searching for MobileNetV3. ICCV.",
    "Deng, J. vd. (2009). ImageNet: A Large-Scale Hierarchical Image Database. CVPR.",
    "Pedregosa, F. vd. (2011). Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, 12, 2825–2830.",
    "Wilcoxon, F. (1945). Individual Comparisons by Ranking Methods. Biometrics Bulletin, 1(6), 80–83.",
    "Efron, B. (1979). Bootstrap Methods: Another Look at the Jackknife. The Annals of Statistics, 7(1), 1–26.",
    "Ojala, M., Garriga, G. C. (2010). Permutation Tests for Studying Classifier Performance. Journal of Machine Learning Research, 11, 1833–1863.",
    "Varma, S., Simon, R. (2006). Bias in Error Estimation When Using Cross-Validation for Model Selection. BMC Bioinformatics, 7, 91.",
    "Cawley, G. C., Talbot, N. L. C. (2010). On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation. Journal of Machine Learning Research, 11, 2079–2107.",
]):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.8)
    p.paragraph_format.first_line_indent = Cm(-0.8)
    p.paragraph_format.space_after = Pt(3)
    p.add_run(f"[{i + 1}] ").bold = True
    p.add_run(ref)

# ================================================================ EKLER
PAGEBREAK()
H("Ek A. Parametreler (config.py)")
T(["Parametre", "Değer", "Açıklama"], [
    ["FRAME_WIDTH × FRAME_HEIGHT", "640 × 480", "Kamera çözünürlüğü"],
    ["CALIBRATION_SECONDS / SETTLE", "30 sn / 1 sn", "Tarama süresi / atılan ilk süre"],
    ["CALIBRATION_TRIM_PERCENT", "1", "Uçlardan atılan yüzde"],
    ["GAZE_YAW/PITCH_MARGIN_DEG", "7° / 7°", "Bakış payları"],
    ["GAZE_MIN_HALF_WIDTH_DEG", "8°", "En dar bakış yarı genişliği"],
    ["HEAD_YAW/PITCH_MARGIN_DEG", "12° / 12°", "Baş payları"],
    ["HEAD_MIN_HALF_WIDTH_DEG", "15°", "En dar baş yarı genişliği"],
    ["EYE_GAIN / EYE_V_NEUTRAL / EYE_SMOOTH", "2,5 / −0,03 / 0,5", "İris → açı; dikey nötr; yumuşatma"],
    ["EYE_CLOSED_THRESHOLD / SLEEP_SECONDS", "0,55 / 1,5 sn", "Uyuklama"],
    ["EYE_LOOK_DOWN_THRESHOLD / MARGIN", "0,55 / 0,15", "Gözle aşağı bakma"],
    ["ABSENT_SECONDS", "2 sn", "Kişi yok kararı"],
    ["SMOOTH_WINDOW_SEC", "1 sn", "Çoğunluk oylaması penceresi"],
    ["YOLO_IMGSZ / MIN_CONF / EVERY_SEC / MAX_AGE", "320 / 0,30 / 0,25 sn / 1,5 sn", "YOLO çalışma ayarları"],
    ["PHONE_CONF", "0,45", "Telefon kuralı eşiği"],
    ["PERSON_MIN_AREA_FRAC / PERSON_CENTER_RANGE / PHONE_NEAR_MARGIN", "0,20 / 0,20–0,80 / 0,25", "Katılımcı filtresi"],
    ["LOG_HZ / COLLECT_IMAGE_EVERY_SEC", "5 Hz / 0,5 sn", "Kayıt sıklıkları"],
    ["PANEL_COMBO_TIMEOUT_SEC / PREV_CHAR_SEC", "2 sn / 1 sn", "Kombinasyon kuralları"],
    ["PANEL_TAIL_TRIM_SEC", "1,5 sn", "Bölüm sonunda atılan süre"],
    ["PANEL hazırlık süreleri", ".1. 1,5 · .2. 1,5 · .3. 2 · .4. 4 sn", "Komut sonrası kaydedilmeyen süre"],
], [6.6, 4.4, 5.6])
H("Ek B. Kullanılan MediaPipe landmark indeksleri")
T(["Nokta", "İndeks"], [
    ["Burun ucu", "1"], ["Yanaklar (yüz genişliği)", "234, 454"], ["Alın / çene", "10, 152"],
    ["Sağ göz köşeleri", "33, 133"], ["Sol göz köşeleri", "362, 263"],
    ["İris noktaları", "468–472 ve 473–477 (merkez: 468, 473)"],
], [8.0, 8.6])
H("Ek C. Kaynak kod")
P("Projenin tüm kaynak kodları proje klasöründedir; tek dosyada toplu hali `claude_devam/01_KAYNAK_KODLAR.md`. "
  "Kullanım adımları ayrıca `Odak_Buddy_Kullanim_ve_Kayit_Kilavuzu.docx` dosyasındadır.")


# alt bilgi: sayfa numarasi
for s in doc.sections:
    fp = s.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("Odak Buddy – Proje Raporu  ·  sayfa ")
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
    run = fp.add_run()
    run.font.size = Pt(9)
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)

# Word "Uyumluluk Modu"nda acmasin (Word 2013+ modu)
settings = doc.settings.element
compat = settings.find(qn("w:compat"))
if compat is None:
    compat = OxmlElement("w:compat")
    settings.append(compat)
for cs in compat.findall(qn("w:compatSetting")):
    if cs.get(qn("w:name")) == "compatibilityMode":
        compat.remove(cs)
cs = OxmlElement("w:compatSetting")
for k, v in (("w:name", "compatibilityMode"), ("w:uri", "http://schemas.microsoft.com/office/word"),
             ("w:val", "15")):
    cs.set(qn(k), v)
compat.append(cs)
doc.save(OUT)
print("kaydedildi:", OUT)
