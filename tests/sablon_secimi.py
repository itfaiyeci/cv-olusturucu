# -*- coding: utf-8 -*-
"""Onizlemede sablon secimi (28.12.2026, kurucu karari): Standart, Klasik, Modern (ve acilan sablon) sayfa sayisiyla sunulur.
11 dilde: yazan sayfa sayisi = gercek PDF; sonraki sayfaya gecen bolumler PDF'te gercekten 2. sayfadan sonra; deneme gecisi kaydedilmiyor,
onizleme kopyasi degismiyor; butun sablonlari gezip donunce veri ayni; hesap surerken basilan dugme ve istenen PDF dogru sablonda.
Kullanim: python3 tests/sablon_secimi.py http://localhost:8000/"""
import base64, os, re, sys, time, unicodedata
import pymupdf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
I = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
VERI = "()=>{const v=autoSaveManager.collectData();delete v.template;for(const k of Object.keys(v))if(/time|date|stamp|saved/i.test(k))delete v[k];return JSON.stringify(v)}"
NOT = '#mcv-sablon-sec'
DOLU = "()=>{const e=document.querySelector('#mcv-sablon-sec');return !!e&&[...e.querySelectorAll('button span')].every(x=>x.textContent)&&!window.__mcvOlcIs}"
OKU = "()=>{const e=document.querySelector('#mcv-sablon-sec');return {d:[...e.querySelectorAll('button')].map(b=>[b.dataset.tpl,b.querySelector('span').textContent,b.getAttribute('aria-pressed')]),b:e.querySelector('[role=status]').textContent,odak:(document.activeElement||{}).dataset?document.activeElement.dataset.tpl:null}}"
HATA = []
N = lambda s: re.sub(r'\W', '', unicodedata.normalize('NFKC', s)).lower()
def kontrol(ad, ok, ek=''):
    print(f"| {'✅' if ok else '❌'} | {ad} | {ek} |", flush=True)
    if not ok: HATA.append(ad)
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'zh', 'ja'):
        c = b.new_context(viewport={'width': 1280, 'height': 900}, locale='tr-TR'); c.add_init_script(I); pg = c.new_page()
        err = []; pg.on('pageerror', lambda e: err.append(str(e)[:120]))
        try:
            pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.2)
            pg.evaluate('v=>autoSaveManager.applyData(v)', G.tam(dil, 2)); time.sleep(.4)
            fark, n = [], {}
            for s in ('', 'tpl-classic', 'tpl-top', 'tpl-compact', 'tpl-resume'):
                pg.evaluate('s=>applyCvTemplate(s)', s); time.sleep(.3)
                o = pg.evaluate('()=>generateCvPdf(false,true)'); g = pg.evaluate('()=>generateCvPdf().then(d=>d.internal.getNumberOfPages())')
                n[s] = g
                if o['sayfa'] != g: fark.append((s, o['sayfa'], g))
            kontrol(f'{dil}: olculen sayfa = PDF', not fark, f'{list(n.values())} {fark}')
            pg.evaluate("applyCvTemplate('tpl-compact')"); time.sleep(.6); ilk = pg.evaluate(VERI)
            pg.evaluate("()=>{window.__kayit=[];const e=autoSaveManager.debouncedSave;autoSaveManager.debouncedSave=function(){__kayit.push(window.currentCvTemplate);return e.apply(this,arguments)};document.getElementById('preview-cv').click();window.__kopya=document.getElementById('preview-content').innerText}")
            pg.wait_for_function(DOLU, timeout=20000); o = pg.evaluate(OKU); d = {x[0]: x[1] for x in o['d']}
            say = lambda s, m: (n[s] == 1 and m == 'صفحة واحدة') or (n[s] == 2 and m == 'صفحتان') or str(n[s]) in m
            kontrol(f'{dil}: secenekler ve sayfa sayilari', set(d) == {'tpl-compact', 'tpl-top', 'tpl-classic', ''} and all(say(s, m) for s, m in d.items()) and [x[0] for x in o['d'] if x[2] == 'true'] == ['tpl-compact'], d)
            kontrol(f'{dil}: deneme gecisi iz birakmadi', pg.evaluate("()=>window.currentCvTemplate==='tpl-compact'&&__kayit.length===0&&document.getElementById('preview-content').innerText===__kopya&&!document.getElementById('cv-form').classList.contains('pdf-mode')&&!document.getElementById('mcv-gecissiz')") and pg.evaluate(VERI) == ilk, '')
            kotu = []
            for s in ('tpl-top', 'tpl-classic', '', 'tpl-compact'):
                pg.click(f'{NOT} button[data-tpl="{s}"]'); time.sleep(.1); pg.wait_for_function(DOLU, timeout=20000); o = pg.evaluate(OKU)
                if pg.evaluate('window.currentCvTemplate') != s or pg.evaluate(VERI) != ilk or len(o['d']) != 4 or o['odak'] != s or '{' in o['b']: kotu.append((s, o))
                if n[s] > 1: # yazan bolumler gercekten sonraki sayfada
                    p = pymupdf.open(stream=base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
                    son = N(''.join(p[k].get_text() for k in range(1, len(p)))); ad = [a for a in re.split('[:：]', o['b'], maxsplit=1)[1].strip(' .。').replace('、', ',').replace('،', ',').split(',') if a.strip()]
                    if not ad or (dil != 'ar' and any(N(a) not in son for a in ad)): kotu.append((s, ad))
            kontrol(f'{dil}: sablonlar gezildi, veri ayni, gecen bolumler dogru', not kotu, kotu or o['b'])
            if dil in ('tr', 'ar', 'ja'):
                g = pg.evaluate("()=>{document.getElementById('close-preview').click();document.getElementById('preview-cv').click();return generateCvPdf().then(d=>[d.internal.getNumberOfPages(),window.currentCvTemplate])}")
                kontrol(f'{dil}: hesap surerken PDF', g == [n['tpl-compact'], 'tpl-compact'], g)
                for bekle in (0, .03, .08, .15): # hesap surerken baska sablona bas
                    pg.evaluate("()=>{document.getElementById('close-preview').click();applyCvTemplate('tpl-compact');document.getElementById('preview-cv').click()}"); time.sleep(bekle)
                    pg.evaluate("()=>document.querySelector('#mcv-sablon-sec button[data-tpl=\"tpl-top\"]').click()"); time.sleep(.3); pg.wait_for_function(DOLU, timeout=20000)
                    if pg.evaluate('window.currentCvTemplate') != 'tpl-top' or pg.evaluate(VERI) != ilk: kotu.append(bekle)
                kontrol(f'{dil}: hesap surerken secim', not kotu, kotu)
        except Exception as e:
            kontrol(f'{dil}: calisti', False, str(e)[:200].replace('\n', ' '))
        kontrol(f'{dil}: sayfa hatasi yok', not err, err[:2])
        c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})")
sys.exit(1 if HATA else 0)
