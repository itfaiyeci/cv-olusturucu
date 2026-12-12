# -*- coding: utf-8 -*-
"""Uyari/onay pencereleri sayfanin dilinde mi (12.12: 10 dil sayfasinda Turkce cikiyordu). Kullanim: python3 tests/mesajlar.py http://localhost:8000/"""
import os, re, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
TR = re.compile(r'Maksimum|ekleyebilirsiniz|temizle|emin misiniz|Lütfen|oluştu|Gönderiliyor')
# Statik: dil sayfalarinda alert/confirm/textContent icinde Turkce metin kalmamali
for l in 'en de fr es it pt ru ar ja zh'.split():
    s = open(f'{l}/index.html', encoding='utf-8').read()
    bul = re.findall(r"(?:alert|confirm)\(\s*[`'\"]([^`'\"]*[çşğıİÇŞĞÖÜöü][^`'\"]*)[`'\"]", s)
    bul += re.findall(r"textContent\s*=\s*[`'\"]([^`'\"]*[çşğıİÇŞĞ][^`'\"]*)[`'\"]", s)
    if bul: HATA.append(l); print(f'| ❌ | {l} statik | {bul[:3]} |')
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for l in ('tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'ja', 'zh'):
        ctx = b.new_context(); pg = ctx.new_page(); msj = []
        def dlg(d): msj.append(d.message); d.accept()
        pg.on('dialog', dlg)
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}")
        pg.goto(BASE + ('' if l == 'tr' else l + '/')); time.sleep(1.5)
        for _ in range(6): pg.evaluate("() => document.getElementById('add-experience-btn').click()"); time.sleep(0.1)
        for _ in range(11): pg.evaluate("() => document.getElementById('add-skill-btn').click()"); time.sleep(0.05)
        pg.click('#clear-all'); time.sleep(1)
        f = []
        if len(msj) < 4: f.append(f'{len(msj)} pencere')
        if l == 'tr':
            if not all(TR.search(m) for m in msj): f.append(f'Turkce degil: {msj[:2]}')
        else:
            f += [f'Turkce: {m[:50]}' for m in msj if TR.search(m)]
        print(f"| {'✅' if not f else '❌'} | {l} | {msj[:4] if f else len(msj)} {f[:3]} |", flush=True)
        if f: HATA.append(l)
        ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
