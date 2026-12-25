# -*- coding: utf-8 -*-
"""Dil sayfalarinin HAM HTML'inde (betik calismadan) Turkce varsayilan metin yok (25.12, mobilcv-veri #43).
Neden: betik calistirmayan okuyucular (bazi yapay zeka tarayicilari, Semrush) /zh/ gibi sayfalari Turkce saniyordu.
Kontrol: 10 dil sayfasinda script/style/template disindaki metin ve placeholder, data-placeholder, aria-label, title,
alt ozniteliklerinde Turkce harf (ğ ş ı İ Ğ Ş) ya da tipik Turkce arayuz kelimesi yok. Dil secicideki "Türkçe" haric.
Tarayici gerektirmez. Kullanim: python3 tests/ham_dil.py [depo_koku]"""
import os, re, sys
from html.parser import HTMLParser
KOK = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('http') else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TR = re.compile(r'[ğşıİĞŞ]|\b(Ekle|Kaldır|Eğitim|Seçin|İsteğe|Doğum|Deneyimi|Hakkımda|Yetenekler|Diller|Referanslar|Önizleme|Şablon|Kağıt|Temizle)\b')
IZIN = {'Türkçe'}
class P(HTMLParser):
    def __init__(s): super().__init__(convert_charrefs=True); s.ic = 0; s.bul = []; s.govde = False
    def handle_starttag(s, t, a):
        if t == 'body': s.govde = True
        if t in ('script', 'style', 'template'): s.ic += 1
        if s.govde:
            for k, v in a:
                if k in ('placeholder', 'data-placeholder', 'aria-label', 'title', 'alt') and v and TR.search(v) and v not in IZIN: s.bul.append(f'{k}="{v[:50]}"')
    def handle_endtag(s, t):
        if t in ('script', 'style', 'template') and s.ic: s.ic -= 1
    def handle_data(s, d):
        d = d.strip()
        if s.govde and not s.ic and d and d not in IZIN and TR.search(d): s.bul.append(d[:60])
hata = 0
for dil in ['en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'zh', 'ja']:
    p = P(); p.feed(open(os.path.join(KOK, dil, 'index.html'), encoding='utf-8').read())
    ok = not p.bul; hata += not ok
    print(f"| {'✅' if ok else '❌'} | {dil}: ham HTML'de Turkce yok | {len(p.bul)} {p.bul[:3]} |")
print(f"\nSONUC: {'GECTI' if not hata else f'{hata} HATA'}")
sys.exit(1 if hata else 0)
