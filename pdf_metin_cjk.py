# -*- coding: utf-8 -*-
"""Metin PDF (ATS C) icin GORUNUR Japonca ve Cince yazi tipleri uretir: fonts/pdf-metin/{jp,zh}-{1,2,3}.ttf

Neden: metin PDF'te yazi gercek harf olarak cizilir; jsPDF yalniz TrueType (glyf) okur ve tam bir CJK fontunu
tarayicida bir kerede yuklemek cok agir (JP ~5 MB). Fontsource parcalari Google'in siklik sirasina gore
bolunmustur (buyuk numara = sik kullanilan harf). Bu betik parcalari sikliga gore 3 kademede birlestirir:
  1: Latin + Kiril + Vietnam + en sik ~2600 (JP) / ~3400 (ZH) harf  -> CV'lerin cogu yalniz bunu indirir
  2: sonraki ~4000 harf
  3: kalan BMP harfleri
Tarayici once 1'i yukler; CV'de 1'de olmayan harf varsa 2'yi, sonra 3'u. PDF'e jsPDF yalniz kullanilan
harfleri gomer. Duzen/ipucu tablolari (GSUB/GPOS/hinting) atilir: jsPDF kullanmaz.
Yalniz BMP (jsPDF cmap format 4 okur); BMP disi harf varsa metin yolu resimli yola duser.
Kalin dosya yok (sitede JP yalniz 400 yuklu; kalinlik PDF'te kontur ile verilir).

Kaynaklar (SIL Open Font License 1.1; degistirilmis surum):
  jp: fonts/jp (@fontsource/noto-sans-jp 5.3.0, 400) - sitenin ekranda kullandigi font
  zh: @fontsource/noto-sans-sc 5.3.1 (400)  -> npm pack @fontsource/noto-sans-sc@5.3.1 ; tar xzf ...
Kullanim: python3 pdf_metin_cjk.py <noto-sans-sc paket klasoru (package/)>
Gerekenler: pip install fonttools brotli
"""
import io
import re
import sys
import tempfile
from pathlib import Path

from fontTools import subset
from fontTools.merge import Merger
from fontTools.ttLib import TTFont

ROOT = Path(__file__).parent
OUT = ROOT / "fonts" / "pdf-metin"
SINIR = {"jp": [3000, 7000], "zh": [3500, 7500]}  # kademe sinirlari (toplam harf sayisi)


def sira(fn):
    m = re.search(r"-(\d+)-400", fn)
    return int(m.group(1)) if m else 10 ** 6  # latin/cyrillic/vietnamese parcalari en basa


def temizle(src, dst):
    t = TTFont(src)
    cps = {c for c in t.getBestCmap() if c <= 0xFFFF}
    o = subset.Options()
    o.hinting = False
    o.layout_features = []
    o.drop_tables += ["GPOS", "GSUB", "GDEF", "BASE", "STAT", "vhea", "vmtx", "gasp", "prep", "fpgm", "cvt ", "DSIG"]
    o.notdef_outline = True
    o.glyph_names = False
    s = subset.Subsetter(o)
    s.populate(unicodes=cps)
    s.subset(t)
    t.save(dst)
    return len(cps)


def kur(dil, css, kok, tmp):
    dosyalar = re.findall(r"url\(\.?/?(?:files/)?([^)]+\.woff2)\)", css.read_text(encoding="utf-8"))
    dosyalar.sort(key=lambda x: -sira(x))
    gruplar, top, si = [[]], 0, 0
    for fn in dosyalar:
        dst = str(Path(tmp) / (fn + ".ttf"))
        top += temizle(str(kok / fn), dst)
        gruplar[-1].append(dst)
        if si < len(SINIR[dil]) and top >= SINIR[dil][si]:
            gruplar.append([])
            si += 1
    for i, g in enumerate([g for g in gruplar if g]):
        f = Merger().merge(g)
        f["name"].setName("MobilCV PDF " + dil.upper() + " " + str(i + 1), 1, 3, 1, 0x409)
        b = io.BytesIO()
        f.save(b)
        (OUT / f"{dil}-{i + 1}.ttf").write_bytes(b.getvalue())
        print(dil, i + 1, len(g), "parca", len(TTFont(io.BytesIO(b.getvalue())).getBestCmap()), "harf", len(b.getvalue()) // 1024, "KB")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sc = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "OFL-LICENSE.txt").write_bytes((ROOT / "fonts" / "jp" / "OFL-LICENSE.txt").read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        kur("jp", ROOT / "fonts" / "jp" / "jp.css", ROOT / "fonts" / "jp", tmp)
        kur("zh", sc / "400.css", sc / "files", tmp)


if __name__ == "__main__":
    main()
