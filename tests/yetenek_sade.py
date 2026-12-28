# -*- coding: utf-8 -*-
"""Yeteneklerde gri kutu yok (28.12.2026, kurucu karari): butun sablonlar; duzenleme, onizleme ve PDF.
Ayrica: yetenekler PDF metninde birbirine yapismiyor, bos yetenek alani dokunulabilir genislikte.
Kullanim: python3 tests/yetenek_sade.py http://localhost:8000/"""
import base64, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
I = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
YET = ['SolidWorks', 'AutoCAD', 'Excel', 'Photoshop', 'Figma']
KUTU = """k=>{const seffaf=c=>c==='transparent'||/, 0\\)$/.test(c);return [...document.querySelectorAll(k+' .skill-item')].filter(e=>e.offsetHeight>0&&e.textContent.trim()).filter(e=>{const c=getComputedStyle(e);return !seffaf(c.backgroundColor)||(parseFloat(c.borderTopWidth)>0&&!seffaf(c.borderTopColor))}).length}"""
hata = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'ar', 'ja'):
        for s in ('', 'tpl-classic', 'tpl-top', 'tpl-compact', 'tpl-resume'):
            c = b.new_context(viewport={'width': 1280, 'height': 900}, locale='tr-TR'); c.add_init_script(I); pg = c.new_page()
            pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1)
            v = G.tam(dil, 2); v['skills'] = YET; v['template'] = s
            pg.evaluate('v=>autoSaveManager.applyData(v)', v); pg.evaluate('s=>applyCvTemplate(s)', s); time.sleep(.6)
            duz = pg.evaluate(KUTU, '#cv-form')
            d = pymupdf.open(stream=base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
            kutu, metin = 0, ''.join(p.get_text() for p in d)
            for p in d:
                sek = [x for x in p.get_drawings() if x['rect'].width < 200 and x['rect'].height < 40 and (x.get('fill') not in (None, (1, 1, 1)) or x.get('color'))]
                kutu += sum(x['rect'].contains(r) for y in YET for r in p.search_for(y) for x in sek)
            yapisik = [a + z for a in YET for z in YET if a + z in metin]
            pg.evaluate("document.getElementById('preview-cv').click()"); time.sleep(.4); on = pg.evaluate(KUTU, '#preview-content'); pg.evaluate("document.getElementById('close-preview').click()"); time.sleep(1)
            pg.evaluate("()=>{const e=document.querySelector('#cv-form #skills-container .skill-item');e.textContent='';e.classList.remove('hidden-in-pdf')}"); time.sleep(.5)
            en = pg.evaluate("()=>document.querySelector('#cv-form #skills-container .skill-item').getBoundingClientRect().width")
            ok = not (duz or kutu or on or yapisik) and all(y in metin for y in YET) and en >= 48
            print(f"| {'✅' if ok else '❌'} | {dil} {s or 'modern'} | duzenleme {duz}, onizleme {on}, PDF {kutu}, yapisik {yapisik}, bos alan {en:.0f} px |", flush=True)
            if not ok: hata.append(f'{dil} {s}')
            c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not hata else f'{len(hata)} HATA'} ({MOTOR})")
sys.exit(1 if hata else 0)
