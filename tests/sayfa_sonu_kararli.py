# -*- coding: utf-8 -*-
"""Ayni CV her seferinde ayni yerden bolunmeli (28.12, mobilcv-veri #67).
Neden: pdf-mode'a gecerken 0,2-0,4 sn'lik CSS gecisleri surerken olculuyordu; bolme noktasi her seferinde degisebiliyordu.
Kontrol: (1) ilk olcum aninda formda calisan gecis yok, (2) art arda ve yeni sekmede uretilen PDF'ler ayni, (3) PDF'ten sonra gecisler geri geliyor.
Kullanim: python3 tests/sayfa_sonu_kararli.py http://localhost:8000/"""
import base64, copy, os, sys, time
import pymupdf
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
INIT = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
IZLE = """()=>{const f=document.getElementById('cv-form'),y=window.mcvYanFoto;window.__gecis=null;
 window.mcvYanFoto=function(x){if(window.__gecis===null&&x===f){void f.offsetHeight;window.__gecis=document.getAnimations().filter(a=>a.effect&&a.effect.target&&f.contains(a.effect.target)).length}return y.apply(this,arguments)}}"""
def kelimeler(g):
    p = pymupdf.open(stream=base64.b64decode(g.evaluate("generateCvPdf().then(d=>d.output('datauristring').split(',')[1])")), filetype='pdf')
    return [(s.number, round(w[0]), round(w[1]), w[4]) for s in p for w in s.get_text('words')]
HATA = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil, tpl, n in (('de', 'tpl-top', 3), ('de', 'tpl-resume', 3), ('tr', 'tpl-classic', 4), ('fr', 'tpl-classic', 4), ('tr', '', 4), ('ar', 'tpl-compact', 4)):
        ilk, f = None, []
        for sekme in range(3):
            g = b.new_page(viewport={'width': 1280, 'height': 1000}, locale='tr-TR'); g.add_init_script(INIT); g.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(.8)
            g.evaluate('v=>autoSaveManager.applyData(v)', copy.deepcopy(G.tam(dil, n))); g.evaluate('t=>applyCvTemplate(t)', tpl); time.sleep(.6)
            once = g.evaluate("getComputedStyle(document.querySelector('#cv-form .right-column')).transitionDuration"); g.evaluate(IZLE)
            for tekrar in range(2):
                k = kelimeler(g)
                if ilk is None: ilk = k
                elif k != ilk: f.append(f'sekme {sekme + 1} uretim {tekrar + 1} farkli')
            a = g.evaluate('window.__gecis')
            if a != 0: f.append(f'olcumde suren gecis {a}')
            if g.evaluate("getComputedStyle(document.querySelector('#cv-form .right-column')).transitionDuration") != once or g.evaluate("!!document.getElementById('mcv-gecissiz')"): f.append('gecisler geri gelmedi')
            g.close()
        print(f"| {'✅' if not f else '❌'} | {dil} {tpl or 'modern'} | {ilk[-1][0] + 1} sayfa | {f or ''} |", flush=True)
        if f: HATA.append((dil, tpl))
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})"); sys.exit(1 if HATA else 0)
