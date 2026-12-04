"""Modeller/ klasorunu doldurur: her model icin ayri klasor.

Her klasorde:
  DENE_<ad>.bat   o modelle canli deneme (kamera; hicbir sey kaydedilmez)
  EGIT.bat        yalnizca o modeli yeniden egitir, sonra bu betigi calistirip klasoru gunceller
  canli.py        modelin canli programdaki kodu (elle yazilir, bu betik dokunmaz; A'da yok)
  model_*         egitilmis model (egitim/modeller/ klasorunden kopya)
  sonuclar/       metrikler (json) ve karisiklik matrisi
  <ad>_Model_Raporu.docx   ne, nasil, egitim, sonuc, neden, kodlar (ek)

Kullanim: python claude_devam/model_klasorleri.py   (Word dosyalari acik olmamali)
"""
import ast
import json
import re
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MOD = ROOT / "Modeller"
EM = ROOT / "egitim" / "modeller"
ES = ROOT / "egitim" / "sonuclar"
NAMES = ["ODAKLI", "DIKKAT_DAGINIK", "DIKKAT_DAGINIK_ASAGI", "KISI_YOK"]
ACCENT = RGBColor(0x1F, 0x4E, 0x79)

HIZ = json.loads((ES / "hiz.json").read_text(encoding="utf-8")) if (ES / "hiz.json").exists() else {}
MP = HIZ.get("mediapipe_ms", 0)
MS = {"A": MP, "B": MP + HIZ.get("B_oznitelik_ms", 0) + HIZ.get("B_tahmin_ms", 0),
      "C": MP + HIZ.get("C_oznitelik_ms", 0) + HIZ.get("C_tahmin_ms", 0),
      "D": HIZ.get("D_onnx_opencv_ms", 0), "C2sn": MP + 13.1}
MS.update(BK=MS["B"], CK=MS["C"])


def yz(v):
    """0.934 -> %93,4"""
    return f"%{v * 100:.1f}".replace(".", ",")


def sayi(v):
    return f"{v:.3f}".replace(".", ",")


def metr(ad):
    p = ES / f"metrikler_{ad}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


