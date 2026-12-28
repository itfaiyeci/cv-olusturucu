# -*- coding: utf-8 -*-
"""Onizlemede 'son sayfa az dolu' notu (28.12.2026, kurucu karari): yazilanlar Modern'e tasinir, secim kullanicinin.
11 dilde: olculen sayfa sayisi = gercek PDF (5 sablon); not dogru cikiyor; deneme gecisi kaydedilmiyor; onizleme kopyasi degismiyor;
Modern'e gidip donunce veri ayni; kisa CV'de not yok; olcum surerken PDF istenirse PDF dogru sablonla uretiliyor.
Kullanim: python3 tests/son_sayfa_notu.py http://localhost:8000/"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
I = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
VERI = "()=>{const v=autoSaveManager.collectData();delete v.template;for(const k of Object.keys(v))if(/time|date|stamp|saved/i.test(k))delete v[k];return JSON.stringify(v)}"
NOT = '#mcv-son-sayfa'
HATA = []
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
            pg.wait_for_selector(NOT, timeout=15000); t = pg.inner_text(NOT)
            kontrol(f'{dil}: not cikti, sayfalar dogru', n['tpl-compact'] > n[''] and (dil == 'ar' or str(n['tpl-compact']) in t and str(n['']) in t) and '{' not in t and 'undefined' not in t, t.replace('\n', ' '))
            kontrol(f'{dil}: deneme gecisi iz birakmadi', pg.evaluate("()=>window.currentCvTemplate==='tpl-compact'&&__kayit.length===0&&document.getElementById('preview-content').innerText===__kopya&&!document.getElementById('cv-form').classList.contains('pdf-mode')&&!document.getElementById('mcv-gecissiz')") and pg.evaluate(VERI) == ilk, '')
            pg.click(NOT + ' button'); time.sleep(.2); pg.wait_for_selector(NOT, timeout=15000); m = pg.evaluate('window.currentCvTemplate'); mv = pg.evaluate(VERI)
            pg.click(NOT + ' button'); time.sleep(.2); pg.wait_for_selector(NOT, timeout=15000)
            kontrol(f'{dil}: Modern ve geri, veri ayni', m == '' and pg.evaluate('window.currentCvTemplate') == 'tpl-compact' and mv == ilk and pg.evaluate(VERI) == ilk, '')
            if dil in ('tr', 'ar', 'ja'):
                g = pg.evaluate("()=>{document.getElementById('close-preview').click();document.getElementById('preview-cv').click();return generateCvPdf().then(d=>[d.internal.getNumberOfPages(),window.currentCvTemplate])}")
                kontrol(f'{dil}: olcum surerken PDF', g == [n['tpl-compact'], 'tpl-compact'], g)
                pg.evaluate("()=>document.getElementById('close-preview').click()"); pg.evaluate('v=>autoSaveManager.applyData(v)', G.zorunlu(dil, True)); pg.evaluate("applyCvTemplate('tpl-compact')"); time.sleep(.4)
                pg.evaluate("document.getElementById('preview-cv').click()"); time.sleep(3)
                kontrol(f'{dil}: kisa CV, not yok', pg.locator(NOT).count() == 0, '')
        except Exception as e:
            kontrol(f'{dil}: calisti', False, str(e)[:200].replace('\n', ' '))
        kontrol(f'{dil}: sayfa hatasi yok', not err, err[:2])
        c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})")
sys.exit(1 if HATA else 0)
