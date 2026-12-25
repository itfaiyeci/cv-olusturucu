# -*- coding: utf-8 -*-
"""ATS metin PDF varsayilan (19.12, kurucu "hazirla"): bayrak olmadan tek sutunlu sablonlar gercek metin PDF uretir.
Senaryolar:
  1) Bayraksiz, Klasik, 5 dil (tr/en/de/ar/ja): PDF'te resim YOK, ad metin olarak okunur.
  2) Bayraksiz, Modern (iki sutun): 25.12'den beri metin PDF (#48); tek sayfada resim yok, ad metinde.
  3) Kapatma anahtari ?metinpdf=0: Klasik resimli yola doner (sorun cikarsa tek satirla geri alma yolu).
  4) Kapatma anahtari localStorage mcvMetinPdf=0: ayni.
Kullanim: python3 tests/ats_varsayilan.py http://localhost:8000/"""
import os, sys, time, base64, json, unicodedata
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
AD = {'tr': 'Ayşe Yılmaz', 'en': 'Emma Carter', 'de': 'Anna Schmidt', 'ar': 'سارة أحمد', 'ja': '山田 花子'}

def veri(dil, tpl):
    return {"personalInfo": {"fullname": AD[dil], "profession": "Test", "phone": "0532 123 45 67", "email": "test@example.com", "address": "Ankara"},
            "about": "Test.", "template": tpl, "experience": [{"title": "Test", "company": "Test", "duration": "2021 - 2024", "description": "Test."}]}

def uret(dil, tpl, sorgu='', ls=None):
    ctx = b.new_context(viewport={'width': 1280, 'height': 900})
    s = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1');"
    s += ("localStorage.setItem('mcvMetinPdf'," + json.dumps(ls) + ");" if ls is not None else "localStorage.removeItem('mcvMetinPdf');") + "}catch(e){}"
    ctx.add_init_script(s)
    pg = ctx.new_page(); pg.on('dialog', lambda d: d.accept())
    pg.goto(BASE + ('' if dil == 'tr' else dil + '/') + sorgu); time.sleep(2)
    pg.evaluate('d=>autoSaveManager.applyData(d)', veri(dil, tpl)); time.sleep(1)
    pg.evaluate('t=>window.applyCvTemplate(t)', tpl); time.sleep(1)
    b64 = pg.evaluate("()=>generateCvPdf().then(d=>d.output('datauristring').split(',')[1])")
    ctx.close()
    d = pymupdf.open(stream=base64.b64decode(b64), filetype='pdf')
    resim = sum(len(p.get_images()) for p in d); metin = ''.join(p.get_text() for p in d)
    return resim, metin

def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'en', 'de', 'ar', 'ja'):
        r, m = uret(dil, 'tpl-classic')
        ad_var = AD[dil] in unicodedata.normalize('NFKC', m)  # Arapca PDF'te sunum bicimleriyle yazilir: NFKC
        kontrol(f'bayraksiz Klasik {dil}: metin PDF', r == 0 and ad_var, f'resim {r}, ad metinde {ad_var}')
    r, m = uret('en', '')
    kontrol('bayraksiz Modern en: metin PDF', r == 0 and AD['en'] in m, f'resim {r}')
    r, m = uret('en', '', '?metinpdf=0')
    kontrol('?metinpdf=0 Modern en: resimli yol', r >= 1, f'resim {r}')
    r, m = uret('en', 'tpl-classic', '?metinpdf=0')
    kontrol('?metinpdf=0 Klasik en: resimli yol', r >= 1, f'resim {r}')
    r, m = uret('en', 'tpl-classic', ls='0')
    kontrol('mcvMetinPdf=0 Klasik en: resimli yol', r >= 1, f'resim {r}')
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
