"""Odak Buddy kullanim ve kayit kilavuzu (.docx) uretir.

Kullanim (proje klasorunde):  python claude_devam/kilavuz_olustur.py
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
    Path(__file__).resolve().parent.parent / "Odak_Buddy_Kullanim_ve_Kayit_Kilavuzu.docx")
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



# ---- egitim sonuclari ----
import json as _json
_RD = Path(__file__).resolve().parent.parent
MODEL_NAMES = {"A": "A. Kurallar", "B": "B. Klasik GI + SVM", "BK": "B+K (kalibrasyonlu)",
               "C": "C. MediaPipe + RF", "CK": "C+K (kalibrasyonlu)", "D": "D. CNN (MobileNetV3)"}
results = {}
for _k in MODEL_NAMES:
    _p = _RD / "egitim" / "sonuclar" / f"metrikler_{_k}.json"
    if _p.exists():
        _d = _json.loads(_p.read_text(encoding="utf-8"))
        if "cv" in _d and _d["cv"].get("n", 0) > 1000:   # tamamlanmamis (deneme) egitimleri gosterme
            results[_k] = _d


def CAP_K(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(9.5)
    p.paragraph_format.keep_with_next = True

# ---------------------------------------------------------------- KAPAK
p = doc.add_paragraph(style="Title")
p.add_run("Odak Buddy")
p = doc.add_paragraph()
r = p.add_run("Son düzenlemeler, kullanım ve veri kaydetme kılavuzu")
r.font.size = Pt(15)
r.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
p = doc.add_paragraph()
r = p.add_run("Raspberry Pi 5 + kamera + MediaPipe ile odak takibi  ·  2 Aralık 2026")
r.font.size = Pt(10.5)
r.font.color.rgb = RGBColor(0x70, 0x70, 0x70)

P("Bu belge, Claude Code ile yapılan çalışma oturumunda konuşulan her şeyi bir arada toplar: "
  "karşılaşılan sorunlar ve çözümleri, kodda yapılan değişiklikler, programın nasıl kullanılacağı, "
  "katılımcılarla nasıl veri toplanacağı ve verilerin nereye, hangi biçimde kaydedildiği.")

def PAGEBREAK():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------- HIZLI BASLANGIC
H("HIZLI BAŞLANGIÇ: adım adım")
P("Bu bölüm tek başına yeterlidir: deneme yapmak, gerçek veri setini kaydetmek ve hataları silmek için "
  "nereye tıklayacağınızı ve nelere basacağınızı sırayla anlatır. Ayrıntılar sonraki bölümlerdedir.")

H("Önce bilmeniz gereken 4 şey", 2)
B([
    "**Komut yazmanız gerekmez.** Proje klasöründe çift tıklanan üç dosya vardır: "
    "`1_DENEME_BASLAT.bat`, `2_KAYIT_BASLAT.bat`, `3_VERI_DUZENLE.bat`.",
    "**Kayıt otomatiktir.** Ayrı bir \"kaydet\" tuşu yoktur. Program çalışırken her şey anında diske yazılır. "
    "Program kapandıktan sonra **hiçbir Python dosyasını çalıştırmanız gerekmez**; veri zaten kaydedilmiştir.",
    "**Her yeni kayıt için** ilgili .bat dosyasına yeniden çift tıklamanız yeterlidir. Terminali kapatmanız bir şeyi bozmaz "
    "(program kapandıktan sonra).",
    "**Program çalışırken siyah pencereyi X ile kapatmayın.** Programdan her zaman **ESC** ile çıkın; aksi halde kamera kilitlenir.",
])

H("Etiket paneli: tuş kombinasyonları", 2)
P("Program açılınca 30 saniyelik taramadan sonra **etiket paneli** gelir. Durumu kendiniz etiketlersiniz. "
  "Çalışırken yanlışlıkla bir rakama basılırsa karışıklık olmasın diye her komut **NOKTA – RAKAM – NOKTA** "
  "şeklinde, 2 saniye içinde yazılır. Tek başına basılan 1, 2, 3, 4 hiçbir şey yapmaz.")
T(["Yazın", "Anlamı", "Ekrandaki yüz", "Veri setindeki etiket"], [
    ["**.1.**", "Odaklı çalışıyor (ekrana/klavyeye bakıyor)", "Gülen", "1 ODAKLI"],
    ["**.2.**", "Dikkat dağınık: başka yere bakıyor (sağa, sola, yukarı)", "Kızgın", "2 DIKKAT_DAGINIK"],
    ["**.3.**", "Dikkat dağınık: aşağı bakıyor (telefon, uyuklama)", "Kızgın", "3 DIKKAT_DAGINIK_ASAGI"],
    ["**.4.**", "Ekranda yok (kalkıp gitti)", "Şaşkın", "4 KISI_YOK"],
    ["**.0.**", "Etiketi durdur: kayıt yapılmaz, bekler", "–", "–"],
    ["**.9.**", "Son bölümü sil; tekrar .9. bir öncekini siler (geriye doğru)", "–", "–"],
    ["**.5.**", "Kamera görüntüsünü büyüt / küçült", "–", "–"],
    ["**.6.**", "Yüz ağı (landmark) çizimini aç / kapat", "–", "–"],
    ["**ESC**", "Bitir: kaydın nereye gideceğini soran ekran açılır (aşağıda)", "–", "–"],
], [1.8, 7.8, 2.4, 4.6])
B([
    "Etiket, **yenisini yazana kadar açık kalır.** Örneğin .1. yazdıktan sonra 10 dakika çalışabilirsiniz; bu sürenin hepsi ODAKLI kaydedilir.",
    "Komuttan sonraki ilk 1,5–4 saniye kaydedilmez (pozisyon alma süresi). Bir etiket bitince de son 1,5 saniye atılır (komutu yazarken klavyeye baktığınız an yanlış etikete girmesin diye).",
    "**Etiket yokken hiçbir şey kaydedilmez.**",
    "**Ekran:** solda kamera görüntüsü üzerinde MediaPipe yüz ağı (478 nokta), iris halkaları, baş yönü oku (turuncu), bakış yönü okları (yeşil) ve YOLO kutuları (katılımcı mavi, telefon kırmızı; arka plandaki kişi ve telefonlar gri, bunlar sayılmaz) çizilir; üstte açılar ve telefon güveni yazar. Sağda etiketin yüz ifadesi görünür. Çizimler sadece ekrandadır; kaydedilen fotoğraflar çizimsiz (ham) kalır.",
    "**.9. nasıl çalışır?** Her etiket değişikliği yeni bir **bölüm** başlatır. Örnek: .1. → bölüm 1, .2. → bölüm 2, .3. → bölüm 3. Şimdi .9. yazarsanız **sadece bölüm 3 (.3.)** silinir ve etiket kapanır; .1. ve .2. kayıtları durur. Bir kez daha .9. yazarsanız bölüm 2 (.2.) da silinir; bir daha yazarsanız bölüm 1. Ekranda hangi bölümün silindiği yazar. Yanlışlıkla silerseniz `python veri_yonet.py gorev-geri K001 <bölüm no>` ile fotoğraflarıyla birlikte geri gelir.",
    "**Her açılışta önce 30 saniyelik tarama** yapılır (deneme, gerçek kayıt ve serbest modun hepsinde).",
    "Ekranın üstünde her etiketten ne kadar süre kaydettiğiniz görünür. Etiketleri dengeli toplamaya çalışın.",
    "**Kombinasyondaki rakam = veri setindeki etiket numarası** (kullanıcının kararı): .1. yazınca veri setine 1 ODAKLI, .3. yazınca 3 DIKKAT_DAGINIK_ASAGI olarak geçer. Ayrıca 3 sınıflı model için `ana_etiket` sütunu vardır (2 ve 3 → DIKKAT_DAGINIK).",
    "Tuşlar **her pencerede** dinlenir (pynput kütüphanesi kurulu): Word'de, tarayıcıda çalışırken de .1. .2. .3. .4. yazabilirsiniz; program penceresine tıklamanız gerekmez. Dinleyici sadece son birkaç tuşu bellekte tutar, hiçbir yere kaydetmez.",
    "Normal yazıyla karışmasın diye noktadan hemen önce (1 sn içinde) harf ya da rakam yazıldıysa komut sayılmaz: \"sürüm 2.1.3\" ya da \"bitti.1.\" komut değildir. Komuttan önce boşluk bırakın ya da bir an bekleyin.",
])

H("Kayıt bitince: nereye kaydedilsin?", 2)
P("Program penceresinde **ESC**'ye basınca kayıt hemen bitmez; ekranda **dört düğme** çıkar. "
  "Fareyle tıklayın ya da harfine basın:")
T(["Düğme", "Tuş", "Ne olur?"], [
    ["**GERÇEK VERİ SETİ**", "G", "Kayıt kullanacağınız veri setine (`logs`) gider. Kayıttan eminseniz."],
    ["**DENEME**", "D", "Kayıt `logs_deneme` klasörüne gider; veri setine karışmaz. Emin değilseniz buna basın, sonra kontrol edip isterseniz gerçek veri setine alırsınız."],
    ["**SİL**", "S", "Kayıt çöpe (`logs_silinen`) gider. Yanlışlıkla olmasın diye **iki kez** basmanız istenir. Geri alınabilir."],
    ["**KAYDA DEVAM ET**", "K", "Yanlışlıkla ESC'ye bastıysanız: kayda geri dönersiniz. Yeni etiket yazarak devam edin."],
], [4.2, 1.4, 11.0])
B([
    "K00 (deneme kodu) ile çalışırken **GERÇEK VERİ SETİ** düğmesi çıkmaz.",
    "Kayıt sürerken her şey önce `logs_bekleyen` klasörüne yazılır. Program bir seçim yapılmadan kapanırsa (elektrik kesildi, kamera koptu) kayıt **kaybolmaz**, orada bekler: `3_VERI_DUZENLE.bat` → `python veri_yonet.py liste --bekleyen` ile görürsünüz, `python veri_yonet.py tasi K001 --asil` (ya da `--deneme`) ile yerine taşırsınız.",
    "Denemeye attığınız bir kaydı kontrol ettikten sonra gerçek veri setine almak için: `python veri_yonet.py tasi K001 --asil`. Ters yön: `--deneme`.",
])

H("A. Deneme yapmak (kendinizle, K00)", 2)
N([
    "Masaüstündeki **buddy_proje_mediapipe** klasörünü açın.",
    "**1_DENEME_BASLAT.bat** dosyasına çift tıklayın. Siyah bir pencere, ardından program penceresi açılır.",
    "Ekranda \"ODAKLI KALIBRASYONU\" yazar: **30 saniye** boyunca ekranın köşelerine, kenarlarına ve klavyenin her yerine "
    "gözlerinizle bakın. Hiçbir tuşa basmayın.",
    "Etiket paneli gelir: \"ETIKET YOK – kayit yapilmiyor\". Üstte sarı renkte **DENEME** yazar.",
    "**.1.** yazın (hangi pencerede olursanız olun): yüz güler, \"KAYIT … sn\" sayacı başlar. Normal çalışın.",
    "Telefona bakacaksanız önce **.3.** yazın, sonra telefona bakın. Başka yere bakacaksanız **.2.**, kalkıp gidecekseniz **.4.** yazın.",
    "Geri döndüğünüzde **.1.** yazın.",
    "Yanlış bir etiket yazdıysanız hemen **.9.**: o bölüm silinir.",
    "Bitirmek için program penceresinde **ESC** → ekranda **DENEME** (D) düğmesine tıklayın. Siyah pencerede \"Bitti\" yazar, bir tuşa basıp kapatın.",
    "Sonucu görmek için **3_VERI_DUZENLE.bat** dosyasına çift tıklayın ve şunu yazın: `python veri_yonet.py goster K00`",
])
NOTE("Deneme kayıtları `logs_deneme` klasörüne gider. **Kodunuzu, programın doğruluğunu ve asıl veri setini etkilemez.** "
     "İstediğiniz kadar deneme yapabilirsiniz.", "E2F0D9")

H("B. Gerçek (elle etiketli) veri setini kaydetmek", 2)
N([
    "Katılımcıya **üç haneli** bir kod verin (K001, K002 …; K001 kullanıldı) ve bunu **katılımcı takip çizelgesine** yazın (kılavuzun sonunda). Onamını alın.",
    "Katılımcıyı bilgisayarın karşısına oturtun; yüzü aydınlık olsun, telefonu yanında olsun.",
    "**2_KAYIT_BASLAT.bat** dosyasına çift tıklayın.",
    "Siyah pencerede \"Katilimci kodunu yaz\" sorusu çıkar. Kodu yazın (örn. **K001**) ve **Enter**'a basın.",
    "Bu kod daha önce kullanıldıysa program uyarır: aynı kişiyse **e**, başka bir kişiyse **h** yazıp yeni bir kod verin.",
    "Katılımcı **30 saniye** ekranı ve klavyeyi gözleriyle tarar.",
    "Etiket paneli gelir. Katılımcının durumuna göre program penceresinde **.1. .2. .3. .4.** yazın. Bunu siz (operatör) ya da katılımcı yapabilir; sadece etiket her zaman gerçek durumu göstermeli.",
    "Her etiketten yeterli süre toplayın (ekranın üstünde süreler görünür). Örneğin .1. 3 dk, .2. 1 dk, .3. 1 dk, .4. 30 sn.",
    "Bitirmek için **ESC** → kayıttan eminseniz **GERÇEK VERİ SETİ** (G), emin değilseniz **DENEME** (D), kayıt çöpse **SİL** (S, iki kez).",
    "Siyah pencere \"Yeni bir katilimci kaydedilsin mi?\" diye sorar: sıradaki kişi için **E**, bitirmek için **H** tuşuna basın.",
])
NOTE("Talimatlı mod istenirse (program sırayla \"sola bak\", \"telefona bak\" der, etiketi kendisi yazar): "
     "`python main.py --collect --kisi K001`. Ayrıntılar bölüm 6'da.")

H("C. Yanlış yaparsanız: silme ve düzeltme", 2)
T(["Ne zaman?", "Ne yapmalı?"], [
    ["Kayıt sırasında yanlış etiket yazdım", "Hemen **.9.** → o bölüm silinir. Sonra doğru etiketi yazın."],
    ["Kayıt sırasında etiketi kapatmayı unuttum, başka bir şey yaptım", "**.9.** → son bölüm silinir. Ya da sonradan `gorev-sil` ile silin."],
    ["Kaydı tamamen bırakmak istiyorum", "**ESC** → **SİL** düğmesine iki kez basın (geri alınabilir)."],
    ["Kayıttan emin değilim", "**ESC** → **DENEME**. Sonra fotoğraflara bakın; doğruysa `python veri_yonet.py tasi K001 --asil`."],
    ["Yanlışlıkla ESC'ye bastım", "Seçim ekranında **KAYDA DEVAM ET** (K)."],
    ["Program seçim yapmadan kapandı", "Kayıt `logs_bekleyen` klasöründe: `python veri_yonet.py tasi K001 --asil` (ya da `--deneme`)."],
    ["Yanlış kod yazdım, kamera açılmadan fark ettim", "Uyarıda **h** yazın ya da siyah pencerede Ctrl+C (kamera henüz açılmamışsa güvenlidir)."],
    ["Kayıt bitti, bir bölümün yanlış olduğunu fark ettim", "**3_VERI_DUZENLE.bat** → `python veri_yonet.py goster K001` ile bölüm (görev) numarasına bakın → `python veri_yonet.py gorev-sil K001 <no>`"],
    ["Bir bölümün etiketi yanlış", "`python veri_yonet.py etiket-degistir K001 <no> <1|2|3|4>` (1 ODAKLI, 2 DIKKAT_DAGINIK, 3 DIKKAT_DAGINIK_ASAGI, 4 KISI_YOK)"],
    ["Bütün oturum çöp (yanlış kişi, kötü ışık, kamera sorunu)", "`python veri_yonet.py sil K001` → **e** ile onaylayın."],
    ["Yanlışlıkla sildim", "`python veri_yonet.py gorev-geri K001 <no>` ya da `python veri_yonet.py geri-al K001`"],
    ["Deneme kaydını silmek istiyorum", "`python veri_yonet.py sil K00` (birden fazla K00 varsa listede görünen tam klasör adını yazın)"],
], [6.2, 10.4])
P("**Komutları nereye yazacaksınız?** **3_VERI_DUZENLE.bat** dosyasına çift tıklayın. Açılan pencere önce tüm kayıtları "
  "listeler ve komutları gösterir. Komutu en alttaki satıra yazıp **Enter**'a basın. Bitince pencereyi X ile kapatabilirsiniz "
  "(bu pencere kamera kullanmaz). Hiçbir şey kalıcı olarak silinmez; silinenler `logs_silinen` klasörüne taşınır.")

H("D. Yapmayın", 2)
B([
    "Program çalışırken siyah pencereyi **X ile kapatmayın** (kamera kilitlenir; bkz. Sorun giderme).",
    "`labels.csv` dosyasını **Excel ile açıp kaydetmeyin** (biçim bozulur). Sadece bakmak serbest.",
    "Aynı kodu **iki farklı kişiye** vermeyin.",
    "**K00** kodunu gerçek bir katılımcıya vermeyin (K00 her zaman deneme sayılır).",
    "`logs`, `logs_deneme`, `logs_silinen` klasörlerinde dosyaları elle taşımayın/silmeyin; `veri_yonet` kullanın.",
])
PAGEBREAK()

H("İçindekiler", 2)
N([
    "Projenin özeti",
    "Bu oturumda yapılan düzenlemeler (sırasıyla)",
    "Program nasıl karar veriyor?",
    "Programı başlatma",
    "Serbest mod: deneme ve test",
    "Katılımcılarla veri toplama (--collect)",
    "Verilerin kaydedilmesi",
    "Deneme kayıtları, silme ve düzeltme",
    "Ayarlar (config.py)",
    "Sorun giderme",
    "Önemli uyarılar ve sonraki adımlar",
    "Veri seti ve model eğitimi",
])

# ---------------------------------------------------------------- 1
H("1. Projenin özeti")
P("Masada çalışan kişiyi bir kamera izler. MediaPipe ile kişinin **nereye baktığı** (gözleri ve başı) "
  "ölçülür. Kişinin durumu **etiketli veri** olarak kaydedilir ve ekranda duruma göre bir yüz ifadesi "
  "gösterilir. Toplanan veri ileride bir yapay zekâ modeli eğitmek için kullanılacaktır.")
P("Veri setinde **4 etiket** vardır; numaralar paneldeki tuşlarla aynıdır (kullanıcının kararı):")
T(["etiket_no / tuş", "Etiket", "Anlamı", "Ekrandaki yüz", "ana_etiket (3 sınıf)"], [
    ["**1** (.1.)", "ODAKLI", "Ekrana veya klavyeye bakıyor, çalışıyor", "Gülen (yeşil)", "ODAKLI"],
    ["**2** (.2.)", "DIKKAT_DAGINIK", "Sağa/sola/yukarı, başka yere bakıyor", "Kızgın (kırmızı)", "DIKKAT_DAGINIK"],
    ["**3** (.3.)", "DIKKAT_DAGINIK_ASAGI", "Aşağı bakıyor: telefon, uyuklama", "Kızgın (kırmızı)", "DIKKAT_DAGINIK"],
    ["**4** (.4.)", "KISI_YOK", "Ekranda yok (kalkıp gitmiş)", "Şaşkın (sarı)", "KISI_YOK"],
], [2.4, 3.8, 5.0, 2.6, 2.8])
P("Program içeride ayrıca 5 durum kullanır (ODAKLI, SAGA_BAKIYOR, SOLA_BAKIYOR, ASAGI_BAKIYOR, KISI_YOK); "
  "bunlar `detay` sütununda saklanır. 3 sınıflı bir model eğitmek için `ana_etiket` / `elle_ana_etiket` sütunları kullanılır.")

H("Donanım ve kayıt düzeni", 2)
B([
    "Hedef sistem: **Raspberry Pi 5 + kamera modülü + ekran**. Pi, kamera ve monitör henüz birleştirilmedi.",
    "Veri şimdilik **laptop kamerasıyla** toplanıyor (HP ZBook 15 G4, HP HD Camera).",
    "Pi kamerası daha sonra **laptop kamerasının tam üstüne** konacak; böylece kayıt koşulları ile kullanım koşulları aynı olacak.",
    "Her oturum hangi cihazla (laptop / pi) çekildiğini `session_info.json` dosyasına yazar.",
])

# ---------------------------------------------------------------- 2
H("2. Bu oturumda yapılan düzenlemeler (sırasıyla)")

H("2.1 Kamera takılma sorunu", 2)
P("**Sorun:** Laptop kamerası açılışta takılıyor ya da siyah görüntü veriyordu. Bunun nedeni, kamerayı "
  "kullanan programın zorla kapatılmasıydı (pencereyi X ile kapatmak, Ctrl+C, zaman aşımı). Bu durumda "
  "kamera sürücüsü kilitli kalıyor.")
P("**Çözüm:** Aygıt Yöneticisi'nden **HP HD Camera** kaldırıldı ve bilgisayar yeniden başlatıldı. "
  "Kamera yeniden yüklendi ve durumu \"OK\" görünüyor. Kod tarafında kamera Windows'ta **DirectShow** ile açılıyor "
  "(bu kamera başka yöntemle görüntü vermiyor).")
NOTE("**Kural:** Programı her zaman pencere seçiliyken **q** (toplama modunda **ESC**) tuşuyla kapatın. "
     "Pencereyi X ile ya da terminalde Ctrl+C ile kapatmayın; kamera yine kilitlenir.")

H("2.2 İlk test: ekranın sadece sol yarısı \"odaklı\" sayılıyordu", 2)
P("**Sorun:** İlk testte ekranın sol yarısına bakınca gülen yüz, sağ yarısına bakınca kızgın yüz çıktı.")
P("**Neden:** Eski kalibrasyon 3 saniye boyunca tek bir noktayı ölçüyordu. Kayıtta kalibrasyon değeri "
  "yaw = 0,163 çıktı; yani o sırada baş hafif sola dönüktü. \"Odaklı\" bölge bu noktanın etrafında dar "
  "(±0,12) bir aralıktı; bu yüzden ekranın sağ yarısı aralığın dışında kaldı.")
P("**Çözüm (iki adımda):**")
N([
    "Önce kalibrasyon 4 noktalı yapıldı (ekranın ortası, sol, sağ ve alt kenarı).",
    "Sonra senin önerinle **30 saniyelik ekran + klavye taramasına** geçildi (2.3).",
])

H("2.3 30 saniyelik \"odaklı\" kalibrasyonu", 2)
P("Program açılınca kişi 30 saniye boyunca **ekranı ve klavyeyi gözleriyle baştan başa tarar** "
  "(köşeler, kenarlar, klavyenin her yeri). Bu sürede ölçülen bakış değerlerinin kapladığı alan, "
  "kenarlarına küçük bir pay eklenerek **odaklı bölge** olur.")
B([
    "Ekranda yönerge, kalan süre, örnek sayısı ve ilerleme çubuğu görünür.",
    "Bir anlık başka yere bakmalar bölgeyi bozmasın diye en uçtaki %1'lik ölçümler atılır.",
    "Klavyeye bakmak artık **odaklı** sayılır.",
    "Bu 30 saniyenin verisi oturum klasörüne `calibration_<saat>.csv` olarak, hepsi **1 ODAKLI** etiketiyle kaydedilir.",
    "Serbest modda **k** tuşu taramayı yeniden başlatır.",
])

H("2.4 Göz takibi (asıl ölçü) + baş kontrolü", 2)
P("Senin isteğinle program artık **asıl olarak gözü** takip ediyor, başı da ek olarak kontrol ediyor:")
B([
    "**Göz:** MediaPipe her iki gözün irisini (göz bebeği) de verir. İrisin göz köşeleri arasındaki yerinden gözün kaç derece döndüğü hesaplanır.",
    "**Bakış = baş açısı + göz açısı.** Böylece kişinin gerçekte nereye baktığı bulunur. Baş düzken sadece gözle yana veya aşağı bakmak da yakalanır.",
    "**Baş:** Baş, taramada öğrenilen aralıktan belirgin şekilde fazla dönerse, gözler ekrana çevrilmiş görünse bile dikkat dağılmış sayılır. Baş için pay göze göre daha geniştir.",
    "Göz kırparken iris ölçümü güvenilmez olduğu için son geçerli değer kullanılır.",
    "Kamera 640x480 olduğundan iris küçük görünür; titremeyi azaltmak için göz açısı hafifçe yumuşatılır.",
])

H("2.5 Etiketler (önce 3, son halinde 4 numara)", 2)
P("Önce veri seti 3 etiketle (1 DIKKAT_DAGINIK, 2 ODAKLI, 3 KISI_YOK) kuruldu. Etiket paneli gelince kullanıcının "
  "isteğiyle **numaralar tuşlarla aynı yapıldı**: **1 ODAKLI, 2 DIKKAT_DAGINIK, 3 DIKKAT_DAGINIK_ASAGI, 4 KISI_YOK**. "
  "Fotoğraf klasörleri `1_ODAKLI`, `2_DIKKAT_DAGINIK`, `3_DIKKAT_DAGINIK_ASAGI`, `4_KISI_YOK`. 3 sınıf için `ana_etiket` sütunu eklendi.")

H("2.6 Yönlendirmeli veri toplama modu", 2)
P("10–15 kişiyle çalışılacağı ve etiket doğruluğunun çok yüksek olması istendiği için eklendi. "
  "Ayrıca ekrana ve klavyeye bakarken bazı yerlerde yanlışlıkla kızgın yüz çıkıyordu; bu yüzden "
  "etiketlerin programın tahmininden değil, **verilen talimattan** gelmesine karar verildi. "
  "Program kişiye sırayla ne yapacağını söyler ve etiketi o talimattan yazar. Ayrıntılar bölüm 6'da.")

H("2.7 Yanlış \"kızgın\" yüzü azaltma", 2)
B([
    "Göz açısına yumuşatma eklendi (`EYE_SMOOTH = 0.5`).",
    "Odaklı bölgenin kenar payı 5°'den **7°**'ye çıkarıldı.",
    "Toplama modunda bu konu etiketleri hiç etkilemez, çünkü etiket talimattan gelir. Toplanan veriyle bir model eğitildiğinde ekrandaki yüz de daha doğru olacaktır.",
])

H("2.8 Etiket paneli (son hali, varsayılan)", 2)
P("Kullanıcının isteğiyle en basit yöntem eklendi: 30 sn taramadan sonra kişi durumunu kendisi "
  "**.1. .2. .3. .4.** kombinasyonlarıyla etiketler (yanlışlıkla basılmasın diye nokta–rakam–nokta). "
  "Deneme ve gerçek kayıt aynı panelde yapılır; .bat dosyaları artık bu paneli açar. Talimatlı mod (--collect) "
  "seçenek olarak duruyor. Kullanıcının onayıyla pynput kuruldu; tuşlar her pencerede dinleniyor. "
  ".9. geriye doğru bölüm bölüm siler; silinen fotoğraflar çöp klasörüne gider ve geri alınabilir. "
  "Program her açılışta 30 sn taramayla başlar.")

H("2.9 Landmark gösterimi ve YOLO telefon tespiti", 2)
P("Bilgisayarlı görü dersi için görüntü işlemenin ekranda görünmesi istendi. Kamera görüntüsü artık büyük "
  "gösteriliyor ve üzerinde MediaPipe yüz ağı, iris, baş ve bakış yönleri çiziliyor (.5. / .6. ile ayarlanır). "
  "Ayrıca **YOLO11n** (Ultralytics) kuruldu: görüntüde **cep telefonu** görülürse durum 3 DIKKAT_DAGINIK_ASAGI "
  "(telefon) olur; yüz görünmüyor ama **kişi** görünüyorsa durum \"kişi yok\" değil 2 DIKKAT_DAGINIK (yüzü dönük) "
  "olur. YOLO sonuçları kayda (`phone_conf`, `person_count`, `.yolo.json`) yazılır. Teknik ayrıntılar proje "
  "raporundadır: `Odak_Buddy_Proje_Raporu.docx`.")

# ---------------------------------------------------------------- 3
H("3. Program nasıl karar veriyor?")
CODE([
    "Kamera görüntüsü",
    "   ↓",
    "MediaPipe Face Landmarker → yüzde 478 nokta (iris dahil) + göz ifadeleri",
    "   ↓",
    "Ölçümler:  baş açısı (sağ-sol, aşağı)  +  iris → göz açısı",
    "           bakış = baş + göz   ·   gözler kapalı mı   ·   gözle aşağı bakma",
    "   ↓",
    "Kurallar (30 sn taramada öğrenilen alana göre)",
    "   ↓",
    "Yumuşatma: son 1 saniyedeki en sık durum (titreme olmaz)",
    "   ↓                              ↓",
    "Ekranda yüz ifadesi          Etiketli veri kaydı (CSV + fotoğraf)",
])
T(["Durum", "Karar", "Etiket"], [
    ["Bakış, öğrenilen alanın sağına/soluna çıktı", "SAGA / SOLA_BAKIYOR (göz)", "1"],
    ["Baş, taramadakinden belirgin fazla döndü", "SAGA / SOLA_BAKIYOR (baş)", "1"],
    ["Bakış klavyenin altına indi (telefon, kucak)", "ASAGI_BAKIYOR", "1"],
    ["Gözler 1,5 saniyeden uzun kapalı", "ASAGI_BAKIYOR (uyukluyor)", "1"],
    ["Bakış ekran + klavye alanında", "ODAKLI", "2"],
    ["Yüz 2 saniyeden uzun görünmüyor", "KISI_YOK", "3"],
], [8.0, 6.0, 2.6])
P("Not: Klavyeye bakmak odaklı sayıldığı için, telefon klavye hizasında tutulursa sistem bunu "
  "ayırt edemez. Telefon kucakta veya klavyeden daha aşağıdaysa \"aşağı bakıyor\" der.")

# ---------------------------------------------------------------- 4
H("4. Programı başlatma")
H("4.1 Terminali açma (Windows)", 2)
N([
    "Masaüstündeki **buddy_proje_mediapipe** klasörünü açın.",
    "Pencerenin üstündeki adres çubuğuna (klasör yolunun yazdığı yere) tıklayın.",
    "Yazıyı silip **powershell** yazın ve **Enter**'a basın.",
    "Açılan pencere zaten doğru klasördedir. Aşağıdaki komutlardan birini yazıp **Enter**'a basın.",
])
H("4.2 Komutlar", 2)
T(["Ne için", "Komut"], [
    ["Deneme / test (serbest mod, pencerede)", "`python main.py --windowed`"],
    ["Etiket paneliyle kayıt (.bat dosyalarının yaptığı)", "`python main.py --panel --kisi K001 --windowed`"],
    ["Talimatlı veri toplama", "`python main.py --collect --kisi K001`"],
    ["**Deneme** toplaması (asıl veriye karışmaz)", "`python main.py --collect --kisi K00`"],
    ["Serbest modda deneme kaydı", "`python main.py --windowed --deneme`"],
    ["Toplama, tam ekran yerine pencerede", "`python main.py --collect --kisi K001 --windowed`"],
    ["Kayıt yapmadan sadece deneme", "`python main.py --windowed --no-record`"],
], [7.0, 9.6])
P("**Tam ekran:** `--windowed` yazılmazsa program tam ekran açılır. Tam ekran, ekranın tamamını kullandığı "
  "için veri toplamada daha uygundur.")
P("**Pencere seçili olmalı:** Tuşlar programın penceresi seçiliyken çalışır. Terminale tıkladıysanız önce "
  "programın penceresine bir kez tıklayın.")
H("4.3 Raspberry Pi 5 kurulumu (ileride)", 2)
CODE([
    "sudo apt install -y python3-picamera2 python3-venv",
    "python3 -m venv --system-site-packages venv",
    "source venv/bin/activate",
    "pip install mediapipe opencv-python ultralytics pynput",
    "python main.py",
])
P("Pi'de program kamera modülünü (Picamera2) kendiliğinden kullanır ve kayıtlara cihaz olarak `pi` yazar.")

# ---------------------------------------------------------------- 5
H("5. Serbest mod: deneme ve test")
P("`python main.py --windowed` ile açılır. Önce 30 saniyelik tarama yapılır, sonra ekranda yüz ifadesi görünür "
  "ve kayıt kendiliğinden başlar.")
H("5.1 Tuşlar", 2)
T(["Tuş", "İşlev", "Gerekli mi?"], [
    ["**q** / ESC", "Çıkış (her zaman böyle kapatın)", "Evet"],
    ["**d**", "Değerleri ve kararın nedenini (göz / baş) gösterir; tekrar basınca kapanır", "İsteğe bağlı, testte faydalı"],
    ["**k**", "30 saniyelik taramayı baştan yapar", "Tarama kötü geçtiyse"],
    ["**p**", "Kamera önizlemesini gizler / gösterir", "Hayır"],
    ["**1 / 2 / 3 / 4**", "Elle gerçek etiket: 1 ODAKLI, 2 DIKKAT_DAGINIK, 3 DIKKAT_DAGINIK_ASAGI, 4 KISI_YOK (serbest modda tek tuş)", "İsteğe bağlı"],
    ["**0**", "Elle etiketi kaldırır; karar yeniden programa geçer", "İsteğe bağlı"],
], [2.6, 9.6, 4.4])
P("Elle etiket, sen değiştirene kadar ekranın altında yazılı kalır. Fotoğraflar o etiketin klasörüne gider ve "
  "CSV'de `elle_etiket` sütununa yazılır.")
H("5.2 Test listesi", 2)
T(["Ne yap", "Beklenen yüz"], [
    ["Ekranın her yerine bak (sol, sağ, köşeler)", "Gülen"],
    ["Klavyeye bak", "Gülen"],
    ["Baş düzken sadece gözle sağa bak (ekranın dışına)", "Kızgın"],
    ["Baş düzken sadece gözle sola bak", "Kızgın"],
    ["Başını sağa çevir", "Kızgın"],
    ["Başını sola çevir", "Kızgın"],
    ["Telefonu kucağına alıp ona bak", "Kızgın"],
    ["Gözlerini 2 saniye kapat", "Kızgın"],
    ["Kameradan çık (kalk ya da kenara çekil)", "Şaşkın"],
], [12.0, 4.6])

# ---------------------------------------------------------------- 6
H("6. Katılımcılarla veri toplama (--collect)")
P("Bu modda program kişiye sırayla ne yapacağını söyler ve **etiketi talimattan yazar**. Kimsenin tuşa "
  "basması gerekmez, yanlış tuşa basma veya unutma olmaz ve **her katılımcı aynı adımlardan geçer**. "
  "Etiketler bu yüzden kesin doğrudur. Programın kendi tahmini de kayda yazılır ama sadece karşılaştırma içindir; etikete karışmaz.")

H("6.1 Hazırlık kontrol listesi", 2)
B([
    "Katılımcıya bir kod verin: **K001, K002, K003 …** Hangi kodun kime ait olduğunu ayrı bir kâğıtta/dosyada tutun (bkz. bölüm 11, kişisel veri).",
    "Katılımcının yüzü kameraya dönük ve iyi aydınlatılmış olsun; arkada güçlü ışık (pencere) olmasın.",
    "Telefonunu yanında bulundursun (\"telefona bak\" görevi için).",
    "Bilgisayarın sesi açık olsun: görev değişince **bip** sesi çalar.",
    "Kişi kalkıp gidebilecek şekilde yeri boş olsun (\"kişi yok\" görevi için).",
    "İlk kez yapıyorsanız önce kendinizle deneme yapın: `--kisi K00`. K00 kayıtları otomatik olarak ayrı `logs_deneme` klasörüne gider (bölüm 8).",
])

H("6.2 Adım adım", 2)
N([
    "Terminali açın ve `python main.py --collect --kisi K001` yazın (kodu her kişi için değiştirin).",
    "**30 saniyelik tarama:** Katılımcı ekranı ve klavyeyi gözleriyle baştan başa tarar. Bu sırada ekran ve klavye dışına, telefona bakmaz.",
    "**Başlangıç ekranı:** Katılımcı hazır olunca **BOŞLUK** tuşuna basar.",
    "**Görevler** sırayla gelir (aşağıdaki tablo). Her görevde bip sesi çalar; katılımcı talimatı uygular.",
    "Ekranda \"HAZIRLAN…\" yazarken kayıt yapılmaz; \"KAYIT … sn\" yazınca kayıt başlar.",
    "Bütün görevler bitince \"BİTTİ – teşekkürler!\" yazar ve program kapanır. Toplam süre yaklaşık **5 dakikadır**.",
])

H("6.3 Görev listesi", 2)
T(["#", "Görev", "Talimat", "Hazırlık (kayıt yok)", "Kayıt", "Etiket"], [
    ["1", "okuma", "Ekrandaki metni sessizce oku", "1,5 sn", "30 sn", "1 ODAKLI"],
    ["2", "yazma", "Cümleyi klavyeye bakarak yaz", "1,5 sn", "25 sn", "1 ODAKLI"],
    ["3", "ekran_tara", "Ekranın farklı yerlerine bak", "1,5 sn", "15 sn", "1 ODAKLI"],
    ["4", "bas_saga", "Başını sağa çevir, odada bir şeye bak", "2 sn", "15 sn", "2 DIKKAT_DAGINIK"],
    ["5", "bas_sola", "Başını sola çevir, odada bir şeye bak", "2 sn", "15 sn", "2 DIKKAT_DAGINIK"],
    ["6", "goz_saga", "Başı oynatmadan sadece gözle sağa, ekranın dışına bak", "2 sn", "10 sn", "2 DIKKAT_DAGINIK"],
    ["7", "goz_sola", "Başı oynatmadan sadece gözle sola, ekranın dışına bak", "2 sn", "10 sn", "2 DIKKAT_DAGINIK"],
    ["8", "telefon", "Telefona bak (yoksa kucağına)", "3 sn", "25 sn", "3 DIKKAT_DAGINIK_ASAGI"],
    ["9", "yukari", "Tavana / yukarı bak", "2 sn", "10 sn", "2 DIKKAT_DAGINIK"],
    ["10", "uyuklama", "Gözlerini kapat, başını hafif düşür", "2 sn", "15 sn", "3 DIKKAT_DAGINIK_ASAGI"],
    ["11", "ekran_tara2", "Tekrar ekranın farklı yerlerine bak", "1,5 sn", "15 sn", "1 ODAKLI"],
    ["12", "kisi_yok", "Kalk, kameranın görüş alanından çık; bip sesinde dön", "5 sn", "20 sn", "4 KISI_YOK"],
    ["13", "okuma2", "Geri gel, metni tekrar oku", "3 sn", "20 sn", "1 ODAKLI"],
], [0.8, 2.4, 6.2, 2.4, 1.6, 3.2])
P("Kişi başına kabaca: **ODAKLI ≈ 2 dk + 30 sn tarama**, **DIKKAT_DAGINIK ≈ 1,7 dk**, **KISI_YOK ≈ 20 sn**. "
  "Görevlerin sırası, talimatları ve süreleri `config.py` içindeki `COLLECT_PROTOCOL` listesinden değiştirilebilir.")
P("Not: OpenCV ekrana Türkçe harf (ş, ğ, ı, ö, ü, ç) yazamadığı için ekrandaki talimatlar Türkçe harfsiz yazılır. "
  "Yazma görevinde de katılımcı Türkçe harf kullanmamalıdır.")

H("6.4 Toplama sırasında operatörün (sizin) tuşları", 2)
T(["Tuş", "Ne zaman", "Ne olur"], [
    ["**BOŞLUK**", "Başlangıç ekranında", "Görevler başlar"],
    ["**r**", "Katılımcı talimata uymadıysa (örn. \"sola bak\" dendi, sağa baktı)",
     "Görev baştan başlar; hatalı kısmın fotoğrafları silinir, CSV satırları `gecerli = 0` işaretlenir"],
    ["**ESC**", "Yarıda bırakmak gerekirse", "Program kapanır; o ana kadarki geçerli veri kalır"],
], [2.4, 6.6, 7.6])
NOTE("**Yazma görevinde** bütün tuşlar yazıya gider (r de dahil); bu görevde sadece **ESC** çalışır.")

H("6.5 Doğruluk için alınan önlemler", 2)
B([
    "Etiket **talimattan** gelir; programın tahmini etikete karışmaz.",
    "Her görevin ilk 1,5–5 saniyesi kaydedilmez; kişi pozisyon alırken çekilen kareler veriyi kirletmez.",
    "Uyulmayan görev **r** ile tekrarlanır, hatalı kısmı geçersiz sayılır.",
    "Her katılımcı için taze, kişiye özel 30 sn tarama yapılır.",
    "Kamera görüntüsü bozulursa (siyah ekran vb.) o görev geçersiz sayılıp baştan başlar.",
    "Fotoğraflar yarım saniyede bir çekilir; dosya adında kişi kodu ve görev adı yazar.",
])

# ---------------------------------------------------------------- 7
H("7. Verilerin kaydedilmesi")
P("Kayıt **kendiliğinden** yapılır. Programın her açılışında `logs` klasöründe yeni bir oturum klasörü oluşur:")
CODE([
    "logs/                                ← ASIL veri seti (sadece gerçek katılımcılar)",
    "└── session_20261202_153857_K01/     ← tarih_saat_kişi kodu",
    "    ├── session_info.json            ← kişi, mod, cihaz, kamera, kalibrasyon, ayarlar,",
    "    │                                   geçersiz görevler",
    "    ├── labels.csv                   ← saniyede 5 satır, tüm ölçümler + etiketler",
    "    ├── calibration_153812.csv       ← 30 sn tarama (hepsi 1 ODAKLI)",
    "    └── frames/",
    "        ├── 1_ODAKLI/                K01_01_p1_odakli_<ms>.jpg  (+ .npy)",
    "        ├── 2_DIKKAT_DAGINIK/        K01_02_p2_dikkat_<ms>.jpg  (+ .npy)",
    "        ├── 3_DIKKAT_DAGINIK_ASAGI/  K01_03_p3_asagi_<ms>.jpg   (+ .npy)",
    "        └── 4_KISI_YOK/              K01_04_p4_yok_<ms>.jpg     (+ .npy)",
    "",
    "logs_deneme/                         ← deneme kayıtları (K00 veya --deneme)",
    "logs_silinen/                        ← silinenler (çöp kutusu, geri alınabilir)",
    "logs_bekleyen/                       ← kayıt sürerken burada; ESC sonrası seçime göre taşınır",
])
B([
    "**.jpg:** kamera fotoğrafı. Toplama modunda 0,5 sn'de bir, serbest modda 2 sn'de bir.",
    "**.npy:** aynı karedeki 478 yüz noktası (x, y, z). Model eğitiminde fotoğraf yerine bu da kullanılabilir.",
    "Fotoğraf, varsa elle/talimat etiketinin klasörüne; yoksa programın kararının klasörüne gider.",
    "CSV her satırdan sonra diske yazılır; program beklenmedik kapansa da veri kaybolmaz.",
    "Program kapanınca terminale etiketlere göre satır sayısı özeti yazılır.",
])

H("7.1 labels.csv sütunları", 2)
T(["Sütun", "Açıklama"], [
    ["kisi, mod", "Katılımcı kodu; `toplama` veya `serbest`"],
    ["gorev, gorev_no", "Toplama modundaki görev adı ve sıra numarası (tekrarlanan görev yeni numara alır)"],
    ["gecerli", "**1** = kullan, **0** = tekrar edilmiş / yarıda kalmış görev (eğitimde kullanma)"],
    ["timestamp, datetime", "Zaman"],
    ["etiket_no, etiket, ana_etiket", "Programın kararı (1–4) ve 3 sınıflı karşılığı"],
    ["elle_etiket_no, elle_etiket, elle_ana_etiket", "**Gerçek etiket**: toplama modunda talimattan, serbest modda tuşla. Eğitimde bu kullanılır."],
    ["detay, anlik_detay", "İç durum: SAGA / SOLA / ASAGI_BAKIYOR … (yumuşatılmış ve anlık)"],
    ["reason", "Kararı neyin verdiği: göz / baş / gözler kapalı"],
    ["face_present", "Yüz görünüyor mu (1/0)"],
    ["gaze_yaw_deg, gaze_pitch_deg", "Bakış açısı (baş + göz), derece. yaw +: kişinin soluna; pitch +: aşağı"],
    ["eye_yaw_deg, eye_pitch_deg, eyes_valid", "Gözün baş içindeki açısı ve iris ölçümünün geçerli olup olmadığı"],
    ["yaw_deg, pitch_deg, roll_deg", "Baş açıları, derece"],
    ["yaw_ratio, pitch_ratio, dyaw, dpitch", "Eski yöntemle baş yönü (karşılaştırma için)"],
    ["blink_left, blink_right, look_down, eyes_closed_long", "Göz kırpma, gözle aşağı bakma, uzun süre göz kapalı"],
    ["image_file", "O satıra ait fotoğraf (varsa)"],
], [5.6, 11.0])

H("7.2 Veriyi kullanırken", 2)
B([
    "Sadece `gecerli = 1` satırlarını kullanın.",
    "Etiket olarak `elle_etiket` sütununu kullanın; programın `etiket` sütunu sadece karşılaştırma içindir.",
    "`calibration_*.csv` dosyaları da 1 ODAKLI verisi olarak eklenebilir.",
    "Modeli test ederken **kişi bazında ayırın**: aynı kişi hem eğitimde hem testte olmasın (örn. 12 kişi eğitim, 3 kişi test).",
    "Programın doğruluğunu ölçmek için `etiket` ile `elle_etiket` karşılaştırılabilir.",
])

# ---------------------------------------------------------------- 8
H("8. Deneme kayıtları, silme ve düzeltme")
H("8.1 Deneme verisi neyi etkiler?", 2)
T(["Soru", "Cevap"], [
    ["Kodu etkiler mi?", "**Hayır.** Program kayıtlardan bir şey öğrenmez; kurallar sadece o anki 30 sn taramaya göre çalışır."],
    ["Programın doğruluğunu etkiler mi?", "**Hayır.** Program her açılışta o kişi için yeni bir 30 sn tarama yapar; deneme kaydının taraması yalnızca kendi oturum klasörüne yazılır."],
    ["Veri setini etkiler mi?", "**Hayır**, çünkü deneme kayıtları ayrı klasöre (`logs_deneme/`) gider. Model eğitiminde sadece `logs/` klasörü kullanılır."],
], [5.0, 11.6])
H("8.2 Deneme nasıl yapılır?", 2)
B([
    "Katılımcı kodu olarak **K00** yazın: `python main.py --collect --kisi K00`. K00 her zaman denemedir.",
    "Başka bir kodla deneme yapmak isterseniz sonuna `--deneme` ekleyin: `python main.py --collect --kisi K005 --deneme`.",
    "Deneme olduğunda başlangıç ekranında sarı renkte **DENEME VERİ TOPLAMA** yazar ve terminalde `[DENEME]` uyarısı çıkar.",
    "K00 kayıtları asıl veri setine taşınamaz (araç buna izin vermez).",
    "İlk testten kalan eski oturum (`session_20261202_151524`) da `logs_deneme/` klasörüne taşındı; `logs/` şu an boş ve sadece gerçek katılımcılar için.",
])
H("8.3 Kayıt sırasında hata yaparsanız", 2)
B([
    "**r** tuşu: Görev baştan başlar, hatalı kısmın fotoğrafları silinir ve CSV satırları `gecerli = 0` olur.",
    "**ESC**: Kayıt yarıda kalır; o ana kadarki veri durur. Sonradan tamamen silebilirsiniz.",
])
H("8.4 Kayıttan sonra: veri_yonet.py aracı", 2)
P("Terminalde proje klasöründeyken çalıştırılır. **Hiçbir şey kalıcı olarak silinmez**: silinenler "
  "`logs_silinen/` klasörüne taşınır ve geri alınabilir. Oturum yerine kişi kodu (K001) ya da klasör adının "
  "bir parçası yazılabilir; aynı kişinin birden fazla oturumu varsa tam klasör adı istenir.")
T(["Ne yapmak istiyorsunuz?", "Komut"], [
    ["Asıl veri setindeki oturumları ve etiket sayılarını görmek", "`python veri_yonet.py liste`"],
    ["Deneme oturumlarını görmek", "`python veri_yonet.py liste --deneme`"],
    ["Silinenleri görmek", "`python veri_yonet.py liste --silinen`"],
    ["Bir oturumun görevlerini görmek (görev no, etiket, satır, fotoğraf, programın doğruluğu)", "`python veri_yonet.py goster K001`"],
    ["Bir görevi geçersiz yapmak (örn. kişi yanlış yöne baktı)", "`python veri_yonet.py gorev-sil K001 4`"],
    ["Birden fazla görevi, nedeniyle geçersiz yapmak", "`python veri_yonet.py gorev-sil K001 4 7 --neden \"yanlis yone bakti\"`"],
    ["Geçersiz yapılan görevi geri almak", "`python veri_yonet.py gorev-geri K001 4`"],
    ["Bir görevin etiketini değiştirmek (1 / 2 / 3 / 4)", "`python veri_yonet.py etiket-degistir K001 9 2`"],
    ["Bütün oturumu silmek (çöp kutusuna)", "`python veri_yonet.py sil K001`"],
    ["Silinen oturumu geri getirmek", "`python veri_yonet.py geri-al K001`"],
    ["Bekleyen kayıtları görmek (seçim yapılmadan kapananlar)", "`python veri_yonet.py liste --bekleyen`"],
    ["Oturumu denemeden / bekleyenden asıl veri setine almak", "`python veri_yonet.py tasi K005 --asil`"],
    ["Oturumu asıl veri setinden denemeye almak", "`python veri_yonet.py tasi K005 --deneme`"],
    ["**Bir deneme kaydını (K00) gerçek veri setine almak** (kodunu değiştirerek)", "`python veri_yonet.py kod-degistir session_20261203_120457_K00 K001 --asil` (klasör adı, CSV ve fotoğraf adları yeni koda göre değişir)"],
    ["Bir kaydın katılımcı kodunu düzeltmek (yanlış kod yazıldıysa)", "`python veri_yonet.py kod-degistir <oturum> K003`"],
], [9.0, 7.6])
H("8.5 Kayıtları açıp kontrol etmek", 2)
N([
    "`3_VERI_DUZENLE.bat` → `python veri_yonet.py goster K001`: bölümler, etiketleri, satır ve fotoğraf sayıları.",
    "Proje klasöründe `logs` (ya da `logs_deneme`) → `session_..._K01` → `frames` klasörüne girin. Dört klasör vardır: `1_ODAKLI`, `2_DIKKAT_DAGINIK`, `3_DIKKAT_DAGINIK_ASAGI`, `4_KISI_YOK`. Fotoğrafları gezin; örneğin `1_ODAKLI` içinde telefona bakan bir fotoğraf varsa o bölüm yanlıştır.",
    "Dosya adındaki ikinci sayı bölüm numarasıdır: `K01_03_p3_asagi_….jpg` → bölüm 3.",
    "Yanlış bölümü silin (`gorev-sil K001 3`) ya da etiketini değiştirin (`etiket-degistir K001 3 1`).",
    "Denemedeki kayıt doğruysa gerçek veri setine alın: `python veri_yonet.py tasi K001 --asil`.",
])

H("8.6 Kare kare inceleme ve silme", 2)
P("Bir bölümün tamamı değil de yalnızca bazı kareleri hatalıysa (ör. kişi \"aşağı/telefon\" bölümünde bir an "
  "kağıda not aldı) bölümü silmek yerine yalnızca o kareleri silin:")
N([
    "**`5_KARE_INCELE.bat`** dosyasına çift tıklayın, katılımcı kodunu (ör. K011) yazın. İsterseniz yalnızca bir "
    "bölümün numarasını da yazın.",
    "Fotoğraflar büyük olarak tek tek gösterilir; üstte etiket, programın tahmini ve **netlik** yazar. Önce şüpheli "
    "kareler gelir: programın etikete **uymadığı** kareler ve **bulanık olabilecek** kareler (Laplacian varyansı, kaydın "
    "kendi ortalamasının %60'ının altı).",
    "**D / sağ ok** sonraki, **A / sol ok** önceki, **W / S** 10 kare ileri/geri.",
    "Hatalı karede **X**: kare kırmızı çerçeveyle \"SILINECEK\" olarak işaretlenir (tekrar X kaldırır).",
    "Bitince **ESC**: işaretli kareler silinir (çöp klasörüne). **Q** hiçbir şey silmeden çıkar.",
    "Sonunda `goster` çıktısında her bölümde kaç kare silindiği görünür.",
])
P("Komutla: `python veri_yonet.py kare-sil K011 <kare.jpg> ...`, geri almak için `python veri_yonet.py kare-geri K011 <kare.jpg>`. "
  "Bir kare silinince o kareye ait ±0,25 sn'lik CSV satırları da eğitimden çıkarılır.")
NOTE("**Etiket kuralı (3 Aralık):** kağıda not alma / kitaptan okuma kareleri veri setine alınmaz; görüldüğünde "
     "kare kare silinir. Kayıtlarda katılımcılardan kağıtla çalışmamaları istenebilir.")

H("8.7 Örnek: bir hatayı düzeltmek", 2)
N([
    "`python veri_yonet.py goster K003` yazın ve görev numaralarına bakın.",
    "Diyelim 6 numaralı görevde (\"goz_saga\") kişi başını da çevirdi; bu görev yine 2 DIKKAT_DAGINIK olduğu için etiketi doğrudur, bir şey yapmanıza gerek yok.",
    "Diyelim 9 numaralı görevde (\"yukari\") kişi talimatı anlamadı ve ekrana bakmaya devam etti: `python veri_yonet.py gorev-sil K003 9 --neden \"talimati anlamadi\"`.",
    "Tekrar `goster K003` ile kontrol edin: 9 numaralı görev **GECERSIZ** görünür, fotoğrafları `logs_silinen/` klasörüne taşınmıştır.",
    "Yanlışlıkla sildiyseniz: `python veri_yonet.py gorev-geri K003 9`.",
])
NOTE("**Elle düzenleme yapmayın:** `labels.csv` dosyasını Excel ile açıp kaydetmek ondalık ayırıcıları (nokta/virgül) "
     "ve Türkçe karakterleri bozabilir. Değişiklikleri `veri_yonet.py` ile yapın; sadece bakmak için açabilirsiniz.")
NOTE("**Not:** Kayıt sırasında **r** ile tekrarlanan görevin fotoğrafları o anda silinir; bunlar geri gelmez, "
     "sadece CSV satırları geri alınabilir. Sonradan `gorev-sil` ile silinenlerin fotoğrafları ise geri gelir.")

# ---------------------------------------------------------------- 9
H("9. Ayarlar (config.py)")
P("Tüm eşik ve süreler `config.py` dosyasındadır. En sık değiştirilebilecekler:")
T(["Ayar", "Değer", "Ne işe yarar"], [
    ["KAMERA", "None", "USB webcam takılıysa ve program dahili kamerayı açıyorsa 1 yapın"],
    ["CALIBRATION_SECONDS", "30", "Ekran + klavye taramasının süresi"],
    ["GAZE_YAW_MARGIN_DEG", "7", "Bakış, taranan alanın sağına/soluna bu kadar taşarsa hâlâ odaklı"],
    ["GAZE_PITCH_MARGIN_DEG", "7", "Klavyenin bu kadar altına bakmak → aşağı bakıyor"],
    ["HEAD_YAW_MARGIN_DEG / HEAD_PITCH_MARGIN_DEG", "12 / 12", "Baş için pay (göze göre geniş)"],
    ["EYE_SMOOTH", "0.5", "Göz açısı yumuşatma (1 = yok, küçüldükçe daha yumuşak)"],
    ["EYE_CLOSED_THRESHOLD / SLEEP_SECONDS", "0.55 / 1,5 sn", "Gözler bu kadar kapalı kalırsa uyukluyor"],
    ["ABSENT_SECONDS", "2 sn", "Yüz bu kadar görünmezse kişi yok"],
    ["SMOOTH_WINDOW_SEC", "1 sn", "Ekrandaki yüzün titrememesi için yumuşatma süresi"],
    ["LOG_HZ", "5", "CSV'ye saniyede kaç satır yazılır"],
    ["IMAGE_EVERY_SEC / COLLECT_IMAGE_EVERY_SEC", "2 / 0,5 sn", "Fotoğraf sıklığı (serbest / toplama)"],
    ["COLLECT_PROTOCOL", "13 görev", "Toplama modunun görevleri, talimatları ve süreleri"],
    ["MIRRORED", "False", "Kamera ayna görüntüsü veriyorsa ve sağ/sol ters çıkıyorsa True yapın"],
], [6.4, 2.6, 7.6])

# ---------------------------------------------------------------- 9
H("10. Sorun giderme")
T(["Belirti", "Ne yapmalı"], [
    ["Kamera açılışta takılıyor veya siyah görüntü veriyor",
     "Kamera kilitlenmiş. Aygıt Yöneticisi → Kameralar → **HP HD Camera** → sağ tık → **Cihazı kaldır**, sonra bilgisayarı **yeniden başlatın**."],
    ["Ekranda \"KAMERA GORUNTU VERMIYOR\" yazıyor",
     "Kamera kapağını ve kamerayı kullanan başka uygulamaları (Zoom, Teams, Kamera) kontrol edin. Bu sırada kayıt durur."],
    ["\"Yuzun gorunmuyor\" yazıyor", "Kameraya yaklaşın, yüzünüzü ışığa dönün, arkadaki güçlü ışığı kapatın."],
    ["Ekrana/klavyeye bakarken kızgın yüz çıkıyor",
     "**k** ile taramayı yeniden yapın; köşelere ve klavyenin uçlarına mutlaka uğrayın. Sürerse `GAZE_YAW_MARGIN_DEG` / `GAZE_PITCH_MARGIN_DEG` değerini 1–2 artırın. **d** ile kararın göz mü baş mı olduğuna bakın."],
    ["Sağa bakınca \"sola\" diyor", "`config.py` içinde `MIRRORED = True` yapın."],
    ["Tuşlar çalışmıyor", "Programın penceresine bir kez tıklayın (terminal seçiliyse tuşlar ona gider)."],
    ["Bip sesi gelmiyor", "Bilgisayarın sesini açın. Görevler süre dolunca yine de kendiliğinden ilerler."],
], [5.4, 11.2])

# ---------------------------------------------------------------- 10
H("11. Önemli uyarılar ve sonraki adımlar")
H("11.1 Uyarılar", 2)
B([
    "Programı her zaman **q** (toplama modunda **ESC**) ile kapatın; X veya Ctrl+C kamerayı kilitler.",
    "Toplanan fotoğraflar katılımcıların **yüzünü** içerir; bu kişisel veridir. Katılımcılardan önceden yazılı izin (onam) alın, verinin ne için kullanılacağını söyleyin ve dosyalarda isim yerine **K001, K002** gibi kodlar kullanın. Kod–isim eşleşmesini ayrı ve güvenli bir yerde tutun.",
    "Klavyeye bakmak odaklı sayıldığı için klavye hizasında tutulan telefon ayırt edilemez.",
    "Kod henüz **Raspberry Pi üzerinde denenmedi**; Pi'de hız (FPS) ve eşikler yeniden kontrol edilmeli.",
    "Göz ölçümü 640x480 çözünürlükte biraz titrek olabilir. Gerekirse kamera 1280x720'ye çıkarılabilir; bu Pi'de hızı düşürür.",
])
H("11.2 Sonraki adımlar", 2)
N([
    "Kendinizle deneme toplaması (`--kisi K00`); görev süreleri ve talimatlar uygun mu kontrol edin, `python veri_yonet.py goster K00` ile sonucu inceleyin.",
    "10–15 katılımcıyla veri toplama (K001 … K015).",
    "Raspberry Pi 5 üzerinde kurulum ve test; Pi kamerasını laptop kamerasının üstüne yerleştirme.",
    "Toplanan veriyle bir model eğitme (kişi bazında eğitim/test ayrımıyla) ve kural tabanlı sistemle karşılaştırma.",
    "Veri yetmezse hazır veri setlerinden destek (BIWI, MPIIFaceGaze, UTA-RLDD, DAiSEE; ayrıntılar `PROJE_NOTLARI.md`).",
])

H("12. Veri seti ve model eğitimi")
H("12.1 Veri seti nerede?", 2)
T(["Ne", "Nerede"], [
    ["**Gerçek veri seti** (eğitimde kullanılan)", "`buddy_proje_mediapipe\\logs\\` → her kişi için `session_<tarih>_<saat>_K00X` klasörü"],
    ["Bir kişinin fotoğrafları", "`logs\\session_…_K003\\frames\\1_ODAKLI`, `2_DIKKAT_DAGINIK`, `3_DIKKAT_DAGINIK_ASAGI`, `4_KISI_YOK` (her .jpg'nin yanında .npy landmark ve .yolo.json)"],
    ["Bir kişinin tüm ölçümleri ve etiketleri", "`logs\\session_…_K003\\labels.csv`"],
    ["Eğitim için hazırlanmış toplu dosyalar", "`egitim\\veri\\` → `ornekler.csv` (her fotoğrafın etiketi ve kişisi), `ozellikler_B.npy`, `ozellikler_C.npy`, `goruntuler_D.npy`"],
    ["Eğitilmiş modeller", "`egitim\\modeller\\` → `model_B.joblib`, `model_C.joblib`, `model_D.onnx`"],
    ["**Fotoğrafsız veri seti (Excel)**", "`veri_seti_olculer\\odak_buddy_veri_seti.xlsx` (ve .csv): ölçümler + gerçek etiket, yüz fotoğrafı yok, paylaşılabilir. Güncellemek için: `python veri_seti_disa_aktar.py`. Bununla eğitim: `python egitim\\egit_csv.py` (doğrulama ~%89)"],
    ["Sonuçlar ve grafikler", "`egitim\\sonuclar\\` → `ozet.md`, `karsilastirma.png`, `karisiklik_matrisleri.png`, `kisi_dogruluk.png`, `B_adim_adim.png`"],
    ["Denemeler / silinenler / bekleyenler", "`logs_deneme\\`, `logs_silinen\\`, `logs_bekleyen\\` (eğitime girmez)"],
], [5.4, 11.2])
P("Veri setinin özetini görmek için: `3_VERI_DUZENLE.bat` → `python veri_yonet.py liste`.")

H("12.2 Modeller", 2)
T(["Model", "Ne kullanır", "Ders açısından"], [
    ["A. Kural tabanlı", "MediaPipe açıları + elle seçilmiş eşikler (kayıt sırasında ekrandaki yüz)", "Karşılaştırma tabanı"],
    ["B. Klasik görüntü işleme + SVM", "Gri ton, CLAHE, afin hizalama, solvePnP baş pozu, EAR, Otsu eşikleme + morfoloji ile göz bebeği, HOG, LBP, Haar; PCA + SVM", "Görüntü işleme yöntemleri burada"],
    ["C. MediaPipe + Random Forest", "MediaPipe bakış/baş açıları, göz ölçüleri, 478 landmark (PCA)", "Derin ağdan gelen öznitelik + klasik öğrenme"],
    ["D. CNN (MobileNetV3)", "Ham kare, transfer öğrenme", "Uçtan uca derin öğrenme"],
], [4.0, 9.0, 3.6])
P("Model B'nin her adımı `egitim\\sonuclar\\B_adim_adim.png` görselinde tek bir kare üzerinde gösterilir "
  "(yeniden üretmek için: `python egitim\\adim_adim_gorsel.py`). Yöntemlerin teorisi proje raporunun 8. bölümündedir.")

H("12.3 Modelleri eğitmek (yeni kişiler eklendikçe)", 2)
N([
    "Yeni katılımcıları normal şekilde kaydedip gerçek veri setine alın.",
    "Proje klasöründe **`4_MODEL_EGIT.bat`** dosyasına çift tıklayın ve bir tuşa basın.",
    "Sırasıyla: veri hazırlanır → A, B, B+K, C, C+K eğitilir (birkaç dakika) → D (CNN) eğitilir (**~1 saat**) → sonuçlar, grafikler ve **proje raporu** otomatik güncellenir.",
    "Bitince `egitim\\sonuclar\\ozet.md` dosyasını ve grafikleri açın.",
])
NOTE("Eğitim kamerayı kullanmaz; pencereyi kapatmak kamerayı kilitlemez. Ama yarıda kalan eğitim baştan yapılmalıdır.")

H("12.4 Sonuçları okumak", 2)
B([
    "**Bölme:** kişilerin %20'si (`egitim/veri/test_kisileri.json`) en başta **test seti** olarak ayrılır ve eğitimde hiç kullanılmaz. Kalan kişilerde modeller 4 katlı **kişi bazında çapraz doğrulama** ile karşılaştırılır (doğrulama). En sonda her model bir kez test kişilerinde ölçülür.",
    "**Kişi bazında:** bir kişinin fotoğrafları ya tamamen eğitimde ya tamamen testtedir; böylece sonuç, sistemin yeni birinde ne kadar doğru çalışacağını gösterir.",
    "**Doğruluk:** doğru tahmin edilen fotoğrafların oranı.",
    "**Makro F1:** dört sınıfın F1 skorlarının ortalaması; sınıflar dengesiz olduğunda doğruluktan daha adil bir ölçüdür.",
    "**3 sınıf doğruluk:** 2 ve 3 birleştirilince (odaklı / dikkat dağınık / yok).",
    "**Karışıklık matrisi:** satır gerçek etiket, sütun modelin tahmini; köşegen doğru tahminlerdir. Örneğin 2 ile 3'ün karışması, modelin dikkat dağınıklığının türünü ayırmakta zorlandığını gösterir.",
])
if results:
    CAP_K("Güncel sonuçlar (doğrulama: 4 katlı kişi bazında; test: hiç görülmemiş kişiler)")
    T(["Model", "Doğrulama doğruluk", "Doğrulama makro F1", "Test doğruluk"],
      [[MODEL_NAMES[k], f"{r['cv']['dogruluk']:.3f}", f"{r['cv']['makro_f1']:.3f}", f"{r['test']['dogruluk']:.3f}"]
       for k, r in results.items()], [6.0, 3.6, 3.6, 3.4])

H("12.5 Raspberry Pi 5 (4 GB) için", 2)
B([
    "YOLO artık **ONNX** biçiminde (`models\\yolo11n.onnx`) ve **OpenCV DNN** ile çalışır; Pi'de PyTorch/ultralytics kurmaya gerek yoktur (`config.py` → `YOLO_BACKEND = \"onnx\"`). Aynı sonuçları verir, 3 kat daha hızlıdır.",
    "CNN (D) da ONNX olarak kaydedilir (`egitim\\modeller\\model_D.onnx`).",
    "Pi'ye gereken kurulum: `sudo apt install python3-picamera2`, `pip install mediapipe opencv-python pynput scikit-learn joblib`.",
    "**Kamera gerekli:** Pi'nin karar verebilmesi için kendi kamerası olmalı. En kolayı bir **USB web kamerası** (720p yeterli); Pi kamera modülü de olur, program ikisini de kendisi bulur. Kamerayı dizüstü kamerasına benzer konuma koyun (ekranın üstü, göz hizası). Mümkünse Pi'de 1–2 kişilik kısa bir kayıtla deneyin.",
])

H("Proje dosyaları", 2)
T(["Dosya", "Görevi"], [
    ["main.py", "Ana program: kamera döngüsü, kalibrasyon, ekran, tuşlar"],
    ["1_DENEME_BASLAT.bat", "Çift tıkla: K00 deneme, etiket paneli (logs_deneme)"],
    ["2_KAYIT_BASLAT.bat", "Çift tıkla: katılımcı kodu sorar, etiket paneliyle gerçek kayıt (logs); arka arkaya birden fazla kişi"],
    ["3_VERI_DUZENLE.bat", "Çift tıkla: kayıtları listeler, silme/düzeltme komutlarını gösterir"],
    ["veri_yonet.py", "Kayıtları listeleme, silme, geri alma, etiket düzeltme"],
    ["4_MODEL_EGIT.bat", "Çift tıkla: veriyi hazırla, 4 modeli eğit ve karşılaştır, raporu güncelle"],
    ["5_KARE_INCELE.bat / kare_incele.py", "Çift tıkla: bir kaydın karelerini tek tek gez, hatalıları işaretleyip sil"],
    ["0_KURULUM.bat", "Çift tıkla: gerekli kütüphaneleri kurar (yeni bilgisayarda bir kere)"],
    ["README.md, EKIP_KAYIT_TALIMATI.md", "GitHub sayfası: projenin açıklaması ve ekip için kayıt talimatı"],
    ["6_CANLI_DENE.bat", "Çift tıkla: programın KENDİ kararıyla yüz gösterdiği canlı mod; hiçbir şey kaydedilmez. Kararı eğitilmiş 2 sn modeli verir"],
    ["model_karar.py", "Ekrandaki yüzü belirleyen eğitilmiş model (13 ölçüm + son 2 sn, Random Forest); başka modele geçmek için config.KARAR_MODELI (A, B, BK, C, CK, D, C2sn)"],
    ["Modeller/", "Her model ayrı klasörde: DENE_*.bat (o modelle canlı deneme), EGIT.bat, canli.py, model dosyası, Word raporu (kodlar ekte)"],
    ["egitim/", "Model eğitimi: ozellikler.py (B/C öznitelikleri), veri_hazirla.py, egit_klasik.py (A/B/C), egit_cnn.py (D), sonuc_raporu.py, adim_adim_gorsel.py"],
    ["models/yolo11n.onnx", "YOLO'nun ONNX hali (OpenCV DNN ile, PyTorch'suz)"],
    ["panel.py", "Etiket paneli (--panel): .1. .2. .3. .4. ile elle etiket"],
    ["phone_detector.py", "YOLO11n ile telefon ve kişi tespiti (arka planda)"],
    ["overlay.py", "Kamera görüntüsüne landmark, iris, baş/bakış okları ve YOLO kutularını çizer"],
    ["models/yolo11n.pt", "YOLO11 nano modeli (COCO)"],
    ["Odak_Buddy_Proje_Raporu.docx", "Ders için teknik proje raporu (claude_devam/rapor_olustur.py üretir)"],
    ["collect.py", "Yönlendirmeli veri toplama modu (--collect)"],
    ["config.py", "Tüm ayarlar, etiketler, görev listesi"],
    ["camera.py", "Pi'de Picamera2, bilgisayarda webcam (Windows'ta DirectShow)"],
    ["focus_detector.py", "MediaPipe ile baş açısı, iris → göz açısı, göz kırpma"],
    ["state_classifier.py", "30 sn tarama kalibrasyonu, kurallar, yumuşatma"],
    ["faces.py", "Gülen, kızgın, şaşkın yüz çizimleri"],
    ["data_logger.py", "CSV, fotoğraf ve oturum bilgisi kaydı"],
    ["models/face_landmarker.task", "MediaPipe yüz modeli"],
    ["PROJE_NOTLARI.md, README.md", "Kısa notlar ve kurulum"],
], [5.2, 11.4])

PAGEBREAK()
H("EK: Katılımcı takip çizelgesi")
P("Yazdırıp kayıt sırasında doldurun. Kod–isim eşleşmesini bu kâğıtta tutun, bilgisayardaki dosyalara isim yazmayın.")
T(["Kod", "Ad Soyad", "Tarih", "Onam", "Gözlük", "Işık / not", "Silinen görev"],
  [[f"K{i:03d}", "", "", "☐", "☐", "", ""] for i in range(1, 16)],
  [1.4, 4.0, 2.0, 1.4, 1.6, 3.6, 2.6])

# alt bilgi: sayfa numarasi
for s in doc.sections:
    fp = s.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("Odak Buddy – Kullanım ve Kayıt Kılavuzu  ·  sayfa ")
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
