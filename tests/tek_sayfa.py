# -*- coding: utf-8 -*-
"""MCV_TEK_SAYFA (26.12, mobilcv-veri #52): cok az tasan CV'de son bolum tek basina 2. sayfada kalmasin.
- her bolumde tek kayit, Klasik (tr, de, ar): 1 sayfa; yazi boyutlari main'dekiyle ayni kume (kucultme yok); form eski haline doner
- 2 kayitli CV (buyuk tasma): 2 sayfa ve bosluklara dokunulmaz"""
import base64, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gorunum_veri as G
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'; hata = 0
def yaz(ok, ad, x=''):
    global hata; hata += not ok; print(f"| {'✅' if ok else '❌'} | {ad} | {x} |", flush=True)
BOS = "()=>[...document.querySelectorAll('#cv-form .right-column .section')].map(e=>getComputedStyle(e).marginBottom+e.style.cssText).join()"
with sync_playwright() as pw:
    b = getattr(pw, os.environ.get('MCV_TARAYICI', 'chromium')).launch()
    for dil in ('tr', 'de', 'ar', 'en'):
        for n, bek in ((1, 1), (2, 2)):
            v = G.tam(dil, n); v['language'] = dil; v['template'] = 'tpl-classic'
            c = b.new_context(viewport={'width': 1280, 'height': 900}); g = c.new_page()
            g.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1');localStorage.setItem('mobilcv_data'," + json.dumps(json.dumps(v)) + ")}catch(e){}")
            g.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(2)
            once = g.evaluate(BOS)
            d = pymupdf.open(stream=base64.b64decode(g.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
            boy = sorted({round(s['size'], 1) for p in d for bl in p.get_text('dict')['blocks'] for l in bl.get('lines', []) for s in l['spans'] if s['text'].strip()})
            yaz(len(d) == bek, f'{dil} {n} kayit: {bek} sayfa', f'{len(d)} sayfa, yazi {boy}')
            yaz(min(boy) >= 6.5, f'{dil} {n} kayit: yazi kuculmedi', min(boy))
            yaz(g.evaluate(BOS) == once and not g.evaluate('()=>!!window.__mcvSikGeri'), f'{dil} {n} kayit: form eski halinde')
            c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not hata else f'{hata} HATA'}"); sys.exit(1 if hata else 0)
