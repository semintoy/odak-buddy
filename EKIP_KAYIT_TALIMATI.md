# Ekip için veri kaydı talimatı

Bu talimat, veri setine **aynı yöntemle, aynı kurallarla** kayıt eklemeniz için yazıldı. Bütün kayıtlar aynı şekilde yapılırsa model hepsinden doğru öğrenir. Adımları sırayla izleyin.

---

## A. Kurulum (bir kere)

1. **Python 3.14'ü kurun:** [python.org/downloads](https://www.python.org/downloads/)
   - Kurulumun ilk ekranında **"Add python.exe to PATH"** kutusunu **işaretleyin**.
2. **Projeyi indirin:** proje sahibinin gönderdiği **`ODAK_BUDDY_INDIR.bat`** dosyasını Masaüstüne kaydedin ve çift tıklayın.
   - Windows "bilgisayarınız korundu" derse: **Ek bilgi → Yine de çalıştır**.
   - Proje Masaüstünde **`odak-buddy`** klasörüne iner ve klasör kendiliğinden açılır.
   - Bu dosyanın içinde ekibe özel bir okuma anahtarı var. **Ekip dışında kimseyle paylaşmayın.**
3. `odak-buddy` klasörüne girin.
4. Klasördeki **`0_KURULUM.bat`** dosyasına çift tıklayın.
   - "Modelleri yeniden eğitmek de istiyor musun?" sorusuna **H** deyin.
   - Windows "bilgisayarınız korundu" derse: **Ek bilgi → Yine de çalıştır**.
5. **Deneme yapın:** **`1_DENEME_BASLAT.bat`** dosyasına çift tıklayın. Bölüm C'deki adımları kendinizle deneyin (K00 kodu). Deneme kayıtları veri setine karışmaz.

> **USB webcam kullanıyorsanız** ve program laptopun kendi kamerasını açıyorsa: `config.py` dosyasını Not Defteri ile açın, `KAMERA = None` satırını `KAMERA = 1` yapın ve kaydedin.

> ⚠️ Programdan her zaman **ESC** ile çıkın. Siyah pencereyi **X ile kapatmayın**, yoksa kamera kilitlenebilir. Kilitlenirse: Aygıt Yöneticisi → Kameralar → kameraya sağ tık → Cihazı kaldır → bilgisayarı yeniden başlatın.

---

## B. Katılımcı kodları: herkes kendi aralığını kullanır

Her katılımcının kodu **tüm ekipte benzersiz** olmalı. İki kişi aynı kodu kullanırsa kayıtlar karışır. Bu yüzden herkesin bir kod aralığı var:

| Kim | Kod aralığı |
|---|---|
| Proje sahibi | K001 – K099 (K001–K018 kullanıldı) |
| Ekip üyesi 1 | K100 – K199 |
| Ekip üyesi 2 | K200 – K299 |
| Ekip üyesi 3 | K300 – K399 |

Hangi üye numarası olduğunuzu proje sahibine sorun.
- Kodlar her zaman **K + 3 rakam**: K100, K101, K102…
- Aynı kişiyi ikinci kez kaydederseniz **aynı kodu** kullanın.
- **K00** sadece deneme kodudur.
- **İsimleri asla veri setine yazmayın.** Kod ile isim eşleşmesini ayrı bir kağıtta ya da dosyada, sadece kendinizde tutun.
- Katılımcıdan kayıt öncesinde **onay** alın: yüzünün kaydedileceğini ve sadece bu ders projesinde kullanılacağını söyleyin.

---

## C. Kayıt ortamı (her kayıtta aynı)

| | Kural | Neden |
|---|---|---|
| 📷 Kamera | Laptopun kendi kamerası, ekranın **üstünde ortada**. USB webcam ise ekranın üst kenarının ortasına takın. | Modeller bu açıyla eğitildi. Açı değişirse açılar da değişir. |
| 📏 Mesafe | Kişi ekrandan **50–70 cm** uzakta, normal oturuşla | Yüz boyu da bir ölçüm (`yuz_boyu`) |
| 💡 Işık | Yüz aydınlık olsun. Pencere ya da lamba **arkada değil, önde ya da yanda** olsun. | Karanlık yüzde gözbebekleri bulunamaz |
| 👤 Kadraj | Mümkünse kadrajda **sadece katılımcı** olsun | Arka plandaki insanlar filtreleniyor ama azı daha iyi |
| 📱 Telefon | Katılımcının telefonu yanında olsun | "Telefona bakma" bölümü için |
| 📄 Kağıt / kitap | **Kullanılmayacak** | Kağıda bakmak telefona bakmaya çok benziyor, model karıştırıyor |
| 🎥 Kayıt sırasında | Laptopu ve kamerayı **oynatmayın** | Açı değişince etiketler bozulur |

---

## D. Kayıt adımları

