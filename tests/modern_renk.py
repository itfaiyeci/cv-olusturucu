# -*- coding: utf-8 -*-
"""Renk temasi (27.12 kurucu karari): Modern'de yan sutun beyaz, secilen renk ad ve bolum basliklarinda; ekran = onizleme = PDF.
ABD ve Rirekisho tek renkli: renk dugmelerinin yaninda not cikar (11 dil), diger sablonlarda cikmaz.
Kullanim: python3 tests/modern_renk.py http://localhost:8000/"""
import base64, copy, os, sys, time
import pymupdf
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
RENK = {'': '1f6fa8', 'theme-mono': '1a1a1a', 'theme-emerald': '0e7c5f', 'theme-executive': '8a6118'}
INIT = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
OKU = """k=>{const h=c=>'#'+c.match(/\\d+/g).slice(0,3).map(x=>(+x).toString(16).padStart(2,'0')).join('');const f=document.querySelector(k);if(!f)return null;
 return [...f.querySelectorAll('.section-title,.name-item .personal-info-value')].filter(e=>e.getClientRects().length).map(e=>h(getComputedStyle(e).color))}"""
HATA = []
def sonuc(ad, f):
    print(f"| {'✅' if not f else '❌'} | {ad} | {f or ''} |", flush=True)
    if f: HATA.append(ad)
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'ar', 'ja'):
        metin = set()
        for tema, r in RENK.items():
            g = b.new_page(viewport={'width': 1280, 'height': 1000}, locale='tr-TR'); g.add_init_script(INIT); g.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1)
            v = copy.deepcopy(G.tam(dil, 2)); v['theme'] = tema; g.evaluate('v=>autoSaveManager.applyData(v)', v); g.evaluate("applyCvTemplate('')"); time.sleep(.6); f = []
            e = g.evaluate(OKU, '#cv-form')
            if not e or set(e) != {'#' + r}: f.append(f'ekran {set(e or [])}')
            g.evaluate("document.querySelector('#preview-cv').click()"); time.sleep(1.5); o = g.evaluate(OKU, '#preview-content')
            if not o or set(o) != {'#' + r}: f.append(f'onizleme {set(o or [])}')
            g.keyboard.press('Escape'); g.evaluate("document.querySelector('#preview-overlay')&&(document.querySelector('#preview-overlay').style.display='none')")
            p = pymupdf.open(stream=base64.b64decode(g.evaluate("generateCvPdf().then(d=>d.output('datauristring').split(',')[1])")), filetype='pdf'); g.close(); metin.add(''.join(s.get_text() for s in p))
            sp = [x for bl in p[0].get_text('dict')['blocks'] for l in bl.get('lines', []) for x in l['spans'] if x['text'].strip()]; adet = sum('%06x' % x['color'] == r for x in sp)
            ad = max(sp, key=lambda x: x['size'])
            if '%06x' % ad['color'] != r: f.append(f"PDF ad rengi {ad['color']:06x}")
            if adet < 6: f.append(f'PDF renkli parca {adet}')
            px = p[0].get_pixmap(dpi=40); x = 6 if dil != 'ar' else px.width - 7
            if px.pixel(x, px.height - 12) != (255, 255, 255): f.append(f'yan sutun beyaz degil {px.pixel(x, px.height - 12)}')
            sonuc(f"{dil} {tema or 'mavi'}", f)
        sonuc(f'{dil} metin dort renkte ayni', [] if len(metin) == 1 else ['metin degisiyor'])
    for dil in ('tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'zh', 'ja'):
        g = b.new_page(viewport={'width': 390, 'height': 844}, locale='tr-TR'); g.add_init_script(INIT); g.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1); f = []
        for t in ('', 'tpl-classic', 'tpl-top', 'tpl-compact', 'tpl-resume', 'tpl-rirekisho'):
            g.evaluate('t=>applyCvTemplate(t)', t); var = g.evaluate("()=>{const e=document.getElementById('theme-note');return !!e&&!e.hidden&&e.getClientRects().length>0&&e.textContent.length>10&&e.scrollWidth<=e.clientWidth+1}")
            if var != (t in ('tpl-resume', 'tpl-rirekisho')): f.append(t or 'modern')
        g.close(); sonuc(f'{dil} tek renk notu', f)
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})"); sys.exit(1 if HATA else 0)