# ------------------------------------------------------------------ model bilgileri
ORTAK_CANLI = ("model_karar.py", ["OgrenenModel", "make_classifier"])
MODELLER = {
    "A": dict(
        klasor="A_Kurallar", varyant=["A"], dosyalar=[],
        baslik="Model A — Kural tabanlı sistem",
        ne="Eğitilmiş bir model değil: kararı **elle yazdığımız açı kuralları** verir. Her kişi başta 30 sn ekranı ve "
           "klavyeyi gözüyle tarar; taramada görülen bakış/baş açılarının aralığı (+ pay) \"odaklı bölge\" olur. Bakış bu "
           "bölgenin dışına çıkınca dikkat dağınık sayılır.",
        adimlar=["MediaPipe yüzü bulur; baş açısı (dönüşüm matrisinden) ve göz bebeği konumu (iris) ölçülür.",
                 "Bakış açısı = baş açısı + göz açısı (derece).",
                 "30 sn taramadan odaklı bölge: açıların %1–%99 aralığı + güvenlik payı.",
                 "Sırayla kurallar: YOLO telefon gördüyse → ASAGI; bakış/baş bölgenin sağında/solunda → DIKKAT; gözler "
                 "uzun süre kapalı → ASAGI (uyuklama); bakış/baş aşağıda → ASAGI; yüz 2 sn yoksa → KISI_YOK; hiçbiri "
                 "değilse → ODAKLI.",
                 "Titremeyi azaltmak için son 1 sn'nin çoğunluk oyu ekranda gösterilir."],
        egitim=["Eğitim yok. Değerlendirme: kayıt sırasında kuralın verdiği karar (`etiket` sütunu) ile kişinin elle "
                "verdiği etiket karşılaştırılır (`egitim/egit_klasik.py A`)."],
        neden="Sınırlar elle seçildi ve keskin: bakış 1 derece fazla olunca karar değişir. Ölçümleri tek tek kontrol "
              "eder, birlikte değerlendiremez (ör. \"baş biraz eğik + göz aşağı + telefon güveni düşük\"). Taramadaki "
              "pay oranları da elle seçildi. Yine de veri gerektirmemesi ve açıklanabilir olması avantajı.",
        guclu=["Veri ve eğitim gerektirmez, her kararın nedeni bellidir (ekranda \"göz\" / \"baş\" yazar).",
               "En hızlısı: yalnızca MediaPipe süresi."],
        zayif=["Elle eşikler kişiden kişiye uymayabilir; ODAKLI ↔ ASAGI ve yana bakma karışıyor.",
               "Yeni durum eklemek için kural yazmak gerekir."],
        hoca="\"İlk sürümde kararı açı eşikleriyle verdik. Kişiye özel 30 sn tarama yapsa da doğruluk %81'de kaldı; "
             "öğrenen modellere geçmemizin nedeni bu.\"",
        kod=[("state_classifier.py", ["_range", "Calibration", "StateClassifier"]), ("main.py", ["calibrate"]),
             ("egitim/egit_klasik.py", ["evaluate_A", "metrics"])],
    ),
    "B": dict(
        klasor="B_Klasik_Goruntu_Isleme", varyant=["B", "BK"], dosyalar=["model_B.joblib", "model_BK.joblib"],
        baslik="Model B ve B+K — Klasik görüntü işleme + SVM",
        ne="Yüzün yeri MediaPipe'tan alınır; bundan sonraki her adım **klasik görüntü işlemedir** (ders konuları): "
           "kontrast iyileştirme, hizalama, solvePnP ile baş pozu, Otsu eşikleme + morfoloji ile göz bebeği, HOG ve LBP "
           "doku öznitelikleri. Karar **SVM** (RBF çekirdek) ile verilir. B+K'da kişinin 30 sn taramasına göre bağıl "
           "açılar da eklenir.",
        adimlar=["Ön işleme: gri ton → CLAHE (yerel histogram eşitleme) → Gauss bulanıklaştırma.",
                 "Yüz hizalama: iki göz merkezi sabit noktalara gelecek şekilde afin dönüşüm (96×96).",
                 "Baş pozu: 6 yüz noktası + genel 3B yüz modeli → solvePnP (MediaPipe ile r = 0,97).",
                 "Göz açıklığı: EAR (göz en-boy oranı).",
                 "Göz bebeği: göz bölgesi → maske → Otsu eşikleme → morfolojik açma/kapama → en büyük kontur → ağırlık "
                 "merkezi.",
                 "Doku: göz şeridi ve yüzden HOG, gözlerden LBP histogramı. Yüz yoksa Haar cascade (Viola-Jones) ile aranır.",
                 "YOLO bilgisi (telefon güveni, kişi var mı) eklenir. B+K: taramaya göre 9 bağıl açı.",
                 "Ölçekleme + PCA (HOG 40+40, LBP 20 boyut) → SVM → 4 etiket. Ekranda son 1 sn çoğunluk oyu."],
        egitim=["Veri: 19 kişinin elle etiketli 6.604 fotoğrafı (her ~2 sn'de bir kaydedilen kareler).",
                "Bölme: 3 test kişisi (K001, K005, K014) ayrı; kalan 16 kişide kişi bazında 4 katlı çapraz doğrulama.",
                "SVM: C = 10, gamma = scale, sınıf ağırlıkları dengeli. Son model 16 kişinin tamamıyla eğitildi.",
                "Komut: `python egitim/veri_hazirla.py` (öznitelikler) → `python egitim/egit_klasik.py B BK`."],
        neden="Baş açısını iyi ölçüyor ama zayıf yeri **göz**: 640×480 görüntüde göz bebeği birkaç piksel ve Otsu eşikleme "
              "ışığa/gözlüğe çok duyarlı. HOG ve LBP görünüş öznitelikleri kişiye özgü (yüz şekli, gözlük, saç), yeni "
              "kişiye iyi genellenmiyor. En çok ODAKLI ↔ ASAGI (klavye ↔ telefon) karışıyor. Kalibrasyon (K) kaba "
              "ölçümlere kişisel referans verdiği için +2,0 puan katıyor.",
        guclu=["Derste anlatılan yöntemlerin hepsini somut olarak gösterir; her adım görselleştirilebilir (B_adim_adim.png).",
               "Hafif: derin ağ gerektirmeden çalışır (yüz yeri hariç)."],
        zayif=["Göz bebeği tespiti ışık ve gözlüğe duyarlı.", "Görünüş öznitelikleri yeni kişiye zor genelleniyor."],
        hoca="\"Klasik görüntü işlemeyle (CLAHE, Otsu, morfoloji, HOG, LBP, solvePnP) kendi özniteliklerimizi çıkarıp SVM "
             "eğittik. Baş açısında MediaPipe kadar iyi ama göz bebeğini düşük çözünürlükte güvenilir bulamadığı için %79'da "
             "kaldı.\"",
        kod=[("egitim/ozellikler.py", ["preprocess", "align_face", "head_pose_pnp", "eye_aspect_ratio", "eye_roi",
                                       "find_pupil", "lbp_hist", "features_B", "stack_B", "kalibrasyon_ozeti",
                                       "features_K"]),
             ("egitim/egit_klasik.py", ["model_B", "evaluate", "metrics"]), ORTAK_CANLI],
        resim=ES / "B_adim_adim.png",
    ),
    "C": dict(
        klasor="C_MediaPipe_RF", varyant=["C", "CK"], dosyalar=["model_C.joblib", "model_CK.joblib"],
        baslik="Model C ve C+K — MediaPipe ölçümleri + Random Forest (tek kare)",
        ne="MediaPipe'ın ölçtüğü 13 değer (bakış/baş/göz açıları, göz kırpma, aşağı bakma, YOLO telefon ve kişi) ve "
           "478 yüz noktası tek bir karede **Random Forest**'a verilir. C+K'da kişinin 30 sn taramasına göre bağıl "
           "açılar da eklenir.",
        adimlar=["MediaPipe yüz ağı: 478 nokta (iris dahil), blendshape skorları, baş dönüşüm matrisi.",
                 "13 ölçüm: açılar ±90°'ye kırpılıp ölçeklenir; YOLO telefon güveni ve katılımcı var mı.",
                 "478 nokta burun ucuna göre kaydırılır, göz arası mesafeye göre ölçeklenir (956 sayı) → PCA ile 20 boyut.",
                 "C+K: taramaya göre 9 bağıl açı.",
                 "Random Forest (100 ağaç) → 4 etiket. Ekranda son 1 sn çoğunluk oyu."],
        egitim=["Veri: 19 kişinin elle etiketli 6.604 fotoğrafının ölçümleri ve yüz noktaları.",
                "Bölme: 3 test kişisi ayrı; kalan 16 kişide kişi bazında 4 katlı çapraz doğrulama.",
                "Random Forest: 100 ağaç (50–400 denendi, doğruluk aynı), yaprakta en az 2 örnek, dengeli sınıf ağırlığı.",
                "Komut: `python egitim/veri_hazirla.py` → `python egitim/egit_klasik.py C CK`."],
        neden="Ölçümler MediaPipe'tan geliyor: çok büyük yüz verisiyle eğitilmiş bir ağ, iris ve baş açısını doğru "
              "ölçüyor. Random Forest ölçümleri birlikte değerlendirip sınırları veriden öğreniyor. 478 noktayı çıkarıp "
              "yalnız 13 ölçümle eğitince daha da iyi çıktı (%87,4 ↔ %85,6): farkı noktalar değil doğru ölçümler yaratıyor. Kalibrasyon (K) "
              "bir şey katmıyor; Random Forest kişiler arası farkı kendisi tolere ediyor. Zayıf yanı tek kareye bakması: "
              "göz kırpma, bir anlık baş hareketi yanıltabiliyor.",
        guclu=["Tek karede en doğru model; hızlı (Random Forest birkaç ms).", "Hangi ölçümün önemli olduğu görülebiliyor."],
        zayif=["Tek kareye bakıyor: anlık hareketlere duyarlı (C2sn bunu çözüyor).", "MediaPipe'a bağımlı."],
        hoca="\"MediaPipe'ın doğru ölçümlerinden Random Forest ile öğrenince %89'a çıktık. 478 yüz noktası bir şey katmadı; "
             "asıl bilgi 13 ölçümde.\"",
        kod=[("egitim/ozellikler.py", ["normalize_landmarks", "features_C", "kalibrasyon_ozeti", "features_K"]),
             ("egitim/egit_klasik.py", ["model_C", "evaluate", "metrics"]), ORTAK_CANLI],
    ),
    "D": dict(
        klasor="D_CNN", varyant=["D"], dosyalar=["model_D.onnx"],
        baslik="Model D — Evrişimli sinir ağı (CNN, MobileNetV3-Small)",
        ne="Hiçbir ölçüm kullanmadan **doğrudan kamera görüntüsünden** öğrenen derin ağ. ImageNet'te önceden eğitilmiş "
           "MobileNetV3-Small'un son katmanı 4 etikete göre değiştirilip bizim veriyle ince ayar yapıldı (transfer "
           "öğrenme).",
        adimlar=["Kare 224×168'e küçültülür (4:3 korunur).",
                 "0–1 aralığına ölçeklenir, RGB'ye çevrilir, ImageNet ortalaması ve standart sapmasıyla normalize edilir.",
                 "MobileNetV3-Small: evrişim katmanları görüntüden öznitelik çıkarır, son katman 4 etiket olasılığı verir.",
                 "Canlıda ONNX dosyası OpenCV DNN ile çalışır (PyTorch gerekmez, Pi için hafif). Ekranda son 1 sn çoğunluk "
                 "oyu."],
        egitim=["Veri: 19 kişinin 6.604 fotoğrafı; aynı test kişileri ve aynı 4 katlı kişi bazında doğrulama.",
                "Veri artırma: yatay kaydırma, renk/parlaklık değişimi vb. Kayıp: ağırlıklı çapraz entropi (etiket "
                "yumuşatma 0,05). AdamW + OneCycle, 8 epoch.",
                "Son model 16 kişinin tamamıyla eğitildi, ONNX'e aktarıldı (OpenCV çıktısı PyTorch ile aynı, fark 0,00001).",
                "Komut: `python egitim/veri_hazirla.py` → `python egitim/egit_cnn.py` (CPU'da ~1 saat)."],
        neden="Her şeyi fotoğraftan kendisi öğrenmek zorunda; bunun için 16 kişi / ~5.600 fotoğraf hâlâ az (13 kişiyle %81,8, 16 kişiyle %84,8). Kişinin görünüşünü "
              "(saç, gözlük, arka plan) ezberleme eğiliminde: kişiye göre %61–100 arası değişiyor. 224×168'lik görüntüde göz "
              "birkaç piksel, bu yüzden en zor ayırdığı sınıf yana bakma; telefonu ise iyi görüyor.",
        guclu=["MediaPipe gerektirmez; en hızlı model (~7 ms).", "Veri arttıkça en çok gelişmesi beklenen yöntem."],
        zayif=["Az veriyle kişileri ezberliyor, kişiden kişiye çok değişken.", "Neden o kararı verdiği zor açıklanır."],
        hoca="\"Derin öğrenmeyi de denedik: hazır MobileNetV3'ü kendi verimizle ince ayarladık. Az kişilik veriyle kişileri "
             "ezberlediği için %82'de kaldı; daha çok kişiyle farkın kapanmasını bekleriz.\"",
        kod=[("egitim/egit_cnn.py", ["make_model", "to_tensor", "train", "predict", "main"]), ORTAK_CANLI],
    ),
    "C2sn": dict(
        klasor="C2sn_Zaman_Penceresi", varyant=["C2sn"], dosyalar=["model_C2sn.joblib"],
        baslik="Model C2sn — 13 ölçüm + son 2 saniye, Random Forest (CANLI SİSTEMİN MODELİ)",
        ne="C modelinin 13 ölçümü, tek kare yerine **son 2 saniyeyle birlikte** değerlendirilir: her an için son 10 "
           "ölçümün ortalaması, ne kadar oynadığı (std) ve 2 sn öncesine göre farkı eklenir. Dikkat dağınıklığı zamana "
           "yayılan bir durum olduğu için. **Canlı programda ekrandaki yüzü bu model belirler.**",
        adimlar=["Saniyede 5 kez 13 ölçüm alınır (eğitim verisiyle aynı hız).",
                 "Son 10 ölçüm (2 sn) hafızada tutulur; 1 sn'den uzun kesintide hafıza sıfırlanır.",
                 "Öznitelik = [şimdi, ortalama, std, şimdi − en eski] = 52 sayı. Yalnızca geçmiş kullanılır (canlıda "
                 "hesaplanabilir).",
                 "Random Forest (100 ağaç) → 4 etiket. Ayrıca oylama yok (zaten 2 sn'ye bakıyor)."],
        egitim=["Veri: fotoğrafsız ölçüm veri seti (`veri_seti_olculer/odak_buddy_veri_seti.csv`), 19 kişi, saniyede 5 "
                "satır (~16.600 satır).",
                "Aynı 3 test kişisi; kalan 16 kişide kişi bazında 4 katlı çapraz doğrulama.",
                "Pencere uzunluğu deneyle seçildi: 1 sn %91,6, **2 sn %93,1**, 5 sn %95,6 — ama 5 sn'de tepki 2–5 sn "
                "gecikiyor; 57 geçişte ölçülen ortalama gecikme 2 sn için ~1 sn.",
                "Komut: `python veri_seti_disa_aktar.py` → `python egitim/egit_zaman.py` (birkaç dakika)."],
        neden="C'nin bütün avantajları (MediaPipe'ın doğru ölçümleri + Random Forest) + zaman bilgisi. Göz kırpma, bir "
              "anlık baş hareketi gibi tek karelik yanıltmalara kanmaz; telefona birkaç saniye bakmayı net görür; oynaklık "
              "(std) kıpırdanmayı yakalar. Aynı veride tek kare Random Forest %87,9 → 2 sn %93,1: farkın tamamı zaman "
              "bilgisinden. Not: bu model fotoğrafsız veri setinin tüm satırlarında ölçüldü (B/C/D fotoğraflı 6.604 örnekte).",
        guclu=["En doğru model; canlıda hızlı (~7 ms/karar).", "Fotoğraf gerektirmez: Excel/CSV veri setiyle eğitilebilir."],
        zayif=["Durum değişince ~1 sn geç tepki verir (ölçüldü, kabul edilebilir).", "MediaPipe ve YOLO'ya bağımlı."],
        hoca="\"Dikkat dağınıklığı tek karede değil, zamana yayılarak görülür. Son 2 saniyenin ölçümlerinden öznitelik "
             "çıkarıp Random Forest eğittik; doğruluk %89'dan %93'e çıktı. Bedeli ~1 sn gecikme; bunu da ölçtük.\"",
        kod=[("egitim/egit_zaman.py", ["load", "window_feats", "rf", "main"]), ORTAK_CANLI],
    ),
}


