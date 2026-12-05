"""Odak Buddy HOCAYA ANLATIM REHBERI (.docx) uretir: yontemlerin sade anlatimi, sorular, sunum akisi.

Kullanim (proje klasorunde):  python claude_devam/rehber_olustur.py
Word'de kilavuz aciksa once kapat.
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
    Path(__file__).resolve().parent.parent / "Odak_Buddy_Hocaya_Anlatim_Rehberi.docx")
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



# ---- rehber_olustur.py icerik bolumu ----
import json as _json
from docx.shared import Cm as _Cm
_RD = Path(__file__).resolve().parent.parent
_G = Path(__file__).resolve().parent / "rapor_gorseller"
_fig = [0]
NAMES = {"A": "A. Kurallar", "B": "B. Klasik GI + SVM", "BK": "B+K (kalibrasyonlu)",
         "C": "C. MediaPipe + RF", "CK": "C+K (kalibrasyonlu)", "D": "D. CNN (MobileNetV3)"}
results = {}
for _k in NAMES:
    _p = _RD / "egitim" / "sonuclar" / f"metrikler_{_k}.json"
    if _p.exists():
        _d = _json.loads(_p.read_text(encoding="utf-8"))
        if "cv" in _d and _d["cv"].get("n", 0) > 1000:   # tamamlanmamis (deneme) egitimleri gosterme
            results[_k] = _d
_tp = _RD / "egitim" / "veri" / "test_kisileri.json"
TEST_PEOPLE = _json.loads(_tp.read_text(encoding="utf-8"))["test_kisileri"] if _tp.exists() else []
_oz = _RD / "egitim" / "veri" / "ozet.json"
OZ = _json.loads(_oz.read_text(encoding="utf-8")) if _oz.exists() else {}


def PAGEBREAK():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def IMG(path, w, caption):
    path = Path(path)
    if not path.exists():
        return
    doc.add_picture(str(path), width=_Cm(w))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    _fig[0] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"Şekil {_fig[0]}. {caption}")
    r.italic = True
    r.font.size = Pt(9.5)


def YONTEM(baslik, ne, nasil, nerede, bizde, soru=None, kod=None):
    """Her yontem icin ayni kalip."""
    H(baslik, 2)
    p = doc.add_paragraph()
    rich(p, "**Ne?** " + ne)
    p = doc.add_paragraph()
    rich(p, "**Nasıl çalışır?** " + nasil)
    p = doc.add_paragraph()
    rich(p, "**Projede nerede, neden?** " + nerede)
    p = doc.add_paragraph()
    rich(p, "**Bizde ne çıktı?** " + bizde)
    if kod:
        p = doc.add_paragraph()
        rich(p, "**Kodda:** " + kod)
    if soru:
        NOTE("**Hoca sorarsa:** " + soru, "E2F0D9")


# ================================================================ KAPAK
p = doc.add_paragraph(style="Title")
p.add_run("Odak Buddy — Hocaya Anlatım Rehberi")
p = doc.add_paragraph()
r = p.add_run("Neyi, neden, nasıl yaptık? Sade anlatım, sık sorulan sorular ve sunum akışı")
r.font.size = Pt(14)
r.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
P("Bu rehber, projeyi sunarken ve hocanın sorularını cevaplarken kullanman için hazırlandı. Teknik ayrıntılar ve "
  "kaynaklar **proje raporunda**, kullanım adımları **kullanım kılavuzunda**. Burada amaç her şeyi **kendi "
  "cümlelerinle anlatabilmen**. Her yöntem aynı kalıpla anlatılıyor: Ne? → Nasıl çalışır? → Projede nerede, neden? "
  "→ Bizde ne çıktı? → Hoca sorarsa.")

H("1. Projeyi 1 dakikada anlat")
NOTE("\"Masada bilgisayarla çalışan bir kişinin **dikkatini tek bir kameradan** takip eden bir sistem yaptık. "
     "Sistem her karede yüzü bulup **baş yönünü ve göz bebeklerinin yerini** ölçüyor, buradan kişinin nereye "
     "baktığını hesaplıyor; ayrıca **YOLO** ile görüntüde telefon olup olmadığına bakıyor. Sonuç dört etiketten biri: "
     "**odaklı, dikkat dağınık, aşağı/telefon, kişi yok**; ekranda gülen, kızgın ya da şaşkın bir yüz gösteriliyor. "
     f"Bunun için {len(OZ.get('kisiler', [])) or 16} kişiden kendi **etiketli veri setimizi** topladık "
     f"({OZ.get('n', '') or 'binlerce'} fotoğraf). Aynı veride **klasik görüntü işleme** yöntemleri (CLAHE, Otsu, "
     "morfoloji, HOG, LBP, solvePnP) ile **derin öğrenme** yöntemlerini (MediaPipe öznitelikleri, CNN) karşılaştırdık. "
     "Hedef donanım **Raspberry Pi 5**; bu yüzden modelleri hafif ve hızlı tuttuk.\"", "FFF4CE")

H("2. Sistem adım adım")
N([
    "**Kamera** her saniye ~20–30 kare verir (640×480 piksel).",
    "**MediaPipe** yüzü bulur ve yüzde **478 nokta** (landmark) işaretler: göz köşeleri, burun, dudaklar, iris…",
    "Bu noktalardan **baş yönü** (sağa-sola, aşağı-yukarı açı) ve **göz bebeğinin göz içindeki yeri** hesaplanır; "
    "ikisi toplanınca **bakış yönü** bulunur.",
    "**YOLO** (ayrı çalışan bir nesne bulucu) görüntüde **telefon** ve **kişi** arar.",
    "Program açılırken kişi **30 saniye ekranı ve klavyeyi tarar**; bu sırada \"bu kişi odaklıyken açıları ne\" öğrenilir "
    "(kalibrasyon).",
    "Bir **karar** verilir: kurallarla ya da eğittiğimiz bir modelle → 4 etiketten biri.",
    "Ekranda **yüz ifadesi** gösterilir; kayıt modunda fotoğraf + ölçümler + etiket diske yazılır.",
])
IMG(_G / "sekil1_akis.png", 15.5, "Sistemin akışı.")
IMG(_G / "sekil3_landmark_1.png", 10.5, "Ekranda görülenler: yüz ağı (MediaPipe), iris halkaları, baş yönü (turuncu), "
    "bakış yönü (yeşil), YOLO kişi kutusu (mavi).")

H("3. Temel kavramlar (kısa sözlük)")
T(["Kavram", "Sade anlamı"], [
    ["Piksel / gri ton", "Görüntünün en küçük noktası. Gri tonda her piksel 0 (siyah) – 255 (beyaz) arası tek bir sayıdır."],
    ["Histogram", "Görüntüde her parlaklık değerinden kaç piksel olduğunu gösteren grafik."],
    ["Landmark", "Yüzde önceden tanımlı bir noktanın (ör. sol göz dış köşesi) görüntüdeki konumu."],
    ["Öznitelik (feature)", "Görüntüden çıkarılan, karar vermeye yarayan sayı. Ör. baş açısı, göz açıklığı."],
    ["Sınıflandırıcı", "Özniteliklere bakıp etiketi tahmin eden model (SVM, Random Forest, CNN…)."],
    ["Eğitim / doğrulama / test", "Eğitim: modelin öğrendiği veri. Doğrulama: modelleri karşılaştırdığımız veri. Test: en sonda bir kez bakılan, hiç kullanılmamış veri."],
    ["Aşırı öğrenme (overfitting)", "Modelin eğitim verisini ezberleyip yeni veride kötü çalışması."],
    ["Doğruluk", "Doğru tahmin edilen örneklerin oranı."],
    ["F1 / makro F1", "Bir sınıf için kesinlik ve duyarlılığın dengesi. Makro F1: dört sınıfın F1'inin ortalaması; sınıflar dengesizken doğruluktan adildir."],
    ["Karışıklık matrisi", "Satır: gerçek etiket, sütun: tahmin. Köşegen doğrular, dışı hangi sınıfların karıştığını gösterir."],
    ["CNN", "Evrişimli sinir ağı: görüntüden kendi filtrelerini öğrenen derin öğrenme modeli."],
    ["Transfer öğrenme", "Milyonlarca fotoğrafla önceden eğitilmiş bir ağı alıp kendi verimize uyarlamak."],
    ["ONNX", "Eğitilmiş modelleri farklı programlarda çalıştırmaya yarayan ortak dosya biçimi; Pi'de PyTorch'suz çalışmamızı sağlar."],
], [4.2, 12.4])

PAGEBREAK()
H("4. Yöntemler: ne, nasıl, neden?")
H("4.1 Konumlandırma ve geometri", 1)
YONTEM("MediaPipe Face Landmarker",
       "Google'ın hazır yüz modeli. Görüntüdeki yüzü bulup 478 noktasının yerini, yüz ifadesi katsayılarını "
       "(blendshape, ör. göz kırpma) ve başın 3B dönüşünü verir.",
       "İki aşamalı: önce küçük bir ağ (BlazeFace) yüzün nerede olduğunu bulur, sonra ikinci bir ağ o bölgede 478 "
       "noktanın koordinatlarını tahmin eder (regresyon). Video modunda bir sonraki karede yüzü takip eder, her karede "
       "baştan aramaz.",
       "Sistemin \"gözleri\". Baş açısı, iris konumu, göz kırpma; hepsi bu noktalardan hesaplanıyor. Telefon ve Pi gibi "
       "zayıf cihazlar için tasarlandığından seçtik.",
       "Bu bilgisayarda bir kare ~15 ms. Her kaydedilen fotoğrafın 478 noktası `.npy` dosyası olarak saklanıyor.",
       "\"MediaPipe bir derin öğrenme modeli; biz onu **yüzün yerini ve noktalarını bulmak** için kullandık. Asıl "
       "karar verme kısmında hem kendi kurallarımızı hem de kendi eğittiğimiz modelleri kullandık; ayrıca aynı işi "
       "klasik yöntemlerle de yaptık ve karşılaştırdık.\"",
       "`focus_detector.py` → `FocusDetector.process`")
YONTEM("Baş pozu ve solvePnP",
       "Başın sağa-sola (yaw), aşağı-yukarı (pitch) ve yana yatma (roll) açılarını bulmak.",
       "Bir \"ortalama insan yüzünün\" 3B ölçülerini biliyoruz (burun, çene, göz köşeleri, ağız köşeleri, mm cinsinden). "
       "Bu 6 noktanın görüntüdeki yerini de biliyoruz. **solvePnP**, 3B yüzü hangi açıyla döndürürsek kameradaki "
       "görüntüyle en iyi örtüşeceğini hesaplar (iğne deliği kamera modeli). Çıkan dönme matrisinden açılar bulunur.",
       "Klasik modelde (B) baş açısı bu yöntemle hesaplanıyor. MediaPipe de benzer bir dönüşüm matrisi veriyor; ikisini "
       "karşılaştırarak klasik hesabımızı doğruladık.",
       "İlk denemede solvePnP bazen **ayna (yanlış) çözüme** düştü, MediaPipe ile uyum r = 0,38'di. Başlangıç tahmini "
       "(\"yüz kameranın önünde\") verince uyum **r = 0,97** oldu. Bu, klasik geometrinin doğru kurulunca derin "
       "öğrenmeyle neredeyse aynı sonucu verdiğini gösteriyor.",
       "\"r = 0,97 korelasyon katsayısı: iki yöntemin açıları neredeyse birebir aynı yönde değişiyor.\"",
       "`egitim/ozellikler.py` → `head_pose_pnp`")
YONTEM("İristen bakış açısı",
       "Göz bebeğinin göz içinde nerede olduğundan gözün kaç derece döndüğünü bulmak.",
       "İki göz köşesi arasındaki mesafe W, göz bebeğinin ortadan kayması d. Göz bir küre gibi döner; kayma oranı "
       "u = d/W'den açı θ = asin(u · 2,5) hesaplanır (2,5 ≈ göz genişliği 30 mm / göz küresi yarıçapı 12 mm). "
       "**Bakış = baş açısı + göz açısı.**",
       "Baş düzken yalnızca gözle yana bakmayı yakalamak için. Kullanıcı \"asıl gözümü takip etsin\" dediği için eklendi.",
       "640×480'de göz ~25–40 piksel; 1 piksellik kayma ≈ 3,6°. Bu yüzden göz açısı biraz gürültülü, yumuşatma uyguladık.",
       None, "`focus_detector.py` → `_eye_gaze`")
IMG(_G / "sekil2_iris.png", 14.5, "İris kaymasından göz açısı.")
YONTEM("Kişiye özel kalibrasyon",
       "Her açılışta kişinin 30 saniye ekranı ve klavyeyi gözleriyle taraması.",
       "Taramadaki bakış ve baş açılarının %1–%99 aralığı (en uçtaki anlık sapmalar atılır) + birkaç derece pay = "
       "\"odaklı bölge\". Bu bölgenin dışına çıkmak dikkat dağınıklığı sayılır.",
       "Kamera ekranın üstünde, yanında olabilir; insanların oturuşu farklı. Sabit eşikler herkese uymuyor. İlk "
       "testte tek noktalı kalibrasyon yüzünden ekranın sağ yarısı \"sağa bakıyor\" sayılmıştı.",
       "Kural sistemi bu sayede ODAKLI'yı neredeyse hiç kaçırmıyor. Aynı bilgiyi öğrenen modellere de verdik (B+K, C+K); "
       "klasik modele biraz yardım etti, C'ye etmedi.",
       None, "`main.py` → `calibrate`, `state_classifier.py` → `Calibration.from_sweep`")

H("4.2 Klasik görüntü işleme (Model B)", 1)
P("Bu bölüm dersin özü. Model B'de yüzün **yeri** MediaPipe'tan alınıyor; **geri kalan her adım klasik görüntü "
  "işleme**. Aşağıdaki şekil tek bir fotoğraf üzerinde tüm adımları gösteriyor; sunumda bu şekli kullanabilirsin.")
IMG(_RD / "egitim/sonuclar/B_adim_adim.png", 16.5, "Model B'nin görüntü işleme adımları (egitim/adim_adim_gorsel.py).")
YONTEM("Gri tona çevirme ve CLAHE",
       "CLAHE: Kontrast Sınırlı Uyarlamalı Histogram Eşitleme.",
       "Normal histogram eşitleme bütün görüntünün parlaklık dağılımını yayar. CLAHE görüntüyü 8×8 küçük karoya böler, "
       "her karoda ayrı eşitler (gölgeli yarım yüz de düzelir) ve aşırı gürültüyü önlemek için kontrastı bir sınırda "
       "keser (kırpma sınırı 2,0). Ardından 3×3 Gauss bulanıklaştırma küçük gürültüleri yumuşatır.",
       "Kayıtlar sınıf, laboratuvar, ev gibi farklı ışıklarda yapıldı; ışık farkını azaltmak için ilk adım.",
       "Şekildeki 2a → 2b: yüzdeki gölgeler açılıyor, ayrıntılar belirginleşiyor.",
       "\"Neden normal histogram eşitleme değil? Çünkü ışık yüzün bir tarafından geliyorsa global eşitleme bunu "
       "düzeltemez; CLAHE yerel çalıştığı için düzeltir.\"", "`ozellikler.preprocess`")
YONTEM("Afin dönüşümle yüz hizalama",
       "Her yüzü aynı boyuta ve aynı açıya getirmek.",
       "İki göz merkezi bulunur; görüntü döndürülür (gözler yatay olsun), ölçeklenir (göz arası mesafe sabit olsun) ve "
       "kaydırılır (gözler hep aynı piksele gelsin). Sonuç 96×96'lık hizalanmış yüz.",
       "HOG gibi doku öznitelikleri, yüz her fotoğrafta aynı yerde olmazsa anlamsızlaşır.",
       "Şekil adım 4.", None, "`ozellikler.align_face`")
YONTEM("EAR (göz açıklık oranı)",
       "Gözün ne kadar açık olduğunu gösteren tek bir sayı.",
       "Göz çevresindeki 6 noktadan: EAR = (iki dikey mesafenin toplamı) / (2 × yatay mesafe). Göz kapanınca dikey "
       "mesafeler küçülür, EAR 0'a yaklaşır.",
       "Uyuklama ve aşağı bakmayı (göz kapakları iner) yakalamak için.",
       "Ortalama EAR: odaklıyken ~0,24, aşağı bakarken ~0,16.", None, "`ozellikler.eye_aspect_ratio`")
YONTEM("Göz bebeği: maskeleme, Otsu eşikleme, morfoloji, kontur",
       "Göz bölgesindeki en karanlık lekeyi (göz bebeği + iris) bulup merkezini hesaplamak.",
       "1) Göz bölgesi kırpılır, göz konturu dışı **maskelenir** (kaş ve cilt karışmasın). 2) **Otsu** yöntemi, göz "
       "içindeki piksellerin histogramına bakarak \"karanlık\" ve \"aydınlık\" iki grubu en iyi ayıran eşiği otomatik "
       "bulur (iki grubun arasındaki farkı en büyük yapan eşik). 3) Eşiğin altı beyaz yapılır (ikili görüntü). "
       "4) **Morfolojik açma** (aşındır + genişlet) küçük gürültü noktalarını siler, **kapama** (genişlet + aşındır) "
       "lekedeki boşlukları doldurur. 5) En büyük **kontur** (leke sınırı) seçilir, **momentlerinden** ağırlık merkezi "
       "hesaplanır → göz bebeğinin konumu.",
       "Bakış yönünü MediaPipe olmadan, klasik yöntemle ölçmek için.",
       "Her yüzlü karede bir merkez bulundu, ama düşük çözünürlük ve gözlük yüzünden çoğu zaman irisin tamamı + göz kapağı "
       "gölgesi tek leke olarak çıkıyor (şekil adım 10–11). Klasik modelin zayıf kalmasının ana nedeni bu.",
       "\"Neden sabit eşik değil de Otsu? Her kişinin ışığı ve göz rengi farklı; Otsu eşiği her fotoğraf için kendisi "
       "seçiyor.\"", "`ozellikler.find_pupil`")
YONTEM("HOG (Yönlü Gradyan Histogramı)",
       "Bir bölgedeki kenarların hangi yönlerde yoğunlaştığını özetleyen öznitelik.",
       "Her pikselde parlaklığın hangi yönde ve ne kadar değiştiği (gradyan, Sobel ile) bulunur. Görüntü 8×8 hücrelere "
       "bölünür, her hücrede 9 yön kutulu bir histogram çıkarılır; komşu hücreler 16×16 bloklarda normalize edilir (ışığa "
       "dayanıklılık). Sonuç uzun bir sayı vektörü: göz şeridi 756, yüz 1764 sayı.",
       "Göz kapağının, kaşların ve yüz hatlarının şekli bakış yönüne ve göz açıklığına göre değişir; HOG bunu yakalar.",
       "Şekil adım 7 ve 14: çizgiler baskın kenar yönleri.", None, "`ozellikler.features_B` (HOG_EYES, HOG_FACE)")
YONTEM("LBP (Yerel İkili Örüntü)",
       "Dokuyu tanımlayan basit ama güçlü bir öznitelik.",
       "Her piksel 8 komşusuyla karşılaştırılır: komşu daha parlaksa 1, değilse 0 → 8 bitlik bir kod. Bölgedeki kodların "
       "histogramı dokuyu özetler. \"Düzgün\" kodlar (en fazla iki 0↔1 geçişi) ayrı, diğerleri tek kutuda: 59 kutu.",
       "Göz açık/kapalı, iris görünür/görünmez olduğunda göz bölgesinin dokusu değişir.",
       "Her göz için 59 sayı.", None, "`ozellikler.lbp_hist`")
YONTEM("Viola–Jones (Haar cascade)",
       "Klasik yüz bulma yöntemi.",
       "Görüntüde siyah-beyaz dikdörtgen kalıplar (Haar öznitelikleri) hızlıca toplanır (integral görüntü); AdaBoost ile "
       "seçilmiş zayıf sınıflandırıcılar kademeli (cascade) dizilir, yüz olmayan bölgeler erken elenir.",
       "MediaPipe yüzü bulamadığında (baş çok dönük) klasik yöntemle bir kez daha bakmak için.",
       "Yüzsüz karelerin çok azında yüz buldu; çünkü o karelerde gerçekten yüz yoktu ya da çok dönüktü.",
       None, "`ozellikler.features_B` (HAAR)")

H("4.3 Öğrenme yöntemleri", 1)
YONTEM("PCA (Temel Bileşen Analizi)",
       "Çok boyutlu veriyi, bilginin çoğunu koruyarak az boyuta indirmek.",
       "Verinin en çok değiştiği yönler (bileşenler) bulunur; ilk birkaç yön tutulur. HOG'un 1764 sayısı 40 sayıya iner.",
       "Elimizde birkaç bin örnek var ama binlerce öznitelik; bu kadar boyut SVM'i zorlar ve aşırı öğrenmeye yol açar.",
       "B'de HOG göz 40, HOG yüz 40, LBP 20 boyuta; C'de 478 landmark (956 sayı) 20 boyuta indirildi.",
       None, "`egitim/egit_klasik.py` → `model_B`, `model_C`")
YONTEM("SVM (Destek Vektör Makinesi)",
       "İki sınıfı (çok sınıfta ikişer ikişer) birbirinden en geniş payla ayıran sınırı bulan sınıflandırıcı.",
       "Sınır, iki sınıfın en yakın örneklerinden (destek vektörleri) eşit ve en uzak olacak şekilde seçilir. RBF çekirdeği "
       "ile veri dolaylı olarak daha yüksek boyuta taşınır, böylece eğri sınırlar da çizilebilir. C = 10 hatalara ne kadar "
       "tolerans gösterileceğini ayarlar.",
       "Klasik öznitelikler (HOG, LBP, geometrik) için en yerleşik ve güçlü sınıflandırıcılardan biri.",
       "Model B ve B+K.", None, "`model_B`")
YONTEM("Random Forest (Rastgele Orman)",
       "Çok sayıda karar ağacının oylamasıyla karar veren model.",
       "Her ağaç verinin rastgele bir alt örneğiyle ve her dallanmada özniteliklerin rastgele bir alt kümesiyle eğitilir. "
       "Tek ağaç ezberlemeye eğilimlidir, ama yüz ağacın çoğunluk oyu kararlı ve doğrudur.",
       "MediaPipe ölçüleri (açılar, göz skorları) farklı birimlerde ve birbirleriyle etkileşimli; ağaçlar ölçeklemeye "
       "ihtiyaç duymaz ve bu tür veride çok iyi çalışır.",
       "Model C. 400 ağaç denendi ama 100 ağaçla doğruluk aynı, hız 3,5 kat daha iyi (Pi için).",
       None, "`model_C`")
YONTEM("CNN, MobileNetV3 ve transfer öğrenme",
       "Ham fotoğraftan doğrudan etiket tahmin eden derin öğrenme modeli.",
       "Evrişim katmanları görüntü üzerinde küçük filtreler kaydırır; ilk katmanlar kenar ve renk, derin katmanlar "
       "göz, yüz, el gibi kalıpları öğrenir. **MobileNetV3-Small** mobil cihazlar için tasarlanmış küçük bir ağ (~1,5 milyon "
       "parametre). **Transfer öğrenme:** ImageNet'te (1,2 milyon fotoğraf) önceden eğitilmiş ağırlıklarla başlayıp son "
       "katmanı 4 sınıfa göre değiştirdik ve tüm ağı kendi verimizle ince ayarladık. **Veri artırma:** eğitimde "
       "fotoğrafları rastgele çevirme, parlaklığını değiştirme, hafif kaydırma → model ezberlemesin.",
       "Elle öznitelik tasarlamadan, uçtan uca öğrenen yaklaşımı karşılaştırmak için. MediaPipe gerektirmez ve en hızlısı.",
       "Kişi sayısı az olduğunda arka plan, ışık, kıyafet gibi şeylere aşırı uyum sağlama eğiliminde; bazı kişilerde çok "
       "iyi, bazılarında zayıf.",
       "\"Neden sıfırdan eğitmedik? Birkaç bin fotoğraf sıfırdan bir CNN eğitmek için çok az; önceden eğitilmiş ağ "
       "genel görsel bilgiyi zaten biliyor, biz sadece kendi görevimize uyarladık.\"", "`egitim/egit_cnn.py`")

YONTEM("Zaman penceresi (son 2 saniye)",
       "Modele yalnızca o anki ölçümü değil, son birkaç saniyede olanları da göstermek.",
       "Saniyede 5 ölçüm geliyor. Her an için son 10 ölçümün (2 saniye) ortalaması, ne kadar değiştiği (standart sapma) "
       "ve 2 saniye öncesine göre farkı hesaplanıp modele ek bilgi olarak veriliyor. Sadece geçmiş kullanıldığı için canlı "
       "sistemde de çalışır. Ders bağlantısı: 1. hafta \"video analizi: zaman bilgisi neden önemlidir?\"",
       "Dikkat dağınıklığı bir anlık değil, süren bir durum: telefona bakan kişi birkaç saniye bakar. Tek kare bazen "
       "yanıltır (göz kırpma, bir anlık baş hareketi).",
       "Doğruluk %87,9'dan %93,1'e çıktı (testte %99,4). Bedeli: durum değişince model ortalama ~1 saniye geç tepki veriyor "
       "(57 geçişte ölçüldü). 5 saniyelik pencere daha doğru (%95,6) ama ~2–5 saniye geç kalıyor; 2 saniye iyi bir denge.",
       "\"Doğruluk ile tepki hızı arasında bir denge var. Pencere uzadıkça model daha emin ama daha geç karar veriyor. "
       "Bunu ölçüp 2 saniyeyi seçtik.\"",
       "`egitim/deneyler/zamansal_deney.py`, `gecikme_deneyi.py`")

YONTEM("Landmark'lardan anlamlı ölçümler (öznitelik mühendisliği)",
       "478 yüz noktasını modele ham vermek yerine, onlardan dikkatle ilgili birkaç geometrik ölçüm hesaplamak.",
       "9 ölçüm: yüzün görüntüdeki konumu (x, y), **yüz büyüklüğü** (iki göz arası mesafe), yüz oranı (alın–çene / "
       "göz arası), her gözün açıklık oranı (EAR), her gözde irisin dikey yeri, ağız açıklığı. Hepsi noktaların "
       "koordinatlarından basit uzaklık / oran hesabı.",
       "Ham noktalar işe yaramadı çünkü içlerindeki faydalı bilgi kişiye özgü yüz şekliyle karışık; model neye bakacağını "
       "bilemedi. Biz \"neye bakmalı\" bilgisini ölçüm olarak verdik.",
       "Yüz büyüklüğü tek başına %87,4 → %91,0. Neden: baş yana dönünce iki göz görüntüde birbirine yaklaşır, kişi telefona "
       "eğilip geri yaslanınca yüz küçülür. 19 kişinin hepsinde aynı yönde (veri hatası değil). 9 ölçüm + 2 sn pencere: "
       "%94,6. Koşul: kamera aynı uzaklıkta olmalı (Pi kamerası laptop kamerasının yerine konacak).",
       "\"Ham landmark'ları vermek katkı sağlamadı ama onlardan geometrik ölçümler türetince en büyük iyileşmeyi aldık. "
       "Az veride öznitelik mühendisliği belirleyici.\"",
       "`egitim/deneyler/landmark_deneyi.py`")

H("4.4 YOLO ve telefon tespiti", 1)
YONTEM("YOLO11n",
       "Görüntüdeki nesneleri (kişi, telefon…) kutu içine alan nesne tespit ağı.",
       "Görüntüyü tek seferde işler (You Only Look Once): her bölge için \"burada hangi nesne var, kutusu nerede\" tahmin "
       "edilir. Aynı nesneye ait üst üste binen kutular **NMS** (Non-Maximum Suppression) ile tek kutuya indirilir. "
       "COCO veri setiyle (80 sınıf) eğitilmiş hazır modeli kullandık; sadece 'person' ve 'cell phone' sınıflarına baktık.",
       "Telefona bakmayı kesin olarak yakalamak (görüntüde telefon varsa) ve \"yüz görünmüyor ama kişi orada\" durumunu "
       "\"kişi yok\"tan ayırmak.",
       "Telefonun göründüğü kayıtlarda telefonu %60–100 oranında buldu. Telefon kameranın en altında ya da yanda tutulunca "
       "kaçırabiliyor.",
       "\"Katılımcı filtresi: sınıfta arkada başka insanlar vardı. Yüzü içeren ya da görüntünün ortasında ve büyük olan "
       "kişi kutusunu katılımcı saydık; telefonu da sadece katılımcının yanındaysa saydık. Eşikleri kendi verimize göre "
       "seçtik: katılımcı görüntünün %41–88'ini, arkadakiler en fazla %16'sını kaplıyordu.\"",
       "`phone_detector.py`, `focus_detector.select_participant`")
YONTEM("ONNX ve OpenCV DNN (Raspberry Pi için)",
       "Eğitilmiş modelleri PyTorch olmadan çalıştırmak.",
       "Model ONNX dosyasına aktarılır; OpenCV'nin DNN modülü bu dosyayı okuyup çalıştırır. YOLO için görüntü oranı "
       "korunarak 320×320'ye sığdırılır (letterbox), çıktı kutulara çevrilir, NMS uygulanır.",
       "Pi 5'in 4 GB belleğinde PyTorch tek başına ~1 GB tutar. ONNX ile bu yük ortadan kalkar.",
       "YOLO: ultralytics ile %95–100 aynı sonuç, 3 kat hızlı. CNN: PyTorch ile birebir aynı çıktı (fark 0,00001).",
       None, "`phone_detector.OnnxYolo`")

PAGEBREAK()
H("5. Veri setini nasıl topladık?")
B([
    "**Etiketler insan tarafından** verildi, programın tahmini sadece karşılaştırma için kaydedildi.",
    "**Etiket paneli:** kişi .1. .2. .3. .4. yazarak durumunu söylüyor. Nokta–rakam–nokta kombinasyonu, çalışırken "
    "yanlışlıkla rakama basılınca etiketin değişmesini önlüyor; tuşlar her pencerede dinleniyor.",
    "**Geçiş temizliği:** etiket değişince ilk 1,5–4 saniye kaydedilmiyor (kişi pozisyon alıyor), bölüm bitince son "
    "1,5 saniye atılıyor (kişi bir sonraki komutu yazarken klavyeye bakıyor).",
    "**Kalite kontrol:** her kayıt sonrası fotoğraflar kare kare incelendi; kamera oynatılırken çekilenler, bölüm "
    "sonunda davranışı değişmiş kareler silindi. Kağıda not alma kareleri veri setine alınmadı.",
    "**Deneme / gerçek ayrımı:** kayıtlar önce denemeye kaydedilip kontrol edildi, sonra gerçek veri setine alındı.",
    "**Gizlilik:** isim yerine K001, K002… kodları; katılımcılardan onam.",
])
T(["", "1 ODAKLI", "2 DIKKAT", "3 ASAGI", "4 YOK", "Toplam"],
  [["Fotoğraf"] + [str(OZ.get("etiketler", {}).get(c, "")) for c in ("ODAKLI", "DIKKAT_DAGINIK", "DIKKAT_DAGINIK_ASAGI", "KISI_YOK")] + [str(OZ.get("n", ""))],
   ["Kişi", "", "", "", "", str(len(OZ.get("kisiler", [])))]], [3.0, 2.4, 2.4, 2.4, 2.4, 2.6])

H("6. Eğitim / doğrulama / test: neden böyle böldük?")
B([
    f"**Test seti:** kişilerin %20'si ({', '.join(TEST_PEOPLE) or '3 kişi'}) en başta kenara ayrıldı, model "
    "geliştirirken **hiç** kullanılmadı.",
    "**Doğrulama:** kalan kişiler 4 gruba ayrıldı; her turda 3 grupla eğitip 1 grupla ölçtük. Modelleri bu sonuçlara "
    "göre karşılaştırdık.",
    "**Kişi bazında bölme:** bir kişinin bütün fotoğrafları ya eğitimde ya testte. Neden? Aynı kişinin yarım saniye arayla "
    "çekilen iki fotoğrafı neredeyse aynı; rastgele bölseydik model ezberleyip %98–99 alırdı ama yeni birinde çok "
    "daha kötü çalışırdı. Bizim ölçtüğümüz: **sistem hiç görmediği yeni bir kişide ne kadar başarılı?**",
])
NOTE("**Hoca sorarsa: \"Test sonucu neden doğrulamadan yüksek?\"** \"Test seti rastgele seçilen 3 kişi; bu kişilerin "
     "kayıtları tesadüfen daha temiz çıktı (kurallı sistem bile onlarda çok iyiydi). Az kişiyle bu dalgalanma normal. Bu "
     "yüzden model seçimini 16 kişilik doğrulamaya göre yaptık, testi sadece son kontrol olarak raporladık.\"", "E2F0D9")

H("7. Sonuçlar ve nasıl anlatılır?")
if results:
    T(["Model", "Doğrulama doğruluk", "Doğrulama makro F1", "Test doğruluk"],
      [[NAMES[k], f"{d['cv']['dogruluk']:.3f}", f"{d['cv']['makro_f1']:.3f}", f"{d['test']['dogruluk']:.3f}"]
       for k, d in results.items()], [5.8, 3.6, 3.6, 3.6])
    _best = max(results, key=lambda k: results[k]["cv"]["makro_f1"])
    B([
        f"**En iyi model:** {NAMES[_best]} (doğrulama makro F1 {results[_best]['cv']['makro_f1']:.3f}).",
        "**Klasik görüntü işleme (B)** derin öğrenme tabanlı C'nin gerisinde; nedeni düşük çözünürlükte gözün çok küçük "
        "olması. Ama baş açısını (solvePnP) MediaPipe kadar iyi ölçüyor (r = 0,97).",
        "**Kalibrasyon bilgisi (K)** klasik modele küçük bir katkı sağladı, C'ye sağlamadı. Beklediğimiz iyileşme "
        "çıkmadı, bunu da bir bulgu olarak raporladık.",
        "**En çok karışan:** ODAKLI ↔ ASAGI (klavyeye bakmak ile telefona bakmak). 'Kişi yok' neredeyse hiç karışmıyor.",
        "**Ham 478 yüz noktası bir şey katmadı** (13 ölçümle daha da iyi: %87 ↔ %86), **ama noktalardan türettiğimiz anlamlı ölçümler "
        "çok kattı:** özellikle yüz büyüklüğü tek başına %87,4 → %91,0; 2 sn penceresiyle birlikte %94,6 (bkz. "
        "\"Landmark'lardan anlamlı ölçümler\").",
    ])
IMG(_RD / "egitim/sonuclar/karsilastirma.png", 15, "Modellerin karşılaştırması.")
IMG(_RD / "egitim/sonuclar/karisiklik_matrisleri.png", 16, "Karışıklık matrisleri.")

H("7.1 Canlı sistemde hangi model nerede çalışıyor?", 2)
P("Kameradan gelen her kare sırayla şu adımlardan geçer: **Kamera → MediaPipe (+ YOLO) → 13 ölçüm → 2 sn modeli → yüz.**")
T(["Model", "Ne zaman çalışır", "Ne yapar", "Ekranda / kayıtta"], [
    ["MediaPipe Face Landmarker", "Her karede",
     "Yüzü bulur; 478 nokta, iris, göz kırpma ve aşağı bakma skorları, baş açısı",
     "Yüz ağı, iris, turuncu baş oku, yeşil bakış okları"],
    ["YOLO11n (ONNX)", "Arkada ayrı iş parçacığında, saniyede en fazla 4 kez",
     "Telefon ve kişi arar; yalnızca katılımcıyı sayar (arkadan geçenleri saymaz)",
     "Mavi kutu katılımcı, gri kutu arka plan"],
    ["2 sn modeli (13 ölçüm + son 2 sn, Random Forest)", "Saniyede 5 kez",
     "Son 2 saniyenin ölçümlerinden 4 etiketten birini seçer",
     "Gülen / kızgın / şaşkın yüzü belirler; kayıtta `model_detay` sütunu"],
    ["Kurallar (A)", "Her karede, arkada",
     "30 sn taramadaki sınırlarla karşılaştırır; \"uyukluyor\" uyarısı; model dosyası yoksa yedek karar verici",
     "Kayıtta `etiket` / `detay` sütunları (karşılaştırma için)"],
    ["Laplacian netlik (model değil)", "Kaydedilen her satırda",
     "Görüntünün ne kadar net olduğunu ölçer", "Kayıtta `netlik`; kare incelemede bulanık işareti"],
], [3.6, 3.2, 5.2, 4.4])
P("**Diğer modeller** (B klasik görüntü işleme + SVM, B+K, C tek kare Random Forest, C+K, D CNN) normalde ekrandaki "
  "kararı vermez, ama **sunumda her biri canlı gösterilebilir**. Her modelin kendi klasörü var (`Modeller/`):")
T(["Klasör", "İçinde ne var"], [
    ["Modeller/A_Kurallar", "DENE_A.bat, EGIT.bat, A_Model_Raporu.docx, sonuçlar"],
    ["Modeller/B_Klasik_Goruntu_Isleme", "DENE_B.bat, DENE_BK.bat, EGIT.bat, canli.py, model_B/BK.joblib, B_Model_Raporu.docx, sonuçlar"],
    ["Modeller/C_MediaPipe_RF", "DENE_C.bat, DENE_CK.bat, EGIT.bat, canli.py, model_C/CK.joblib, C_Model_Raporu.docx, sonuçlar"],
    ["Modeller/D_CNN", "DENE_D.bat, EGIT.bat, canli.py, model_D.onnx, D_Model_Raporu.docx, sonuçlar"],
    ["Modeller/C2sn_Zaman_Penceresi", "DENE_C2sn.bat, EGIT.bat, canli.py, model_C2sn.joblib, C2sn_Model_Raporu.docx (canlı model)"],
], [5.6, 11.0])
B([
    "**DENE_*.bat**: çift tıkla → 30 sn tarama → ekrandaki yüzü o model belirler. Ekranın altında modelin adı ve ne kadar "
    "emin olduğu yazar (ör. \"B klasik GI + SVM %98\"). Hiçbir şey kaydedilmez; çıkış ESC / q.",
    "**Model raporu (Word)**: ne, nasıl çalışır, nasıl eğitildi, sonuçlar, karışıklık matrisi, neden bu doğruluk, hocaya "
    "ne denir ve **Ek A'da o modelin bütün kodları**.",
    "**EGIT.bat**: yalnızca o modeli yeniden eğitir, klasörü ve raporu günceller.",
    "Canlı sistemin modelini değiştirmek: `config.py` içinde `KARAR_MODELI = \"C2sn\"` (A, B, BK, C, CK, D da olur).",
])
NOTE("**Sunum önerisi:** Önce DENE_C2sn ile göster, sonra aynı hareketi (başı eğip telefona bakmak, yana bakmak) DENE_B ve "
     "DENE_D ile tekrarla. Hoca farkı kendi gözüyle görür: klasik model başını eline yaslayan kişiyi \"odaklı\" sanabiliyor, "
     "C2sn \"aşağı\" diyor.", "E2EFDA")
NOTE("\"Canlı sistemde MediaPipe yüzü ve bakışı, YOLO telefonu ölçüyor; bu ölçümlerin son 2 saniyesinden Random Forest "
     "karar veriyor. B, C ve D'yi de eğitip karşılaştırdık; en iyisi bu çıktı. İsterseniz her birini canlı açabilirim.\"",
     "FFF4CE")

H("7.2 Bizim modelimiz neden daha iyi? Farkların nedenleri", 2)
P("Hepsi aynı kişiler ve aynı bölmeyle ölçüldü (16 geliştirme kişisinde kişi bazında 4 katlı doğrulama). "
  "Not: 2 sn modeli fotoğrafsız ölçüm veri setinin tüm satırlarında (saniyede 5 satır) ölçüldü; aynı veride tek kare "
  "Random Forest %87,9 verir, yani **farkı yaratan yalnızca zaman bilgisidir.**")
T(["Model", "Doğrulama", "Neden bu sonuç?"], [
    ["2 sn modeli (bizimki)", "%93,1",
     "C'nin bütün avantajları + son 2 saniye. Göz kırpma, bir anlık baş hareketi gibi tek karelik yanıltmalara kanmaz; "
     "telefona birkaç saniye bakmayı net görür. Oynaklık (std) ölçümü kıpırdanmayı da yakalar."],
    ["C (tek kare RF)", "%85,6",
     "Ölçümler MediaPipe'tan geliyor: milyonlarca yüzle eğitilmiş bir ağ, iris ve baş açısını çok doğru ölçüyor. "
     "Random Forest bu ölçümleri birlikte değerlendirip sınırları veriden öğreniyor. Ama tek kareye baktığı için anlık "
     "hareketlerde yanılıyor."],
    ["D (CNN)", "%84,8",
     "Ham fotoğraftan kendisi öğrenmek zorunda; bunun için 16 kişi / ~5.600 fotoğraf hâlâ az (13 kişiyle %81,8 idi, 16 kişiyle %84,8 oldu). Kişinin görünüşünü (saç, "
     "gözlük, arka plan) ezberleme eğiliminde: kişiye göre %61–100 arası değişiyor. 224×168'lik görüntüde göz birkaç "
     "piksel, bu yüzden en zor ayırdığı sınıf yana bakma (DIKKAT F1 0,78). Telefonu ise iyi görüyor (ASAGI F1 0,86)."],
    ["A (kurallar)", "%82,1",
     "Sınırları biz koyduk ve keskin: bakış 1 derece fazla olunca karar değişiyor. Ölçümleri tek tek kontrol ediyor, "
     "birlikte değerlendiremiyor (ör. \"baş biraz eğik + göz aşağı + telefon güveni düşük\"). Kişiye göre tarama yapsa da "
     "sınırlar elle seçilmiş paylara bağlı."],
    ["B (klasik GI + SVM)", "%76,5",
     "Baş açısını (solvePnP) iyi ölçüyor (MediaPipe ile r = 0,97). Zayıf yeri göz: göz bebeğini Otsu eşiklemeyle "
     "bulmak ışığa ve gözlüğe çok duyarlı. HOG/LBP gibi görünüş öznitelikleri de kişiye özgü (yüz şekli, gözlük), "
     "yeni kişiye iyi genellenmiyor. En çok ODAKLI ↔ ASAGI karıştırıyor (ODAKLI F1 0,72)."],
    ["+K (kalibrasyon)", "B'ye +2,0, C'ye 0",
     "B'nin ölçümleri kaba olduğu için kişiye özel referans biraz yardım ediyor. C'nin ölçümleri zaten iyi; Random "
     "Forest kişiler arası farkı kendisi tolere ediyor."],
], [3.2, 2.4, 11.0])
B([
    "**Ana fikir 1 — iyi ölçüm iyi modelden önce gelir:** C ve 2 sn modelinin üstünlüğü büyük ölçüde MediaPipe'ın doğru "
    "ölçümlerinden geliyor. 478 noktayı eklemek bir şey katmadı, hatta biraz düşürdü; 13 doğru ölçüm yetiyor.",
    "**Ana fikir 2 — veri azsa ham pikselden öğrenmek zor:** CNN çok güçlü bir yöntem ama az kişiyle kişileri "
    "ezberliyor. 3 kişi eklenince en çok o iyileşti (+3 puan); daha çok kişiyle (ör. 50+) farkın kapanması beklenir.",
    "**Ana fikir 3 — dikkat zamana yayılan bir durumdur:** tek kare yerine 2 saniyeye bakmak +5,2 puan getirdi. "
    "Bedeli ~1 sn gecikme; bunu ölçüp kabul edilebilir bulduk (5 sn daha doğru ama 2–5 sn geç kalıyor).",
    "**Kurallardan farkı:** kuralları biz yazdık, model ise 19 kişinin elle etiketli verisinden öğrendi; ölçümleri "
    "birlikte değerlendirebildiği için +11 puan.",
])
NOTE("Hoca \"neden sizinki daha iyi?\" derse: \"Üç nedeni var. Birincisi, ölçümleri MediaPipe'ın çok doğru yüz ağından "
     "alıyoruz. İkincisi, kararı elle yazılmış eşikler değil, 19 kişinin etiketli verisinden öğrenen bir Random Forest "
     "veriyor. Üçüncüsü, tek kareye değil son 2 saniyeye bakıyor; dikkat dağınıklığı zamana yayılan bir durum. CNN "
     "fotoğraftan kendi öğrenmeye çalıştığı için bu kadar az veriyle kişileri ezberledi.\"", "FFF4CE")

H("7.3 Sonuçlarımız şişik mi? Bağımsız kontrol", 2)
P("%99,4 gibi yüksek bir rakam görünce hoca ilk olarak \"bir hata mı var?\" diye sorar. Bunu ekip arkadaşımız "
  "bağımsız olarak kontrol etti (`test/leak_check.py`, `test/nested_cv.py`); biz de 19 kişiyle yeniden çalıştırdık. "
  "Testler hiçbir modeli ve veriyi değiştirmez, sadece okur.")
T(["Ne kontrol edildi?", "Nasıl? (basitçe)", "Sonuç"], [
    ["**Sızıntı** var mı? (model cevabı bir açıktan mı öğreniyor?)",
     "Eğitimde etiketleri her kişinin kendi içinde rastgele karıştırdık. Gerçekten öğreniyorsa başarı şansa düşmeli.",
     "%93 → **%27** (şans %32). **Sızıntı yok.**"],
    ["Değerlendirme canlıdan **kolay** mı?",
     "Kayıtta geçiş anları atıldığı için pencere hiç iki durumu birlikte görmüyor. Canlıdaki gibi sıfırlamadan ölçtük.",
     "%93,1 → **%92,1**. Biraz kolaymış, fark 1 puan."],
    ["2 sn'yi aynı kişilere bakıp seçmek sonucu **şişirdi** mi?",
     "İç içe doğrulama: pencereyi yalnızca eğitim kişileriyle seçip, hiç görülmemiş kişilerde ölçtük.",
     "Şişme **~0 puan**."],
    ["Farklar **gerçek** mi, şans mı?",
     "Her kişi için bir doğruluk; aynı kişilerde iki pencereyi Wilcoxon testiyle karşılaştırdık.",
     "Pencere > tek kare kesin. 2 sn ile 1 sn arasındaki fark anlamlı değil."],
], [4.2, 7.4, 5.0])
B([
    "**Dürüst rakam:** yeni bir kişide, canlıya benzer koşullarda **~%92** (kişiler arası %90–95). Test kişilerindeki %99,4, "
    "o üç kişinin kolay olmasından.",
    "**Neden 2 sn'de kaldık?** Arkadaşımız eski veriyle 1 sn'yi önermişti (aynı doğruluk, daha hızlı tepki). 19 kişide "
    "2 sn her ölçümde biraz daha iyi çıktı (%92,1'e karşı %91,2), 1 sn yalnız 0,4 sn daha hızlı. Değiştirmedik.",
    "**Kişiler arası fark, modeller arası farktan büyük:** tek karede bir kişide %69, başka birinde %99. Pencere en çok "
    "zor kişilere yardım ediyor (%69 → %83).",
    "Ayrıntılı tablolar: proje raporu bölüm 10.10 ve `test/SONUC_19_KISI.md`.",
])
NOTE("Hoca \"%99 çok yüksek, hile yok mu?\" derse: \"Kontrol ettik. Etiketleri karıştırınca başarı %27'ye, yani şans "
     "düzeyine düşüyor; demek ki model gerçekten bakıştan öğreniyor. Pencereyi seçerken kendimizi kandırıp kandırmadığımızı "
     "iç içe doğrulamayla ölçtük, şişme sıfır. %99,4 üç kolay test kişisinden; asıl rakamımız yeni bir kişide yaklaşık "
     "%92.\"", "FFF4CE")

H("8. Raspberry Pi 5 (4 GB) için neler yaptık?")
B([
    "YOLO'yu ONNX'e çevirip OpenCV ile çalıştırdık: PyTorch'a gerek yok, 3 kat hızlı.",
    "YOLO'yu ayrı bir iş parçacığında, saniyede en fazla 4 kez çalıştırıyoruz; görüntü takılmıyor.",
    "Random Forest'ı 100 ağaca indirdik (aynı doğruluk, 3,5 kat hızlı).",
    "**Kasmayı ölçtük:** bir karenin süresinin yarıdan fazlası sadece ekrana çizimdi (yüz ağı 13 ms, yüz ifadesi 8,5 ms). "
    "Yüz ağını tek komutla çizip yüz ifadesini bir kez çizip saklayınca kare süresi 36 ms → 24 ms (27 → 41 kare/sn). "
    "Görüntü piksel piksel aynı, doğruluğa etkisi yok (çizim karara girmiyor).",
    "Karar saniyede 5 ölçümle veriliyor: Pi'de kare hızı 10–15'e düşse bile doğruluk bozulmaz, sadece görüntü biraz "
    "daha az akıcı olur. Gerekirse yüz ağı kapatılır (`.6.` / `l`) ya da YOLO saniyede 2'ye indirilir.",
    "CNN zaten küçük (MobileNetV3-Small) ve ONNX olarak kaydediliyor.",
    "Pi'de henüz denemedik; hızların 2–4 kat düşmesi bekleniyor, yine de gerçek zamanlı.",
    "**Kamera:** Pi'ye bir USB webcam (ya da Pi kamera modülü) bağlanır. Laptop kamerası sadece veri toplamak içindi; canlı "
    "sistem her an kameradan gelen görüntüye bakarak karar verir. Farklı kamera biraz farklı görüntü verir (alan kayması), bu "
    "yüzden benzer konuma yerleştirip kısa bir doğrulama kaydı almak gerekir.",
])

PAGEBREAK()
H("9. Hocanın sorabileceği sorular")
for q, a in [
    ("Neden tek kamera? Göz takip cihazı kullanmadınız mı?",
     "Hedefimiz ucuz ve her yerde kurulabilen bir sistem: Raspberry Pi + sıradan kamera. Özel göz takip cihazları "
     "pahalı ve ek donanım gerektiriyor."),
    ("Bu projede görüntü işleme nerede, hepsi hazır model değil mi?",
     "Model B tamamen klasik görüntü işleme: CLAHE ile ışık düzeltme, afin hizalama, solvePnP ile baş pozu, Otsu "
     "eşikleme + morfoloji + kontur ile göz bebeği, HOG ve LBP doku öznitelikleri, Haar ile yüz arama. Hazır modelleri "
     "(MediaPipe, YOLO) konumlandırma ve karşılaştırma için kullandık; ayrıca ikisinin çıktısını da kendi kodumuzla "
     "işledik (iris → açı, katılımcı filtresi, ONNX çözümleme ve NMS)."),
    ("Klasik yöntem neden daha kötü çıktı?",
     "640×480 kamerada göz ~25 piksel; göz bebeği ve doku bilgisi bulanık. Gözlükler de yansıma yapıyor. Baş pozu ise "
     "klasik yöntemle de çok iyi ölçüldü (r = 0,97). Daha yüksek çözünürlükte farkın azalmasını bekleriz."),
    ("Etiketler ne kadar güvenilir?",
     "Etiketi kişinin kendisi o an veriyor; geçiş anları otomatik atılıyor; her kayıt sonrası fotoğrafları kare kare "
     "inceleyip hatalıları sildik."),
    ("Overfitting'i nasıl önlediniz?",
     "Kişi bazında bölme, ayrı test seti, PCA ile boyut azaltma, Random Forest'ta yaprak başına en az 2 örnek, SVM'de "
     "düzenleme, CNN'de transfer öğrenme + veri artırma + etiket yumuşatma."),
    ("Sonuçlarınız gerçek mi? Veri sızıntısı olmadığından nasıl eminsiniz?",
     "Ekip arkadaşımız bağımsız test yazdı. Etiketleri karıştırınca başarı %93'ten %27'ye (şans) düştü. İç içe "
     "doğrulamada pencere seçiminin sonucu şişirmediği (~0 puan) görüldü. Canlıya benzer koşullarda dürüst rakam ~%92 "
     "(bölüm 7.3)."),
    ("Sınıflar dengesiz mi, nasıl ele aldınız?",
     "Evet, 'kişi yok' daha az. Sınıf ağırlıkları kullandık ve makro F1'e baktık."),
    ("Neden doğruluk değil de makro F1?",
     "Sınıflar dengesiz olunca çok olan sınıfı iyi bilen model yüksek doğruluk alabilir. Makro F1 her sınıfa eşit önem verir."),
    ("Kalibrasyon neden gerekli?",
     "Kamera konumu, oturuş ve ekran boyutu herkeste farklı; sabit açı eşikleri herkese uymuyor. 30 sn tarama kişinin "
     "kendi 'odaklı bölgesini' öğreniyor."),
    ("Neden Random Forest / SVM / MobileNet seçtiniz?",
     "SVM: klasik öznitelikler için yerleşik ve güçlü. Random Forest: farklı ölçekli ölçüm verisinde ölçeklemeye "
     "ihtiyaç duymadan iyi çalışıyor, hızlı. MobileNetV3: Pi gibi cihazlar için tasarlanmış küçük bir CNN."),
    ("Gizlilik / etik?",
     "Onam alındı, isim yerine kod kullanıldı, klavye dinleyicisi yazılanları kaydetmiyor, kişi isterse verisi siliniyor."),
    ("Sistemin sınırlılıkları neler?",
     "Düşük çözünürlük, gözlük, telefonu kameranın görmediği yerde tutmak, klavye ile telefonun benzer görünmesi, Pi'de "
     "henüz test edilmemiş olması."),
    ("Daha iyi olması için ne yapardınız?",
     "Daha çok katılımcı, daha yüksek çözünürlük (göz bölgesi), telefon için YOLO'yu kendi görüntülerimizle ince ayar, "
     "zaman bilgisini kullanan (ardışık kareler) bir model."),
]:
    p = doc.add_paragraph()
    rich(p, f"**S: {q}**")
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.keep_with_next = True
    p = doc.add_paragraph()
    rich(p, f"C: {a}")

H("10. Önerilen sunum akışı (10–12 slayt)")
N([
    "Problem: çalışırken dikkat dağınıklığı; amaç tek kamerayla ölçmek (1 slayt).",
    "Sistem akışı şeması + canlı ekran görüntüsü (landmark'lar, YOLO kutuları) (1–2 slayt).",
    "Veri toplama: etiket paneli, 19 kişi, kalite kontrol (1 slayt).",
    "Klasik görüntü işleme hattı: adım adım şekil (CLAHE, Otsu, morfoloji, HOG, LBP, solvePnP) (2 slayt).",
    "Derin öğrenme tarafı: MediaPipe, YOLO, CNN (1 slayt).",
    "Değerlendirme yöntemi: kişi bazında bölme, test seti (1 slayt).",
    "Sonuçlar: karşılaştırma grafiği + karışıklık matrisi (2 slayt).",
    "Raspberry Pi için optimizasyonlar (1 slayt).",
    "Sınırlılıklar ve gelecek çalışmalar (1 slayt).",
    "Canlı demo (varsa).",
])

H("11. Kodda nereye bakılır?")
P("Ayrıntılı ve güncel harita GitHub'daki `KOD_HARITASI.md` dosyasında (her adım için dosya ve fonksiyon). Özet:")
T(["Konu", "Dosya → fonksiyon"], [
    ["Program nereden başlıyor (canlı mod / etiket paneli)", "`main.py` → `main`, `run_live`"],
    ["Kamera, siyah/donmuş kare", "`camera.py` → `Camera.read`, `_check`"],
    ["MediaPipe, baş açısı, iris → bakış", "`focus_detector.py` → `process`, `_eye_gaze`"],
    ["YOLO (ONNX, letterbox, NMS), katılımcı filtresi", "`phone_detector.py` → `OnnxYolo.predict`; `focus_detector.select_participant`"],
    ["Kalibrasyon ve kurallar (model A)", "`main.py` → `calibrate`; `state_classifier.py` → `Calibration.from_sweep`, `raw_label`"],
    ["Veri seti kaydı (etiket paneli)", "`panel.py` → `run`; `data_logger.py` → `DataLogger.log`"],
    ["Bulanık kare (Laplacian)", "`egitim/ozellikler.py` → `netlik`; `kare_incele.py`"],
    ["Klasik öznitelikler (B) ve kalibrasyon (K)", "`egitim/ozellikler.py` → `features_B`, `features_K`"],
    ["Bölme (test seti, katlar)", "`egitim/bolme.py`"],
    ["A, B, C eğitimi", "`egitim/egit_klasik.py`"],
    ["CNN eğitimi (D)", "`egitim/egit_cnn.py`"],
    ["Canlıdaki model (C2sn) eğitimi", "`egitim/egit_zaman.py` → `window_feats`"],
    ["Canlıda kararı veren model", "`model_karar.py` → `make_classifier`; `Modeller/C2sn_Zaman_Penceresi/canli.py`"],
    ["Ekrana çizim, yüz ifadeleri", "`overlay.py` → `annotate`; `faces.py` → `draw_face`"],
    ["Adım adım görsel", "`egitim/adim_adim_gorsel.py`"],
], [6.0, 10.6])


PAGEBREAK()
H("12. Ders konuları ve projedeki karşılıkları")
P("Bilgisayarlı Görü dersinin 1.–4. hafta slaytlarındaki konuların projede nerede kullanıldığı. Hoca \"derste "
  "gördüğümüz yöntemlerden hangilerini kullandınız?\" diye sorarsa bu tabloyu kullan.")
T(["Hafta", "Ders konusu", "Projede nerede"], [
    ["1", "BG iş akışı: veri toplama → ön işleme → özellik → model → değerlendirme → kullanım", "Projenin tamamı bu akışta"],
    ["1", "Sınıflandırma", "4 etiketli durum sınıflandırma (ana görev)"],
    ["1", "Nesne tespiti (kutu + sınıf + güven)", "YOLO ile telefon ve kişi tespiti"],
    ["1", "Video / takip, zaman bilgisi", "MediaPipe video modunda yüz takibi; 1 sn çoğunluk oylamasıyla zamansal yumuşatma"],
    ["1", "Klasik yaklaşım ↔ derin öğrenme", "Model B (klasik) ile C/D (derin öğrenme) karşılaştırması"],
    ["1", "Veri seti tasarımı: \"Aynı kişiye ait örnekler farklı kümelere sızıyor mu?\"", "Kişi bazında bölme; aynı kişi ya eğitimde ya testte"],
    ["1", "Denge, gizlilik", "Sınıf ağırlıkları + makro F1; onam, isim yerine K001 kodları"],
    ["1", "Eğitim / doğrulama / test; test tekrar kullanılmaz", "%20 kişi ayrı test seti; kalan kişilerde 4 katlı çapraz doğrulama"],
    ["1", "Accuracy, precision, recall, F1", "Doğruluk, sınıf F1, makro F1, karışıklık matrisi"],
    ["1", "Python, OpenCV, NumPy, Matplotlib, PyTorch", "Hepsi kullanıldı"],
    ["2", "Çözünürlük (640×480 = 307.200 piksel)", "Kameramızın çözünürlüğü; \"göz ~25 piksel\" sınırlılığı buradan"],
    ["2", "En-boy oranı korunmalı", "CNN girişi 224×168 (4:3); YOLO'ya letterbox ile oran bozulmadan"],
    ["2", "Gri tona dönüşüm", "Klasik hattın ilk adımı"],
    ["2", "İkili görüntü / maske", "Göz maskesi; Otsu sonrası ikili göz bebeği görüntüsü"],
    ["2", "OpenCV BGR okur, BGR→RGB", "MediaPipe ve CNN'e verirken dönüştürülüyor"],
    ["2", "Tensör (N×C×H×W), uint8 → float32 (/255)", "CNN girişi tam böyle hazırlanıyor"],
    ["3", "Histogram, histogram eşitleme", "CLAHE (yerel, kontrast sınırlı histogram eşitleme)"],
    ["3", "Konvolüsyon, Gauss filtresi", "3×3 Gauss bulanıklaştırma; CNN'in evrişim katmanları"],
    ["3–4", "Laplacian (ikinci türev), görüntü netlik analizi", "**Laplacian varyansı ile bulanık kare tespiti** (kare inceleme)"],
    ["4", "Sobel gradyanı", "HOG'un temeli (gradyan yönü ve büyüklüğü)"],
    ["4", "Otsu eşikleme (segmentasyon)", "Göz bebeği bölütleme"],
    ["4", "Morfoloji: açma, kapama, eliptik yapı elemanı", "Göz bebeği maskesini temizleme (3×3 elips)"],
    ["4", "ROI: img[y1:y2, x1:x2]", "Göz bölgesi kırpma"],
    ["4", "getRotationMatrix2D + warpAffine", "Yüz hizalama (aynı fonksiyonlar)"],
    ["4", "Çevirme (flip)", "CNN veri artırma"],
    ["4", "IoU", "YOLO'nun NMS adımında (IoU 0,45)"],
    ["4", "Klasik: elle tasarlanmış özellik → SVM, RF; derin: CNN; YOLO", "B: HOG/LBP → SVM; C: Random Forest; D: CNN; YOLO11"],
], [1.2, 7.4, 8.0])

H("Kullanmadığımız yöntemler ve nedeni", 2)
P("Hoca \"neden X'i kullanmadınız?\" diye sorarsa: **yöntemleri probleme göre seçtik**, her yöntemi eklemedik.")
T(["Yöntem", "Neden kullanmadık"], [
    ["HSV, Lab renk uzayları", "Renk bilgisine ihtiyacımız yok: baş açısı, göz bebeği, doku gri tonda ölçülüyor. Renk, ışık ve ten rengiyle değişip modeli yanıltabilir."],
    ["Fourier / frekans alanı filtreleri", "Periyodik gürültü ya da frekans tabanlı bir sorunumuz yok; uzamsal Gauss filtresi yeterli."],
    ["Canny, Prewitt, Scharr kenarları", "Kenar bilgisi HOG'un içinde (Sobel gradyanları) zaten var; göz açıklığını EAR ölçüyor. Aynı bilgiyi tekrar eklemek gereksiz."],
    ["Medyan, bilateral filtre", "Medyan tuz-biber gürültüsü içindir; kameramızda böyle gürültü yok."],
    ["Adaptif eşikleme", "Eşiklemeyi küçük bir göz bölgesinde ve yalnız göz içi piksellerle yapıyoruz; Otsu zaten bu bölgeye göre hesaplanıyor. Sorun eşikleme yöntemi değil, gözün küçüklüğü."],
    ["K-Means, Watershed, Graph Cut, U-Net", "Görevimiz piksel düzeyinde bölütleme değil, sınıflandırma ve tespit."],
    ["Dice", "Bölütleme metriği; görevimiz sınıflandırma."],
], [4.6, 12.0])

H("Laplacian varyansı ile bulanık kare tespiti", 2)
p = doc.add_paragraph()
rich(p, "**Ne?** Bir fotoğrafın ne kadar net olduğunu tek sayıyla ölçmek.")
p = doc.add_paragraph()
rich(p, "**Nasıl çalışır?** Laplacian filtresi (ikinci türev) parlaklığın ani değiştiği yerlerde, yani kenarlarda büyük "
     "değerler üretir. Net bir fotoğrafta kenarlar keskindir, Laplacian sonucu çok değişkendir ve **varyansı yüksektir**. "
     "Bulanık fotoğrafta (baş ya da kamera hareket ederken) kenarlar yumuşar, varyans düşer.")
p = doc.add_paragraph()
rich(p, "**Projede nerede, neden?** Kayıt sonrası kalite kontrolünde: kare inceleme ekranı, kaydın kendi ortalamasının "
     "%60'ının altında kalan yüzlü kareleri \"BULANIK OLABİLİR\" diye öne getiriyor. Karar insanda kalıyor. Kayıt sırasında "
     "her karenin netlik değeri de kaydediliyor.")
p = doc.add_paragraph()
rich(p, "**Bizde ne çıktı?** (1) En düşük değerler bulanık değil, **boş duvar** (kişi yok) kareleriydi: doku olmayınca "
     "varyans düşük çıkıyor. Bu yüzden yalnızca yüzlü karelerde ve kişinin kendi ortalamasına göre bakıyoruz. (2) Yüzlü "
     "5051 karenin yalnızca ~20'si (%0,4) eşiğin altında, bunların yaklaşık yarısı gerçekten bulanık (hızlı baş hareketi, "
     "kamera oynatma). Yani veri setimizde bulanıklık ciddi bir sorun değil. (3) Kamera açısının değişmesini yakalamaz; "
     "o kareleri yine insan gözüyle bulduk.")
NOTE("**Hoca sorarsa:** \"Laplacian varyansı klasik bir netlik ölçüsü. Ama sahnenin dokusuna bağlı: boş bir duvar net "
     "olsa da düşük çıkar. Bu yüzden mutlak bir eşik değil, her kişinin kendi ortalamasına göre göreli bir eşik "
     "kullandık ve otomatik silmek yerine insana gösterdik.\"", "E2F0D9")


# alt bilgi: sayfa numarasi
for s in doc.sections:
    fp = s.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("Odak Buddy – Hocaya Anlatım Rehberi  ·  sayfa ")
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
