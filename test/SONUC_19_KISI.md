# Testlerin 19 kişilik veri setiyle sonucu (5 Aralık)

`test/README.md` eski veri setiyle (13 geliştirme kişisi) yazıldı. Aynı iki test, güncel veri setiyle (19 kişi, 16 geliştirme kişisi, 19.186 satır) yeniden çalıştırıldı.

## leak_check.py

| Pencere | Doğrulama (temiz) | Canlıya benzer | Kişi başı ort. [%95 GA] | Test kişileri (temiz / canlı) |
|---|---|---|---|---|
| tek kare | 0,876 | 0,876 | 0,882 [0,837–0,923] | |
| 1 sn | 0,916 | 0,912 | 0,913 [0,877–0,947] | 0,985 / 0,981 |
| **2 sn (canlıdaki)** | **0,931** | **0,921** | **0,923 [0,897–0,948]** | **0,994 / 0,984** |
| 5 sn | 0,956 | 0,930 | 0,932 [0,915–0,948] | |

- **Sızıntı yok:** etiketler kişi içinde karıştırılınca doğruluk 0,931'den ortalama 0,274'e düşüyor (şans 0,324).
- **Wilcoxon (kişi bazında, n = 16, canlıya benzer):**
  - 1 sn ile tek kare arasındaki fark anlamlı (+3,1 puan, p = 0,012).
  - 2 sn ile 1 sn arasındaki fark anlamlı değil (+1,0 puan, p = 0,32).
  - 5 sn ile 2 sn arasındaki fark anlamlı değil (p = 0,78).

## nested_cv.py (5 tekrar)

| | temiz | canlıya benzer |
|---|---|---|
| sabit 2 sn | 0,931 | 0,921 |
| en iyisini seçmek (iyimser) | 0,954 | 0,928 |
| iç içe (dürüst) | 0,953 | 0,927 |
| **seçim iyimserliği** | **+0,1 puan** | **+0,0 puan** |

## Sonuç

- Bildirilen doğruluk şişirilmiş değil. Yeni bir kişide canlıya benzer koşullarda dürüst rakam **yaklaşık %92**.
- Test kişilerinde görülen %99,4, o 3 kişinin kolay olmasından kaynaklanıyor.
- 19 kişide 2 sn, 1 sn'den biraz daha iyi (anlamlı değil). 1 sn yalnızca daha hızlı tepki veriyor (0,7 sn'ye karşı 1,1 sn).
- **Karar:** canlı sistem 2 sn'de kalıyor.