# ------------------------------------------------------------------ Word yardimcilari
class Doc:
    def __init__(self):
        self.d = Document()
        s = self.d.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
            setattr(s, side, Cm(2.0))
        st = self.d.styles
        st["Normal"].font.name = "Calibri"
        st["Normal"].font.size = Pt(11)
        st["Normal"].paragraph_format.space_after = Pt(6)
        for name, size in (("Title", 22), ("Heading 1", 15), ("Heading 2", 12.5)):
            st[name].font.name = "Calibri"
            st[name].font.size = Pt(size)
            st[name].font.color.rgb = ACCENT
            st[name].paragraph_format.keep_with_next = True

    @staticmethod
    def _shade(el, color):
        pr = el.get_or_add_tcPr() if hasattr(el, "get_or_add_tcPr") else el.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), color)
        pr.append(shd)

    @staticmethod
    def rich(p, text):
        for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
            if part.startswith("**"):
                p.add_run(part[2:-2]).bold = True
            elif part.startswith("`"):
                r = p.add_run(part[1:-1])
                r.font.name = "Consolas"
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(0x8B, 0x1A, 0x1A)
            elif part:
                p.add_run(part)
        return p

    def H(self, text, level=1):
        self.d.add_heading(text, level)

    def P(self, text):
        self.rich(self.d.add_paragraph(), text)

    def B(self, items, style="List Bullet"):
        for it in items:
            p = self.d.add_paragraph(style=style)
            p.paragraph_format.space_after = Pt(2)
            self.rich(p, it)

    def N(self, items):
        for i, it in enumerate(items, 1):
            p = self.d.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            p.paragraph_format.space_after = Pt(2)
            self.rich(p, f"**{i}.** {it}")

    def NOTE(self, text):
        t = self.d.add_table(rows=1, cols=1)
        c = t.rows[0].cells[0]
        self._shade(c._tc, "FFF4CE")
        self.rich(c.paragraphs[0], text)
        self.d.add_paragraph().paragraph_format.space_after = Pt(0)

    def T(self, header, rows, widths=None):
        t = self.d.add_table(rows=1, cols=len(header))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, h in enumerate(header):
            c = t.rows[0].cells[i]
            self._shade(c._tc, "1F4E79")
            r = c.paragraphs[0].add_run(h)
            r.bold = True
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                p = self.rich(cells[i].paragraphs[0], str(v))
                for r in p.runs:
                    r.font.size = Pt(10)
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)
        self.d.add_paragraph().paragraph_format.space_after = Pt(0)

    def IMG(self, path, width, caption):
        if Path(path).exists():
            self.d.add_picture(str(path), width=Cm(width))
            p = self.d.add_paragraph()
            r = p.add_run(caption)
            r.italic = True
            r.font.size = Pt(9.5)

    def CODE(self, text):
        for line in text.splitlines():
            p = self.d.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            self._shade(p._p, "F4F4F4")
            r = p.add_run(line or " ")
            r.font.name = "Consolas"
            r.font.size = Pt(8)
        self.d.add_paragraph().paragraph_format.space_after = Pt(0)


