"""Kayitli veriyi listeleme, silme ve duzeltme araci.

Hicbir sey kalici olarak silinmez: silinenler logs_silinen/ klasorune tasinir,
istenirse oradan geri alinabilir.

Kullanim (proje klasorunde, terminalde):
  python veri_yonet.py liste                       asil veri setindeki oturumlar
  python veri_yonet.py liste --deneme              deneme oturumlari
  python veri_yonet.py goster K001                  bir oturumun gorevleri
  python veri_yonet.py gorev-sil K001 4             4 numarali gorevi gecersiz yap (birden fazla: 4 7)
  python veri_yonet.py gorev-geri K001 4            gecersiz yapilan gorevi geri al
  python veri_yonet.py kare-sil K001 <kare.jpg> ...  tek tek kare sil (bolumun kalani kalir)
  python veri_yonet.py kare-geri K001 <kare.jpg> ... silinen kareyi geri al
  python veri_yonet.py etiket-degistir K001 4 2     4 numarali gorevin etiketini 2 (ODAKLI) yap
  python veri_yonet.py sil K001                     tum oturumu logs_silinen/ klasorune tasi
  python veri_yonet.py geri-al K001                 silinen oturumu geri getir
  python veri_yonet.py kod-degistir <oturum> K001 --asil   katilimci kodunu degistir (+ gercek veri setine al)
  python veri_yonet.py tasi K00 --asil             oturumu deneme <-> asil arasinda tasi
                                                   (--asil: asil veri setine, --deneme: denemeye)

Oturum yerine klasor adinin bir parcasi yazilabilir (K001, 153857, session_20261202_153857_K01).
Ayni kisinin birden fazla oturumu varsa tam klasor adi istenir.
"""
import argparse
import csv
import json
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import config

ROOTS = {"asil": config.LOG_DIR, "deneme": config.DENEME_LOG_DIR, "silinen": config.SILINEN_DIR,
         "bekleyen": config.BEKLEYEN_DIR}
NO_TO_CLASS = {str(n): c for c, n in config.CLASS_NO.items()}


# ----------------------------------------------------------------- yardimcilar
def sessions(where):
    root = ROOTS[where]
    return sorted(p for p in root.glob("session_*") if p.is_dir()) if root.exists() else []


def find(key, where=("asil", "deneme", "bekleyen"), latest_ok=False):
    """Klasor adinin parcasiyla oturum bulur. latest_ok: birden fazlaysa en yenisini al."""
    hits = [s for w in where for s in sessions(w) if key in s.name]
    exact = [s for s in hits if s.name == key]
    if exact:
        return exact[0]
    if not hits:
        sys.exit(f"'{key}' ile eslesen oturum yok. Liste icin: python veri_yonet.py liste "
                 f"(denemeler icin --deneme)")
    if len(hits) > 1 and latest_ok:
        latest = max(hits, key=lambda p: p.name)
        print(f"('{key}' ile {len(hits)} oturum var, en yenisi gosteriliyor: {latest.name})")
        return latest
    if len(hits) > 1:
        print(f"'{key}' birden fazla oturumla eslesti, tam klasor adini yaz:")
        for s in hits:
            print("  ", s.relative_to(config.BASE_DIR))
        sys.exit(1)
    return hits[0]


def read_rows(sess):
    path = sess / "labels.csv"
    with open(path, encoding="utf-8") as fh:
        r = csv.DictReader(fh)
        return r.fieldnames, list(r)


def write_rows(sess, fields, rows):
    path = sess / "labels.csv"
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def read_info(sess):
    p = sess / "session_info.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def write_info(sess, info):
    (sess / "session_info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False),
                                            encoding="utf-8")


def task_images(sess, gorev_no):
    """Bir gorevin kare dosyalari (.jpg + .npy). Ad: <kisi>_<gorevno>_<gorev>_<ms>.jpg"""
    out = []
    for f in (sess / "frames").glob("*/*"):
        parts = f.name.split("_")
        if len(parts) >= 3 and parts[1].isdigit() and int(parts[1]) == int(gorev_no):
            out.append(f)
    return out


def check_collect(rows, sess):
    if not rows or "gorev_no" not in rows[0]:
        sys.exit(f"{sess.name}: bu oturum eski formatta / gorev bilgisi yok. "
                 "Sadece tamamen silinebilir (sil).")


def confirm(msg, yes):
    if yes:
        return True
    return input(f"{msg} [e/h]: ").strip().lower() in ("e", "evet", "y")


