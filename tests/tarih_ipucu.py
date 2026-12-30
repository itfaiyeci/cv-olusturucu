# -*- coding: utf-8 -*-
"""MCV_TARIH_IPUCU (30.12, mobilcv-veri #73): telefonda tarih alanina dokununca "ay da yazilabilir" ipucu gorunmeli; bilgisayarda (fare) eski balon kalmali.
Kullanim: python3 tests/tarih_ipucu.py http://localhost:8000/     (goruntu: MCV_GORUNTU=/klasor)"""
import os, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium'); G = os.environ.get('MCV_GORUNTU'); HATA = []
SEC = {'is': '#experience-container .experience-duration', 'egitim': '#education-container .education-date', 'proje': '#projects-container .project-date', 'kurs': '#courses-container .course-date'}
AY = ('04/2019', '2019/04', '04/2022', '2022/04', '2014/04', '2024/03', '2021/06')
KUTU = "(()=>{const b=document.querySelector('.mcv-help-tarih');if(!b)return null;const r=b.getBoundingClientRect(),s=b.querySelector('span');return {t:s?s.textContent:b.textContent,x:r.left,r:r.right,y:r.top,b:r.bottom,w:innerWidth,h:innerHeight,n:document.querySelectorAll('.mcv-help').length,balon:getComputedStyle(document.getElementById('hint-bubble')).display}})()"
def kontrol(ad, k, ay=''):
    print(f"| {'✅' if k else '❌'} | {ad} | {ay} |", flush=True)
    if not k: HATA.append(ad)
def ac(b, dil, tel=True):
    o = dict(viewport={'width': 390, 'height': 740}, has_touch=True, device_scale_factor=2) if tel else dict(viewport={'width': 1280, 'height': 900})
    if tel and MOTOR != 'firefox': o['is_mobile'] = True
    c = b.new_context(locale=dil, **o)
    c.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
    p = c.new_page(); p.h = []; p.on('pageerror', lambda x: p.h.append(str(x))); p.on('dialog', lambda d: d.accept())
    p.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.2); return c, p
def bitir(p, dil): kontrol(f'{dil} js hatasi yok', not p.h, p.h[:2])
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'zh', 'ja'):
        c, p = ac(b, dil)
        for ad, s in SEC.items():
            e = p.locator(s).first; e.scroll_into_view_if_needed(); e.tap(); time.sleep(.6); k = p.evaluate(KUTU)
            r = e.bounding_box()
            kontrol(f'telefon {dil} {ad} aralik bolunmez/tasmaz', p.evaluate("(()=>{const k=document.querySelector('.mcv-help-tarih span').getBoundingClientRect(),a=[...document.querySelectorAll('.mcv-help-tarih bdi')];return a.length>0&&a.every(x=>{const r=x.getBoundingClientRect();return r.height<24&&r.left>=k.left-1&&r.right<=k.right+1})})()"))
            kontrol(f'telefon {dil} {ad} ipucu', bool(k) and any(a in k['t'] for a in AY) and k['t'].replace('\u00a0', ' ') == e.get_attribute('data-hint') and k['n'] == 1 and k['balon'] == 'none' and k['x'] >= 0 and k['r'] <= k['w'] + 1 and k['y'] >= r['y'] + r['height'] - 2 and k['b'] <= k['h'] + 1, k)
            if G: p.screenshot(path=f'{G}/ti_{dil}_{ad}.png')
        bitir(p, dil)
        if dil == 'tr':
            e = p.locator(SEC['is']).first; e.scroll_into_view_if_needed(); e.tap(); time.sleep(.4)
            for ch in '042019102022': p.keyboard.insert_text(ch)
            kontrol('yazarken deger dogru, ipucu acik', e.text_content() == '04/2019 - 10/2022' and bool(p.evaluate(KUTU)), e.text_content())
            n = p.locator('.experience-item').count(); p.locator('#add-experience-btn').tap(); time.sleep(.8)
            kontrol('ipucu acikken Deneyim Ekle calisir', p.locator('.experience-item').count() == n + 1, n)
            e.scroll_into_view_if_needed(); e.tap(); time.sleep(.4); p.locator('.experience-item .item-title').first.tap(); time.sleep(.4)
            kontrol('alandan cikinca kapanir', not p.evaluate(KUTU))
            e.tap(); time.sleep(.4); p.locator('.mcv-help-tarih .mcv-help-x').tap(); time.sleep(.3); kontrol('x kapatir', not p.evaluate(KUTU))
            e.tap(); time.sleep(.4); kontrol('yeniden dokununca gelir', bool(p.evaluate(KUTU)))
            p.locator('.mcv-help-tarih .mcv-help-x').tap(); time.sleep(.3); kontrol('ikinci kapatma: kucuk ac dugmesi', p.locator('.mcv-help-tarih .mcv-help-ac').count() == 1)
            p.locator('.mcv-help-tarih .mcv-help-ac').tap(); time.sleep(.3); kontrol('ac dugmesi geri acar', p.locator('.mcv-help-tarih span').count() == 1)
            p.locator('#sticky-preview-btn').tap(); time.sleep(2)
            kontrol('on izlemede ipucu yok', p.evaluate("[...document.querySelectorAll('#preview-overlay .mcv-help')].filter(x=>x.offsetHeight).length") == 0 and p.locator('#preview-overlay').is_visible())
        c.close()
    c, p = ac(b, 'tr', False); e = p.locator(SEC['is']).first; e.scroll_into_view_if_needed(); time.sleep(.3); e.click(); time.sleep(1)
    kontrol('bilgisayar: balon var, kutu yok', p.evaluate("getComputedStyle(document.getElementById('hint-bubble')).display") == 'block' and not p.evaluate(KUTU)); bitir(p, 'pc')
    b.close()
print('SONUC:', 'GECTI' if not HATA else f'KALDI {len(HATA)}: {HATA}'); sys.exit(1 if HATA else 0)
