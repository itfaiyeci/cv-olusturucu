# -*- coding: utf-8 -*-
"""Yardimci kutular acik kalmiyor (28.12.2026, kurucu telefonda bildirdi).
1) Kayitli CV acilinca sosyal medya onerisi kendiliginden acilmaz; alana yazilinca acilir, cikinca kapanir.
2) Hakkimda aciklamasi alana dokununca acilir; alandan cikinca, kutuya dokunup cikinca ve klavye kapaninca kapanir. Yetenek onerileri klavye kapaninca acik kalir.
Kullanim: python3 tests/yardim_kapanma.py http://localhost:8000/"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
GOR = "s=>[...document.querySelectorAll(s)].filter(e=>e.offsetHeight>0&&getComputedStyle(e).display!=='none').length"
HATA = []
def kontrol(ad, ok, ek=''):
    print(f"| {'✅' if ok else '❌'} | {ad} | {ek} |", flush=True)
    if not ok: HATA.append(ad)
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'en', 'ar'):
        v = G.tam(dil, 2); v['template'] = ''; v['socialMedia'] = v.get('socialMedia') or {}
        c = b.new_context(viewport={'width': 390, 'height': 800}, has_touch=True, locale='tr-TR')
        c.add_init_script("['popupShown','mcvKarsilama1','mcvSablonGocu'].forEach(k=>localStorage.setItem(k,'true'));localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1');if(!localStorage.getItem('mobilcv_data'))localStorage.setItem('mobilcv_data',JSON.stringify(%s))" % json.dumps(v))
        pg = c.new_page(); pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.8)
        g = lambda s: pg.evaluate(GOR, s); odak = lambda s: (pg.evaluate("s=>document.querySelector(s).focus({preventScroll:true})", s), time.sleep(.4)); cik = lambda: (pg.evaluate("document.activeElement.blur()"), time.sleep(.5))
        klavye = lambda: (pg.set_viewport_size({'width': 390, 'height': 480}), time.sleep(.4), pg.set_viewport_size({'width': 390, 'height': 800}), time.sleep(.4))
        dolu = pg.evaluate("()=>[...document.querySelectorAll('.social-media-value')].some(e=>/example|ornek/.test(e.textContent))")
        kontrol(f'{dil}: acilista oneri kapali', dolu and g('.social-suggest') == 0, f"dolu {dolu}, acik {g('.social-suggest')}")
        sos = '.social-media-value[data-type="github"]'
        pg.evaluate("s=>{const e=document.querySelector(s);e.focus({preventScroll:true});e.textContent='example-kisi';e.classList.remove('empty-field');e.dispatchEvent(new Event('input',{bubbles:true}))}", sos); time.sleep(.3); acik = g('.social-suggest'); cik()
        kontrol(f'{dil}: yazinca oneri acilir, cikinca kapanir', acik == 1 and g('.social-suggest') == 0, f"{acik} > {g('.social-suggest')}")
        li = '.social-media-value[data-type="linkedin"]'; odak(li); x = g('.social-suggest'); cik()
        kontrol(f'{dil}: yazili adresin aynisi onerilmez', x == 0, x)
        pg.evaluate("()=>{const e=document.getElementById('email-input');e.focus();e.textContent='ayse';e.classList.remove('empty-field');e.dispatchEvent(new Event('input',{bubbles:true}))}"); time.sleep(.3); x = g('.email-suggestions'); cik()
        kontrol(f'{dil}: e-posta onerisi cikinca kapanir', x == 1 and g('.email-suggestions') == 0, x)
        for ad, s in (('meslek', '.title-item .personal-info-value'), ('is tanimi', '.experience-item .item-description')):
            odak('#cv-form ' + s); x = g('.mcv-help'); cik(); kontrol(f'{dil}: {ad} yardimi cikinca kapanir', x == 1 and g('.mcv-help') == 0, x)
        odak('#about-text'); a = g('.mcv-help'); cik(); kontrol(f'{dil}: aciklama cikinca kapanir', a == 1 and g('.mcv-help') == 0, '')
        odak('#about-text'); a = g('.mcv-help'); klavye(); kontrol(f'{dil}: klavye kapaninca kapanir', a == 1 and g('.mcv-help') == 0, f"{a} > {g('.mcv-help')}")
        odak('#email-input'); odak('#about-text'); pg.evaluate("document.querySelector('.mcv-help span').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))"); cik(); time.sleep(2.6)
        kontrol(f'{dil}: kutuya dokunup cikinca kapanir', g('.mcv-help') == 0, g('.mcv-help'))
        if dil != 'ar':
            odak('.skill-item'); time.sleep(1.5); on = g('.mcv-help .mcv-oneri'); klavye(); kontrol(f'{dil}: yetenek onerileri klavye kapaninca kalir', on == 1 and g('.mcv-help .mcv-oneri') == 1, f"{on} > {g('.mcv-help .mcv-oneri')}")
        c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})")
sys.exit(1 if HATA else 0)
