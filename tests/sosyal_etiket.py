# -*- coding: utf-8 -*-
"""Klasik, Standart, ABD ve Kompakt PDF'inde sosyal simge harfleri ("in", "gh", "x") metne karismamali (27.12, mobilcv-veri #64).
Yerine LinkedIn / GitHub / X yazar (ABD'de etiketsiz). Kontrol: 11 dil x 4 sablon: tek basina harf yok, uc adres butun ve baglantili, etiket var.
Kullanim: python3 tests/sosyal_etiket.py http://localhost:8000/"""
import base64, os, sys, time
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
SM = {'linkedin': 'linkedin.com/in/ornek-kisi', 'github': 'github.com/ornek', 'twitter': 'x.com/ornek'}
HATA = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in 'tr en de fr es it pt ru ar ja zh'.split():
        c = b.new_context(viewport={'width': 1280, 'height': 900}, locale='tr-TR')
        c.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
        g = c.new_page(); g.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.1)
        g.evaluate('v=>autoSaveManager.applyData(v)', {'personalInfo': {'fullname': 'Ayse Yilmaz', 'phone': '532 123 4567', 'email': 'ayse@example.com', 'address': 'Ankara'}, 'about': 'Ornek 123.', 'socialMedia': SM}); time.sleep(.6)
        for tpl in ('tpl-classic', 'tpl-top', 'tpl-resume', 'tpl-compact'):
            g.evaluate('t=>applyCvTemplate(t)', tpl); time.sleep(.3)
            d = pymupdf.open(stream=base64.b64decode(g.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
            k = [w[4] for s in d for w in s.get_text('words')]; bag = {l.get('uri') for s in d for l in s.get_links()}
            harf = [w for w in k if w in ('in', 'gh', 'x')]; et = [w for w in k if w in ('LinkedIn', 'GitHub', 'X')]
            ok = not harf and all(v in k for v in SM.values()) and all('https://' + v in bag for v in SM.values()) and et == ([] if tpl == 'tpl-resume' else ['LinkedIn', 'GitHub', 'X'])
            print(f"| {'✅' if ok else '❌'} | {dil} {tpl} | harf={harf} etiket={et} baglanti={len(bag)} |", flush=True)
            if not ok: HATA.append((dil, tpl))
        c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})"); sys.exit(1 if HATA else 0)