# ----------------------------------------------------------------- komutlar
def cmd_liste(a):
    where = ("deneme" if a.deneme else "silinen" if a.silinen else
             "bekleyen" if a.bekleyen else "asil")
    ss = sessions(where)
    print(f"\n{where.upper()} oturumlar ({ROOTS[where].relative_to(config.BASE_DIR)}): {len(ss)}\n")
    if not ss:
        return
    print(f"{'oturum':40s} {'kisi':5s} {'mod':8s} " +
          " ".join(f"{str(config.CLASS_NO[c]) + '_' + c[:9]:>11s}" for c in config.CLASSES) + "  gecersiz_gorev")
    total = Counter()
    for s in ss:
        info = read_info(s)
        try:
            _, rows = read_rows(s)
        except FileNotFoundError:
            rows = []
        cnt = Counter()
        for r in rows:
            if r.get("gecerli", "1") == "0":
                continue
            cnt[r.get("elle_etiket") or r.get("etiket") or r.get("label", "?")] += 1
        total += cnt
        print(f"{s.name:40s} {info.get('kisi', '') or '-':5s} {info.get('mod', 'eski'):8s} " +
              " ".join(f"{cnt[c]:>11d}" for c in config.CLASSES) +
              f"  {len(info.get('gecersiz_gorevler', {}))}")
    print(f"{'TOPLAM (gecerli satir)':55s} " + " ".join(f"{total[c]:>11d}" for c in config.CLASSES))


def cmd_goster(a):
    sess = find(a.oturum, latest_ok=True)
    info = read_info(sess)
    _, rows = read_rows(sess)
    check_collect(rows, sess)
    print(f"\n{sess.relative_to(config.BASE_DIR)}  kisi={info.get('kisi')}  "
          f"deneme={info.get('deneme', False)}\n")
    by = defaultdict(list)
    for r in rows:
        by[r["gorev_no"]].append(r)
    print(f"{'no':>3s}  {'gorev':12s} {'etiket':22s} {'satir':>5s} {'kare':>5s}  "
          f"{'program_ayni':>12s}  durum")
    for no in sorted(by, key=lambda x: int(x) if x else 0):
        rs = by[no]
        lbl = rs[0]["elle_etiket"] or "(serbest)"
        ok = str(no) not in info.get("gecersiz_gorevler", {})
        agree = sum(r["etiket"] == r["elle_etiket"] for r in rs) / len(rs)
        n_img = len([f for f in task_images(sess, no) if f.suffix == ".jpg"]) if no else 0
        neden = info.get("gecersiz_gorevler", {}).get(str(no), "")
        n_del = sum(1 for st in info.get("silinen_kareler", {}) if st.split("_")[1].isdigit()
                    and int(st.split("_")[1]) == int(no or 0))
        status = "gecerli" if ok else "GECERSIZ (" + neden + ")"
        if ok and n_del:
            status += f" ({n_del} kare silindi)"
        print(f"{no:>3s}  {rs[0]['gorev']:12s} {lbl:22s} {len(rs):>5d} {n_img:>5d}  "
              f"{agree:>11.0%}  {status}")
    print("\nprogram_ayni: programin kendi tahmininin talimat etiketiyle ayni oldugu oran")


def cmd_gorev_sil(a):
    sess = find(a.oturum)
    fields, rows = read_rows(sess)
    check_collect(rows, sess)
    info = read_info(sess)
    trash = config.SILINEN_DIR / sess.name
    for no in a.gorev_no:
        hit = [r for r in rows if r["gorev_no"] == str(no)]
        if not hit:
            print(f"gorev {no} bulunamadi")
            continue
        for r in hit:
            r["gecerli"] = "0"
        moved = 0
        for f in task_images(sess, no):
            dst = trash / f.relative_to(sess)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(dst))
            moved += 1
        info.setdefault("gecersiz_gorevler", {})[str(no)] = a.neden
        print(f"gorev {no} ({hit[0]['gorev']}): {len(hit)} satir gecersiz, {moved} dosya "
              f"-> {trash.relative_to(config.BASE_DIR)}")
    write_rows(sess, fields, rows)
    write_info(sess, info)


