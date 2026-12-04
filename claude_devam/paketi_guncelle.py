"""Claude'a verilecek devam paketini gunceller: tum kaynak kodlari tek dosyada toplar.

Kullanim (proje klasorunde):  python claude_devam/paketi_guncelle.py
Cikti: claude_devam/01_KAYNAK_KODLAR.md
"""
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "01_KAYNAK_KODLAR.md"
# Depodaki butun kod ve belge dosyalari (git'in takip ettigi; yuz fotograflari zaten disarida)
FILES = [f for f in subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).split()
         if Path(f).suffix in (".py", ".bat", ".md", ".txt") and not f.startswith("claude_devam/0")]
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