def kaynak(path, isimler):
    """Dosyadan istenen fonksiyon/siniflarin kaynak kodu."""
    src = (ROOT / path).read_text(encoding="utf-8")
    tree = ast.parse(src)
    parcalar = []
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in isimler:
            parcalar.append(ast.get_source_segment(src, n))
    return "\n\n\n".join(parcalar)


# ------------------------------------------------------------------ dosyalar
def bat(path, lines):
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("ascii"))


def dene_bat(klasor, ad):
    bat(klasor / f"DENE_{ad}.bat", [
        "@echo off", 'cd /d "%~dp0..\\.."', f"title Odak Buddy - CANLI DENEME: model {ad}",
        "echo ==============================================================",
        f"echo    CANLI DENEME - ekrandaki yuzu MODEL {ad} belirler",
        "echo    Hicbir sey kaydedilmez.",
        "echo ==============================================================",
        "echo  1) 30 sn ekrani ve klavyeyi gozlerinle tara.",
        "echo  2) Dene: ekrana bak (gulen), saga/sola bak (kizgin), telefona bak (kizgin), kameradan cik (saskin).",
        "echo  3) Bitince program penceresinde ESC veya q.",
        "echo  !! Bu siyah pencereyi X ile KAPATMA !!", "echo.",
        f"python main.py --windowed --no-record --karar {ad}", "echo.", "pause"])


