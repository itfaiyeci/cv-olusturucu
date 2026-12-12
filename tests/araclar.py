# -*- coding: utf-8 -*-
"""Mesleğe göre CV (11 dil), 5 CV sınırı, cihazda yer dolması (kayıt uyarısı). Kullanım: python3 tests/araclar.py http://localhost:8000/"""
import json, os, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
KOK = sys.argv[2] if len(sys.argv) > 2 else '.'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
def sonuc(ad, fark):
    print(f"| {'✅' if not fark else '❌'} | {ad} | {fark[:6] if fark else ''} |")
    if fark: HATA.append(ad)
V = {"personalInfo": {"fullname": "Ayse Yilmaz", "profession": "Uzman", "phone": "5321234567", "email": "ayse@example.com"},
     "experience": [{"title": "Uzman", "company": "Firma A", "duration": "2019-2023", "description": "Is."}], "skills": ["Excel"]}
C = '() => autoSaveManager.collectData()'
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    def yeni(sayfa):
        ctx = b.new_context(); pg = ctx.new_page(); hata = []
        pg.on('dialog', lambda d: d.accept()); pg.on('pageerror', lambda e: hata.append(str(e)[:120]))
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}")
        pg.goto(BASE + sayfa); time.sleep(1.8); return ctx, pg, hata
    # 1) Meslege gore CV: dolu CV varken yeni taslak acilir, eski CV CV'lerim'de korunur
    for dil in ('tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'ja', 'zh'):
        sayfa = '' if dil == 'tr' else dil + '/'
        meslek = json.load(open(os.path.join(KOK, 'oneri', dil + '.json'), encoding='utf-8'))[0]
        ctx, pg, hata = yeni(sayfa)
        pg.evaluate('d => autoSaveManager.applyData(d)', V); time.sleep(2); pg.evaluate('() => autoSaveManager.saveAllData()'); once = pg.evaluate(C)
        pg.click('#mcv-ilan-btn'); time.sleep(0.5); pg.fill('#mcv-ilan-metin', meslek['n']); pg.click('#mcv-ilan-calistir'); time.sleep(2)
        f = []
        if not pg.locator('.mcv-meslek-basla').count(): f.append('taslak dugmesi yok: ' + pg.inner_text('#mcv-ilan-sonuc')[:80])
        else:
            with pg.expect_navigation(): pg.click('.mcv-meslek-basla')
            time.sleep(2.5); d = pg.evaluate(C)
            if not (d.get('personalInfo', {}).get('profession') or '').strip(): f.append('taslakta meslek bos')
            if pg.evaluate("() => document.getElementById('language-select').value") != dil: f.append('dil degisti')
            n = pg.evaluate("() => (JSON.parse(localStorage.getItem('mobilcv_surumler')||'{}').liste||[]).length")
            if n != 2: f.append(f'CV sayisi {n}')
            eski = pg.evaluate("() => { const o=JSON.parse(localStorage.getItem('mobilcv_surumler')); return o.liste.filter(e=>e.id!==o.aktif)[0].veri }")
            if (eski or {}).get('personalInfo', {}).get('fullname') != 'Ayse Yilmaz': f.append('eski CV kayboldu')
        sonuc(f'meslek {dil}: {meslek["n"]}', f + hata); ctx.close()
    # 2) 5 CV siniri
    ctx, pg, hata = yeni('en/')
    pg.evaluate('d => autoSaveManager.applyData(d)', V); time.sleep(2)
    pg.click('#mcv-cvlerim-btn'); time.sleep(0.5)
    for i in range(5): pg.click('#mcv-kopyala'); time.sleep(0.6)
    n = pg.locator('.mcv-cv-satir').count(); msg = pg.locator('#mcv-cvlerim .mcv-hata').inner_text() if pg.locator('#mcv-cvlerim .mcv-hata').is_visible() else ''
    sonuc('5 CV siniri', ([] if n == 5 else [f'{n} CV']) + ([] if msg else ['sinir mesaji yok']) + hata); ctx.close()
    # 3) Cihazda yer doldu: kopya alinamaz, mesaj gosterilir, mevcut CV bozulmaz
    ctx, pg, hata = yeni('en/')
    pg.evaluate('d => autoSaveManager.applyData(d)', V); time.sleep(2); pg.evaluate('() => autoSaveManager.saveAllData()'); once = pg.evaluate(C)
    pg.evaluate("() => { const s='x'.repeat(256*1024); let i=0; try { while (i < 100) { localStorage.setItem('__dolu'+i, s); i++; } } catch(e) {} let k=65536, j=0; while (k >= 8 && j < 2000) { try { localStorage.setItem('__dolu_k'+(j++), 'x'.repeat(k)); } catch(e) { k = k/2; } } }")
    pg.click('#mcv-cvlerim-btn'); time.sleep(0.5); pg.click('#mcv-kopyala'); time.sleep(0.8)
    msg = pg.locator('#mcv-cvlerim .mcv-hata').inner_text() if pg.locator('#mcv-cvlerim .mcv-hata').is_visible() else ''
    pg.keyboard.press('Escape'); time.sleep(0.3)
    pg.evaluate("() => { const e=document.querySelector('#cv-form .experience-company'); e.focus(); e.textContent='Firma Yeni ' + 'y'.repeat(4000); e.dispatchEvent(new Event('input',{bubbles:true})); e.blur(); }"); time.sleep(2)
    kayit = pg.evaluate("() => JSON.parse(localStorage.getItem('mobilcv_data')||'{}')")
    uyari = pg.evaluate("() => [...document.querySelectorAll('.mcv-toast, .save-indicator, [role=alert]')].map(e=>e.textContent.trim()).filter(Boolean).join(' | ')")
    kayit_uyari = pg.locator('.mcv-kayit-uyari').count() > 0 and pg.locator('.mcv-kayit-uyari').first.is_visible()
    pg.evaluate("() => Object.keys(localStorage).filter(k=>k.startsWith('__dolu')).forEach(k=>localStorage.removeItem(k))")
    pg.evaluate("() => { const e=document.querySelector('#cv-form .experience-company'); e.focus(); e.textContent='Firma Son'; e.dispatchEvent(new Event('input',{bubbles:true})); e.blur(); }"); time.sleep(2)
    kayit2 = pg.evaluate("() => JSON.parse(localStorage.getItem('mobilcv_data')||'{}')")
    uyari_kalkti = pg.locator('.mcv-kayit-uyari').count() == 0
    # Not: duzenleme 4000 harf buyutulur; yalniz birkac harflik degisiklikte kalan bos yere sigabiliyordu (test kararsizdi)
    f = ([] if msg else ['yer doldu mesaji yok']) + ([] if (kayit.get('personalInfo') or {}).get('fullname') == 'Ayse Yilmaz' else ['mevcut kayit bozuldu'])
    f += ([] if kayit_uyari else ['kaydedilemedi uyarisi yok (12.12: degisiklik sessizce kayboluyordu)'])
    f += ([] if (kayit2.get('experience') or [{}])[0].get('company') == 'Firma Son' else ['yer acilinca kayit devam etmedi']) + ([] if uyari_kalkti else ['uyari kalkmadi'])
    sonuc('cihazda yer doldu', f + hata); ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
