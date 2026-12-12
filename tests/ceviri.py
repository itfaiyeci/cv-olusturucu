# -*- coding: utf-8 -*-
"""CV icerigi tarayici cevirisinden korunuyor mu (statik, 11 sayfa).
12.12 telefon testi: Chrome'un otomatik cevirisi acikken Cince sayfada CV'nin kendisi de cevrildi (ad "Wang Xiaoyan",
yetenekler, basliklar); cevrilen ipucu metinleri dolu sanildi ve PDF'e "Proje Adi" gibi satirlar basildi.
Kullanim: python3 tests/ceviri.py"""
import re, sys
SAYFA = ['index.html'] + [l + '/index.html' for l in 'en de fr es it pt ru ar ja zh'.split()]
hata = []
for f in SAYFA:
    s = open(f, encoding='utf-8').read()
    ok = (re.search(r'<div [^>]*id="cv-form"[^>]*translate="no"', s) and re.search(r'<div id="preview-content"[^>]*translate="no"', s)
          and s.count('rk-page notranslate" translate="no"') == 4)
    print(f"| {'✅' if ok else '❌'} | {f} |")
    if not ok: hata.append(f)
print(f"\n{len(SAYFA) - len(hata)}/{len(SAYFA)} sayfa")
sys.exit(1 if hata else 0)
