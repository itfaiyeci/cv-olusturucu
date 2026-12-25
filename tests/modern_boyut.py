# -*- coding: utf-8 -*-
"""Modern (resimli PDF) dosya boyutu: 2 sayfalik CV 1 MB yukleme sinirinin rahatca altinda (25.12, mobilcv-veri #48).
Neden: JPEG kalitesi 1.0 idi; 2 sayfa ~0,9-1,07 MB, bazi yukleme formlari (or. DigiParser) 1 MB'ta reddediyor.
Kontrol (tr, ru, ja; hayali tam CV, 2 sayfa): PDF < 700 KB, sayfa sayisi 2, gorunmez katmanda ad ve e-posta var.
Kullanim: python3 tests/modern_boyut.py http://localhost:8000/"""
import os, sys, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ['tr', 'ru', 'ja']:
        ctx = b.new_context(viewport={'width': 1280, 'height': 900})
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
        pg = ctx.new_page(); pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.3)
        v = G.tam(dil, 2); v['template'] = ''
        pg.evaluate('v=>autoSaveManager.applyData(v)', v); time.sleep(0.6); pg.evaluate("()=>window.applyCvTemplate('')"); time.sleep(0.6)
        raw = base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")); ctx.close()
        doc = pymupdf.open(stream=raw, filetype='pdf'); t = ''.join(p.get_text() for p in doc)
        kb = len(raw) // 1024
        kontrol(f'{dil} Modern 2 sayfa < 700 KB', len(doc) == 2 and kb < 700, f'{len(doc)} sayfa, {kb} KB')
        kontrol(f'{dil} katmanda ad ve e-posta', v['personalInfo']['fullname'] in t and v['personalInfo']['email'] in t, '')
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}")
sys.exit(1 if HATA else 0)
