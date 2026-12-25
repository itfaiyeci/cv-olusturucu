# -*- coding: utf-8 -*-
"""Bolum basliklari arasi bosluk tutarli (25.12, mobilcv-veri #57).
Sorun: bolumun son maddesinin alt boslugu + kesik cizgisi bolum araligina ekleniyordu; Klasik'te
maddeli bolumden sonraki baslik 32 pt, paragraftan sonraki 14 pt uzaktaydi.
Kontrol (Klasik, Standart, Kompakt; tr, en, ru, ar; zorunlu+deneyim ve tam 2 kayit; metin PDF 1. sayfa):
ilk baslik haric (Diller dahil, 25.12 ikinci duzeltme), baslik ustu bosluklarin farki <= 5 pt (oncesinde 18 pt; Arapca sayfa daha sik, 25.12'de gozle bakildi).
Kullanim: python3 tests/bolum_boslugu.py http://localhost:8000/"""
import os, sys, time, base64, re, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
N = lambda s: re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', s)).strip().lower()
def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ['tr', 'en', 'ru', 'ar']:
        ctx = b.new_context(viewport={'width': 1280, 'height': 900})
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
        pg = ctx.new_page(); pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.3)
        for sen, fn in [('zorunlu', lambda: G.zorunlu(dil, True)), ('tam2', lambda: G.tam(dil, 2))]:
            for s, ad in [('tpl-classic', 'Klasik'), ('tpl-top', 'Standart'), ('tpl-compact', 'Kompakt')]:
                v = fn(); v['template'] = s
                pg.evaluate('v=>autoSaveManager.applyData(v)', v); time.sleep(0.4); pg.evaluate('t=>window.applyCvTemplate(t)', s); time.sleep(0.5)
                bas = pg.evaluate("()=>[...document.querySelectorAll('.section-title')].filter(e=>e.offsetParent&&(e.innerText||'').trim()).map(e=>e.innerText.trim())")
                d = pymupdf.open(stream=base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
                p = d[0]; spans = [(sp['bbox'], sp['text']) for bl in p.get_text('dict')['blocks'] for l in bl.get('lines', []) for sp in l['spans'] if sp['text'].strip()]
                g = []
                for bb, t in spans:
                    if N(t) in [N(x) for x in bas]:
                        ust = [sb[3] for sb, st in spans if sb[3] <= bb[1] + 0.5 and sb[3] > bb[1] - 200]
                        if ust: g.append(round(bb[1] - max(ust), 1))
                g = g[1:]
                kontrol(f'{dil} {ad} {sen}: baslik ustu bosluk tutarli', len(g) < 2 or max(g) - min(g) <= 5, f'{g}')
        ctx.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}")
sys.exit(1 if HATA else 0)