def cmd_gorev_geri(a):
    sess = find(a.oturum)
    fields, rows = read_rows(sess)
    check_collect(rows, sess)
    info = read_info(sess)
    trash = config.SILINEN_DIR / sess.name
    # tek tek silinmis kareler (kare-sil) bolum geri alinsa da silinmis kalir
    deleted = set(info.get("silinen_kareler", {}))
    deleted_t = [_stem_time(st) for st in deleted]
    for no in a.gorev_no:
        hit = [r for r in rows if r["gorev_no"] == str(no)]
        for r in hit:
            if not any(abs(float(r["timestamp"]) - t) <= KARE_PENCERE for t in deleted_t):
                r["gecerli"] = "1"
        back = 0
        if trash.exists():
            for f in task_images(trash, no):
                if _stem(f.name) in deleted:
                    continue
                dst = sess / f.relative_to(trash)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(f), str(dst))
                back += 1
        info.get("gecersiz_gorevler", {}).pop(str(no), None)
        print(f"gorev {no}: {len(hit)} satir tekrar gecerli, {back} dosya geri geldi")
        if back == 0:
            print("   (kare bulunamadi; sadece CSV satirlari geri geldi)")
    write_rows(sess, fields, rows)
    write_info(sess, info)


def cmd_etiket_degistir(a):
    sess = find(a.oturum)
    new_cls = NO_TO_CLASS.get(a.etiket) or (a.etiket.upper() if a.etiket.upper() in config.CLASSES
                                             else None)
    if not new_cls:
        sys.exit("Etiket 1, 2, 3 ya da 4 olmali (1 ODAKLI, 2 DIKKAT_DAGINIK, "
                 "3 DIKKAT_DAGINIK_ASAGI, 4 KISI_YOK)")
    fields, rows = read_rows(sess)
    check_collect(rows, sess)
    hit = [r for r in rows if r["gorev_no"] == str(a.gorev_no)]
    if not hit:
        sys.exit(f"gorev {a.gorev_no} bulunamadi")
    old = hit[0]["elle_etiket"]
    new_dir = f"{config.CLASS_NO[new_cls]}_{new_cls}"
    for f in task_images(sess, a.gorev_no):
        dst = sess / "frames" / new_dir / f.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(f), str(dst))
    for r in hit:
        r["elle_etiket"] = new_cls
        r["elle_etiket_no"] = str(config.CLASS_NO[new_cls])
        if "elle_ana_etiket" in r:
            r["elle_ana_etiket"] = config.MAIN_CLASS[new_cls]
        if r["image_file"]:
            r["image_file"] = f"frames/{new_dir}/{Path(r['image_file']).name}"
    write_rows(sess, fields, rows)
    info = read_info(sess)
    info.setdefault("etiket_degisiklikleri", []).append(
        {"gorev_no": a.gorev_no, "eski": old, "yeni": new_cls})
    write_info(sess, info)
    print(f"gorev {a.gorev_no} ({hit[0]['gorev']}): {old} -> {new_cls} ({len(hit)} satir, kareler tasindi)")


def cmd_sil(a):
    sess = find(a.oturum)
    if not confirm(f"{sess.relative_to(config.BASE_DIR)} silinsin mi? (logs_silinen/ klasorune tasinir)",
                   a.evet):
        return print("iptal")
    dst = config.SILINEN_DIR / sess.name
    if dst.exists():  # daha once gorev silinmisse o klasorle birlestir
        for f in sess.rglob("*"):
            if f.is_file():
                t = dst / f.relative_to(sess)
                t.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(f), str(t))
        shutil.rmtree(sess)
    else:
        config.SILINEN_DIR.mkdir(parents=True, exist_ok=True)
        shutil.move(str(sess), str(dst))
    (dst / "_nereden.txt").write_text(sess.parent.name, encoding="utf-8")
    print(f"tasindi: {dst.relative_to(config.BASE_DIR)}  (geri almak icin: geri-al {sess.name})")


def cmd_geri_al(a):
    sess = find(a.oturum, where=("silinen",))
    origin = (sess / "_nereden.txt")
    if not origin.exists():
        sys.exit("Bu klasor sadece silinmis gorev kareleri iceriyor; gorev-geri kullan.")
    root = config.BASE_DIR / origin.read_text(encoding="utf-8").strip()
    origin.unlink()
    shutil.move(str(sess), str(root / sess.name))
    print(f"geri geldi: {(root / sess.name).relative_to(config.BASE_DIR)}")