EGIT_KOMUT = {
    "A": [r"python egitim\egit_klasik.py A"],
    "B": [r"python egitim\egit_klasik.py B BK"],
    "C": [r"python egitim\egit_klasik.py C CK"],
    "D": [r"python egitim\egit_cnn.py"],
}


def egit_bat(klasor, key):
    if key == "C2sn":
        hazirla = [r"echo [1/3] Olcum veri seti (CSV) hazirlaniyor...", r"python veri_seti_disa_aktar.py || goto hata",
                   r"echo [2/3] Egitiliyor...", r"python egitim\egit_zaman.py || goto hata"]
    else:
        hazirla = ["set /p H=Veri seti degistiyse once oznitelikler yeniden cikarilmali. Cikarilsin mi? (E/H): ",
                   r'if /i "%H%"=="E" (python egitim\veri_hazirla.py || goto hata)',
                   r"echo [2/3] Egitiliyor..."] + [c + " || goto hata" for c in EGIT_KOMUT[key]]
    bat(klasor / "EGIT.bat", [
        "@echo off", 'cd /d "%~dp0..\\.."', f"title Odak Buddy - EGITIM: model {key}",
        "echo ==============================================================",
        f"echo    MODEL {key} - yeniden egitim (veri seti yalnizca okunur, kamera kullanilmaz)",
        "echo ==============================================================", *hazirla,
        r"echo [3/3] Model klasoru ve rapor guncelleniyor (Word dosyalari kapali olmali)...",
        r"python claude_devam\model_klasorleri.py || goto hata",
        "echo BITTI.", "pause", "exit /b 0", ":hata", "echo HATA olustu, yukaridaki mesaja bak.", "pause", "exit /b 1"])