1. **`2_KAYIT_BASLAT.bat`** dosyasına çift tıklayın.
2. Katılımcı kodunu yazın (örn. **K101**) ve **Enter**'a basın.
3. **30 saniye tarama:** katılımcı hiçbir tuşa basmadan gözleriyle **ekranın her köşesine ve kenarına, klavyenin her yerine** bakar. Bu, programa o kişinin "odaklı bölgesini" öğretir.
4. Etiket paneli gelir. Bundan sonra **önce etiketi yazın, sonra o davranışı yapın.** Komutlar hangi pencerede olursanız olun çalışır:

| Yazın | Anlamı | Ekrandaki yüz |
|---|---|---|
| **.1.** | Odaklı: ekrana ya da klavyeye bakıyor | gülen |
| **.2.** | Dikkat dağınık: sağa, sola, yukarı, arkaya bakıyor | kızgın |
| **.3.** | Aşağı: telefona bakıyor ya da uyukluyor | kızgın |
| **.4.** | Ekranda yok: kalkıp gitti | şaşkın |
| **.0.** | Etiketi durdur (kayıt yapılmaz) | – |
| **.9.** | Yanlış yaptım: son bölümü sil | – |
| **ESC** | Bitir (program penceresinde) | – |

5. **Senaryo (kişi başı ~10 dakika, bu sırayla):**

| Sıra | Komut | Süre | Katılımcı ne yapar? |
|---|---|---|---|
| 1 | **.1.** | 4 dk | Ekranda bir şey okur, klavyeyle yazar, ekranın farklı yerlerine bakar, klavyeye bakar |
| 2 | **.2.** | 2 dk | Sağa, sola, yukarı bakar; yanındaki biriyle konuşur gibi döner; pencereden dışarı bakar |
| 3 | **.3.** | 2 dk | Telefona bakar (bir süre **kucakta**, bir süre **masada**); bir süre başı öne düşmüş uyuklar gibi durur |
| 4 | **.4.** | 1 dk | Kalkar, kameranın görmediği bir yere gider |
| 5 | **.1.** | 1 dk | Geri oturur, yine ekrana bakarak çalışır |

   Ekranın üstünde her etiketten kaç dakika toplandığı görünür.

6. **Bitirmek:** program penceresinde **ESC**. Çıkan ekranda:
   - kayıt düzgünse **G**: gerçek veri seti;
   - emin değilseniz **D**: deneme (sonra kontrol edip taşınabilir);
   - kayıt bozuksa **S** (iki kez basılır).
7. Sıradaki katılımcı için **E**, bitirmek için **H**.

### Önemli kurallar
- **Etiket her zaman gerçek davranışı göstermeli.** Davranış değişmeden önce yeni etiketi yazın.
- Yanlış etiket yazdıysanız hemen **.9.** yazın. O bölüm silinir, doğrusunu yazıp devam edin.
- Bir bölümde sadece **o etiketin** davranışı olsun. Örneğin **.2.** sırasında telefona bakılmasın.
- Komutu yazdıktan sonraki 1,5–4 saniye ve bölümün son 1,5 saniyesi zaten kaydedilmez. Acele etmeyin.

---

## E. Kayıttan sonra kontrol (önerilir)

1. **`5_KARE_INCELE.bat`** dosyasına çift tıklayın ve kodu yazın (örn. K101).
2. Fotoğraflar tek tek gelir. Önce şüpheli olanlar gösterilir.
3. Etikete uymayan karede **X**'e basın: kişi o an başka bir şey yapıyorsa, kamera oynadıysa ya da kağıda bakıyorsa.
4. Bitince **ESC**: işaretliler silinir (çöpe taşınır, geri alınabilir).

Bir bölümün tamamı yanlışsa: **`3_VERI_DUZENLE.bat`** → `python veri_yonet.py goster K101` ile bölüm numarasına bakın → `python veri_yonet.py gorev-sil K101 <no>`.

---

## F. Kayıtları proje sahibine gönderme

Kayıtlarınız proje klasöründeki **`logs`** klasöründedir. Her katılımcı için bir klasör vardır, örneğin `session_20261210_141500_K101`.

1. `logs` klasörünü açın.
2. Kendi katılımcılarınızın klasörlerini seçin → sağ tık → **Gönder → Sıkıştırılmış (zip) klasör**.
3. ZIP'i proje sahibine **Google Drive, OneDrive ya da USB bellekle** gönderin. Paylaşım bağlantısını **sadece proje sahibiyle** paylaşın.

> 🚫 **Kayıtları GitHub'a yüklemeyin, WhatsApp gruplarına atmayın.** İçlerinde katılımcıların yüz fotoğrafları var: bu kişisel veridir. (`.gitignore` dosyası `logs` klasörünü GitHub'dan zaten dışarıda tutar.)

Proje sahibi gelen klasörleri kendi `logs` klasörüne kopyalar. Fotoğrafsız Excel veri seti ve modeller sonra yeniden üretilir ve GitHub'da güncellenir.

---

## G. Proje güncellenirse

**`ODAK_BUDDY_INDIR.bat`** dosyasına yeniden çift tıklayın. En yeni hali indirilir ve eskisinin üstüne yazılır. `logs` klasörünüzdeki **kayıtlarınız silinmez**.

Sorun olursa siyah penceredeki hata mesajının ekran görüntüsünü proje sahibine gönderin.