def cmd_tasi(a):
    if a.asil == a.deneme:
        sys.exit("--asil ya da --deneme sec")
    target = "asil" if a.asil else "deneme"
    sess = find(a.oturum)
    info = read_info(sess)
    if target == "asil" and info.get("kisi") == config.DENEME_KISI:
        sys.exit(f"{config.DENEME_KISI} deneme kodudur, asil veri setine tasinamaz.")
    root = ROOTS[target]
    root.mkdir(parents=True, exist_ok=True)
    shutil.move(str(sess), str(root / sess.name))
    info["deneme"] = target == "deneme"
    write_info(root / sess.name, info)
    print(f"tasindi: {(root / sess.name).relative_to(config.BASE_DIR)}")


KARE_PENCERE = 0.25   # bir karenin CSV'de kapsadigi sure (kareler 0,5 sn'de bir, satirlar 0,2 sn'de bir)


def _stem(name):
    name = Path(name).name
    for ext in (".yolo.json", ".jpg", ".npy"):
        if name.endswith(ext):
            return name[: -len(ext)]
    return name


def _stem_time(stem):
    return int(stem.rsplit("_", 1)[1]) / 1000.0


def delete_frames(sess, stems, neden="elle silindi"):
    """Tek tek kare siler: dosyalar logs_silinen/ klasorune tasinir, o karenin +-0,25 sn'sindeki
    CSV satirlari gecerli=0 olur. Bolumun geri kalani etkilenmez."""
    fields, rows = read_rows(sess)
    info = read_info(sess)
    trash = config.SILINEN_DIR / sess.name
    done = []
    for stem in stems:
        stem = _stem(stem)
        files = [f for f in (sess / "frames").glob(f"*/{stem}*")]
        if not files:
            print(f"  bulunamadi: {stem}")
            continue
        for f in files:
            dst = trash / f.relative_to(sess)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(dst))
        t = _stem_time(stem)
        for r in rows:
            if abs(float(r["timestamp"]) - t) <= KARE_PENCERE:
                r["gecerli"] = "0"
        info.setdefault("silinen_kareler", {})[stem] = neden
        done.append(stem)
    write_rows(sess, fields, rows)
    write_info(sess, info)
    return done


def restore_frames(sess, stems):
    fields, rows = read_rows(sess)
    info = read_info(sess)
    trash = config.SILINEN_DIR / sess.name
    bad_segments = set(info.get("gecersiz_gorevler", {}))
    done = []
    for stem in stems:
        stem = _stem(stem)
        files = list((trash / "frames").glob(f"*/{stem}*")) if trash.exists() else []
        for f in files:
            dst = sess / f.relative_to(trash)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(dst))
        t = _stem_time(stem)
        for r in rows:
            if abs(float(r["timestamp"]) - t) <= KARE_PENCERE and r["gorev_no"] not in bad_segments:
                r["gecerli"] = "1"
        info.get("silinen_kareler", {}).pop(stem, None)
        done.append(stem)
    write_rows(sess, fields, rows)
    write_info(sess, info)
    return done


def cmd_kare_sil(a):
    sess = find(a.oturum)
    done = delete_frames(sess, a.kareler, a.neden)
    print(f"{len(done)} kare silindi (logs_silinen/ klasorune tasindi). Geri almak icin: kare-geri")


def cmd_kare_geri(a):
    sess = find(a.oturum)
    done = restore_frames(sess, a.kareler)
    print(f"{len(done)} kare geri alindi")