def karisiklik_png(ad, m, out):
    cm = np.array(m["cv"]["karisiklik"], float)
    oran = cm / np.maximum(cm.sum(1, keepdims=True), 1)
    fig, ax = plt.subplots(figsize=(5.2, 4.2), dpi=130)
    ax.imshow(oran, cmap="Blues", vmin=0, vmax=1)
    kisa = ["ODAKLI", "DIKKAT", "ASAGI", "YOK"]
    ax.set_xticks(range(4), kisa)
    ax.set_yticks(range(4), kisa)
    ax.set_xlabel("modelin tahmini")
    ax.set_ylabel("gercek (elle etiket)")
    for i in range(4):
        for j in range(4):
            ax.text(j, i, f"%{oran[i, j] * 100:.0f}\n({int(cm[i, j])})", ha="center", va="center", fontsize=8,
                    color="white" if oran[i, j] > 0.5 else "black")
    ax.set_title(f"Model {ad} - dogrulama (16 kisi)", fontsize=10)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


# ------------------------------------------------------------------ rapor
def rapor(key, info, out):
    d = Doc()
    d.d.add_heading(info["baslik"], 0)
    d.P(f"Odak Buddy · Bilgisayarlı Görü dersi projesi · klasör: `Modeller/{info['klasor']}`")
    d.H("1. Bu model ne?")
    d.P(info["ne"])
    d.H("2. Nasıl çalışır? (canlı programda her karar)")
    d.N(info["adimlar"])
    d.H("3. Nasıl eğitildi?")
    d.B(info["egitim"])
    d.H("4. Sonuçlar")
    satir = []
    for ad in info["varyant"]:
        m = metr(ad)
        if not m:
            continue
        c, t = m["cv"], m["test"]
        satir.append([ad, yz(c["dogruluk"]), sayi(c["makro_f1"]), yz(c["dogruluk_3sinif"]), yz(t["dogruluk"]),
                      f"{MS.get(ad, 0):.0f} ms"])
    d.T(["Model", "Doğrulama doğruluk", "Doğrulama makro F1", "3 sınıf doğruluk", "Test doğruluk", "Süre/kare*"],
        satir, [2.0, 3.0, 3.0, 2.8, 2.8, 2.4])
    d.P("Doğrulama: 13 geliştirme kişisinde kişi bazında 4 katlı çapraz doğrulama (model hiç görmediği kişilerde "
        "ölçülür; modeller buna göre karşılaştırılır). Test: hiç kullanılmamış 3 kişi (K001, K005, K014), bir kez. "
        "*Bu bilgisayarda tek iş parçacığı, MediaPipe dahil; Pi 5'te 2–4 kat yavaş beklenir.")
    ana = info["varyant"][0]
    m = metr(ana)
    if m:
        d.T(["Sınıf (doğrulama)"] + list(m["cv"]["sinif_f1"]), [["F1 skoru"] + [sayi(v) for v in m["cv"]["sinif_f1"].values()]])
        kd = m["cv"]["kisi_dogruluk"]
        d.P("**Kişi bazında doğruluk** (kişi eğitimde yokken): " +
            ", ".join(f"{k} %{v * 100:.0f}" for k, v in sorted(kd.items())) + ".")
        d.IMG(out.parent / "sonuclar" / f"karisiklik_{ana}.png", 10.5,
              "Karışıklık matrisi: satır gerçek etiket, sütun tahmin. Köşegen doğru kararlar.")
    if info.get("resim"):
        d.IMG(info["resim"], 16, "Klasik görüntü işleme adımları (egitim/adim_adim_gorsel.py).")
    d.H("5. Diğer modellerle karşılaştırma")
    tum = []
    for k in ["C2sn", "C", "CK", "D", "A", "BK", "B"]:
        mm = metr(k)
        if mm:
            tum.append([("**" + k + "**") if k in info["varyant"] else k, yz(mm["cv"]["dogruluk"]),
                        yz(mm["test"]["dogruluk"])])
    d.T(["Model", "Doğrulama", "Test"], tum, [3, 3, 3])
    d.H("Bu sonuç neden böyle?", 2)
    d.P(info["neden"])
    d.H("Güçlü yanları", 2)
    d.B(info["guclu"])
    d.H("Zayıf yanları", 2)
    d.B(info["zayif"])
    d.H("6. Canlı deneme (sunumda göstermek için)")
    d.N([f"`Modeller/{info['klasor']}` klasöründe **{' / '.join('DENE_' + a + '.bat' for a in info['varyant'])}** "
         "dosyasına çift tıkla.",
         "30 sn ekranı ve klavyeyi gözlerinle tara.",
         "Ekranın altında modelin adı ve ne kadar emin olduğu yazar (ör. \"" + info["varyant"][0] + " %87\").",
         "Bitince program penceresinde ESC veya q. Hiçbir şey kaydedilmez."])
    d.NOTE("**Hocaya:** " + info["hoca"])
    d.H("7. Dosyalar")
    satirlar = [[f"Modeller/{info['klasor']}/{f}", "Eğitilmiş model (egitim/modeller/ klasöründen kopya)"]
                for f in info["dosyalar"]]
    if key != "A":
        satirlar.insert(0, [f"Modeller/{info['klasor']}/canli.py", "Bu modelin canlı programdaki kodu (Ek A)"])
    satirlar += [[f"Modeller/{info['klasor']}/DENE_*.bat", "Canlı deneme"],
                 [f"Modeller/{info['klasor']}/EGIT.bat", "Yalnızca bu modeli yeniden eğitir, klasörü ve bu raporu günceller"],
                 [f"Modeller/{info['klasor']}/sonuclar/", "Metrikler (json) ve karışıklık matrisi"]]
    satirlar += [[p, "Ortak kod: " + ", ".join(isim)] for p, isim in info["kod"]]
    satirlar += [["main.py, focus_detector.py, phone_detector.py, camera.py, overlay.py, faces.py",
                  "Tüm modellerin ortak canlı programı (kamera, MediaPipe, YOLO, ekran)"]]
    d.T(["Dosya", "Ne işe yarar"], satirlar, [7.5, 9.5])
    d.H("Ek A. Kodlar")
    if key != "A":
        d.H(f"Modeller/{info['klasor']}/canli.py", 2)
        d.CODE((MOD / info["klasor"] / "canli.py").read_text(encoding="utf-8"))
    for path, isimler in info["kod"]:
        d.H(f"{path}  ({', '.join(isimler)})", 2)
        d.CODE(kaynak(path, isimler))
    d.d.save(out)


