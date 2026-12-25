# -*- coding: utf-8 -*-
"""Modern (resimli PDF): sayfa sonunda yalniz kalan bolum basligi yok (25.12, mobilcv-veri #52/#57).
Modern'de PDF metni konumlu degil; #54'ten beri gorunmez katman her satiri goruntudeki sayfaya yaziyor.
Bu yuzden katmandan olculur: son sayfa haric her sayfada, sag sutunun SON satiri (kelimelerinin hepsi kenar cubugunda olan satirlar atlanir)
bir bolum basligi olmamali. 11 dil x kayit sayisi 1..5 (farkli sayfa bolunmeleri).
Kullanim: python3 tests/modern_sayfa_sonu.py http://localhost:8000/"""
import os, sys, time, base64, re, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
DILLER = (os.environ.get('MCV_DILLER') or 'tr,en,de,fr,es,it,pt,ru,ar,zh,ja').split(',')
HATA = []; cok = 0
N = lambda s: re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', s)).strip().lower()
def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in DILLER:
        ctx = b.new_context(viewport={'width': 1280, 'height': 900})
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
        pg = ctx.new_page(); pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.3)
        for n in range(1, 6):
            v = G.tam(dil, n); v['template'] = ''
            pg.evaluate('v=>autoSaveManager.applyData(v)', v); time.sleep(0.4); pg.evaluate("()=>window.applyCvTemplate('')"); time.sleep(0.5)
            bas = pg.evaluate("()=>[...document.querySelectorAll('.right-column .section-title')].filter(e=>e.offsetParent&&(e.innerText||'').trim()).map(e=>e.innerText.trim())")
            yan = pg.evaluate("()=>{const l=document.querySelector('.left-column'); return l? l.innerText.split('\\n').map(s=>s.trim()).filter(Boolean):[]}")
            doc = pymupdf.open(stream=base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
            B = set(N(x) for x in bas); YT = set(w for x in yan for w in re.findall(r'\w+', N(x)))
            yanda = lambda l: all(w in YT for w in re.findall(r'\w+', l))
            for i in range(len(doc) - 1):
                satir = [N(l) for l in doc[i].get_text().splitlines() if l.strip()]
                ana = [l for l in satir if l in B or not yanda(l)]
                son = ana[-1] if ana else ''
                if len(doc) > 1: cok += 1
                kontrol(f'{dil} n={n} s{i+1}/{len(doc)}: son satir baslik degil', son not in B, f'son="{son[:40]}"')
        ctx.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} (cok sayfali kontrol: {cok})")
sys.exit(1 if HATA else 0)