def cmd_kod_degistir(a):
    """Oturumun katilimci kodunu degistirir (klasor adi, CSV, kare dosya adlari, oturum bilgisi).
    --asil verilirse gercek veri setine (logs/) de tasir. Ornek: K00 denemesini K001 yapmak."""
    import re
    new = a.yeni_kod.strip().upper()
    if not re.fullmatch(r"K\d{2,3}", new):
        sys.exit(f"Kod '{new}' gecersiz. K001 / K001 gibi olmali.")
    if new == config.DENEME_KISI and a.asil:
        sys.exit(f"{config.DENEME_KISI} deneme kodudur, gercek veri setine alinamaz.")
    sess = find(a.oturum)
    info = read_info(sess)
    old = info.get("kisi", "")
    if not old:
        sys.exit("Bu oturumda katilimci kodu yok (eski format).")
    target_root = config.LOG_DIR if a.asil else sess.parent
    new_name = sess.name[: -len(old)] + new if sess.name.endswith("_" + old) else sess.name + "_" + new
    dst = target_root / new_name
    if dst.exists():
        sys.exit(f"Hedef zaten var: {dst.relative_to(config.BASE_DIR)}")
    clash = [p.name for p in config.LOG_DIR.glob(f"session_*_{new}") if p.is_dir()]
    if clash and not a.evet:
        print(f"[UYARI] {new} koduyla gercek veri setinde zaten kayit var: {clash}")
        if not confirm("Yine de devam edilsin mi (ayni kisi mi)?", False):
            return print("iptal")
    if not confirm(f"{sess.relative_to(config.BASE_DIR)}: kod {old} -> {new}"
                   f"{' ve GERCEK VERI SETINE tasinacak' if a.asil else ''}. Onayliyor musun?", a.evet):
        return print("iptal")
    # 1) kare dosyalari: <eski>_... -> <yeni>_...
    n_files = 0
    for f in (sess / "frames").glob("*/*"):
        if f.name.startswith(old + "_"):
            f.rename(f.with_name(new + f.name[len(old):]))
            n_files += 1
    # 2) CSV
    fields, rows = read_rows(sess)
    for r in rows:
        r["kisi"] = new
        if r.get("image_file"):
            folder, _, fname = r["image_file"].rpartition("/")
            if fname.startswith(old + "_"):
                r["image_file"] = f"{folder}/{new}{fname[len(old):]}"
    write_rows(sess, fields, rows)
    # 3) oturum bilgisi
    info["kisi"] = new
    info.setdefault("kod_degisiklikleri", []).append({"eski": old, "yeni": new})
    if a.asil:
        info["deneme"] = False
        info["kaydedilen_yer"] = "asil"
    write_info(sess, info)
    # 4) klasor adi / yeri
    target_root.mkdir(parents=True, exist_ok=True)
    shutil.move(str(sess), str(dst))
    print(f"{old} -> {new}: {len(rows)} satir, {n_files} dosya yeniden adlandirildi")
    print(f"yeni yer: {dst.relative_to(config.BASE_DIR)}")


def main():
    p = argparse.ArgumentParser(description="Kayitli veriyi listele / sil / duzelt",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = p.add_subparsers(dest="komut", required=True)
    s = sub.add_parser("liste")
    s.add_argument("--deneme", action="store_true")
    s.add_argument("--silinen", action="store_true")
    s.add_argument("--bekleyen", action="store_true",
                   help="cikista secim yapilmadan kalan kayitlar")
    s.set_defaults(func=cmd_liste)
    s = sub.add_parser("goster")
    s.add_argument("oturum")
    s.set_defaults(func=cmd_goster)
    s = sub.add_parser("gorev-sil")
    s.add_argument("oturum")
    s.add_argument("gorev_no", nargs="+", type=int)
    s.add_argument("--neden", default="elle silindi")
    s.set_defaults(func=cmd_gorev_sil)
    s = sub.add_parser("gorev-geri")
    s.add_argument("oturum")
    s.add_argument("gorev_no", nargs="+", type=int)
    s.set_defaults(func=cmd_gorev_geri)
    s = sub.add_parser("etiket-degistir")
    s.add_argument("oturum")
    s.add_argument("gorev_no", type=int)
    s.add_argument("etiket", help="1 ODAKLI, 2 DIKKAT_DAGINIK, 3 DIKKAT_DAGINIK_ASAGI, 4 KISI_YOK")
    s.set_defaults(func=cmd_etiket_degistir)
    s = sub.add_parser("sil")
    s.add_argument("oturum")
    s.add_argument("--evet", action="store_true", help="onay sormadan")
    s.set_defaults(func=cmd_sil)
    s = sub.add_parser("geri-al")
    s.add_argument("oturum")
    s.set_defaults(func=cmd_geri_al)
    s = sub.add_parser("kare-sil")
    s.add_argument("oturum")
    s.add_argument("kareler", nargs="+", help="kare dosya adlari (orn. K011_04_p3_asagi_1796...jpg)")
    s.add_argument("--neden", default="elle silindi")
    s.set_defaults(func=cmd_kare_sil)
    s = sub.add_parser("kare-geri")
    s.add_argument("oturum")
    s.add_argument("kareler", nargs="+")
    s.set_defaults(func=cmd_kare_geri)
    s = sub.add_parser("kod-degistir")
    s.add_argument("oturum")
    s.add_argument("yeni_kod")
    s.add_argument("--asil", action="store_true", help="gercek veri setine (logs/) da tasi")
    s.add_argument("--evet", action="store_true", help="onay sormadan")
    s.set_defaults(func=cmd_kod_degistir)
    s = sub.add_parser("tasi")
    s.add_argument("oturum")
    s.add_argument("--asil", action="store_true")
    s.add_argument("--deneme", action="store_true")
    s.set_defaults(func=cmd_tasi)
    a = p.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