def main():
    MOD.mkdir(exist_ok=True)
    for key, info in MODELLER.items():
        k = MOD / info["klasor"]
        (k / "sonuclar").mkdir(parents=True, exist_ok=True)
        for f in info["dosyalar"]:
            if (EM / f).exists():
                shutil.copy2(EM / f, k / f)
        for ad in info["varyant"]:
            m = metr(ad)
            if m:
                shutil.copy2(ES / f"metrikler_{ad}.json", k / "sonuclar" / f"metrikler_{ad}.json")
                karisiklik_png(ad, m, k / "sonuclar" / f"karisiklik_{ad}.png")
            dene_bat(k, ad)
        egit_bat(k, key)
        out = k / f"{key}_Model_Raporu.docx"
        rapor(key, info, out)
        print("hazir:", k.relative_to(ROOT))
    (MOD / "BENI_OKU.txt").write_text(BENI_OKU, encoding="utf-8")


BENI_OKU = """ODAK BUDDY - MODELLER
=====================
Her model kendi klasorunde. Her klasorde:
  DENE_<ad>.bat         o modelle CANLI DENEME (kamera acilir, hicbir sey kaydedilmez)
  EGIT.bat              yalnizca o modeli yeniden egitir (veri seti sadece okunur)
  canli.py              modelin canli programdaki kodu (A'da yok: kurallar state_classifier.py icinde)
  model_*               egitilmis model
  sonuclar/             metrikler ve karisiklik matrisi
  <ad>_Model_Raporu.docx  ne, nasil calisir, egitim, sonuclar, neden, kodlar

  A_Kurallar                 A    elle yazilmis aci kurallari              dogrulama %82,1
  B_Klasik_Goruntu_Isleme    B    CLAHE/Otsu/HOG/LBP/solvePnP + SVM          %76,5   (B+K %78,5)
  C_MediaPipe_RF             C    MediaPipe olculeri + Random Forest         %85,6   (C+K %85,7)
  D_CNN                      D    MobileNetV3 CNN, dogrudan goruntu          %84,8
  C2sn_Zaman_Penceresi       C2sn 13 olcum + son 2 sn, Random Forest       %93,1   <- CANLI SISTEMDE BU

Canli sistemin modelini degistirmek: config.py icinde KARAR_MODELI = "C2sn" (A, B, BK, C, CK, D).
Ortak program kok klasorde: main.py (kamera, MediaPipe, YOLO, ekran), model_karar.py (ortak karar kismi).
Bu klasoru yeniden uretmek: python claude_devam/model_klasorleri.py
"""

if __name__ == "__main__":
    main()
