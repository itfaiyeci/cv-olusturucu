# -*- coding: utf-8 -*-
"""Dil secimi = dil sayfasi (12.12 kurucu karari "a"): dil degisince o dilin sayfasina gidilir, veri kaybolmaz.
Kullanim: python3 tests/dil_sayfasi.py http://localhost:8000/   (alt klasorde de calisir: http://localhost:8000/test/)"""
import json, os, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
def sonuc(ad, fark):
    print(f"| {'✅' if not fark else '❌'} | {ad} | {fark[:6] if fark else ''} |")
    if fark: HATA.append(ad)
def kars(a, b, yol='', f=None, atla=('timestamp', 'language'), alt=False):
    f = [] if f is None else f
    if isinstance(a, dict):
        for k in (set(a) if alt else set(a) | set(b or {})):
            if k in atla: continue
            kars(a.get(k), (b or {}).get(k), yol + '.' + k, f, atla, alt)
    elif isinstance(a, list):
        bb = b or []
        if len(a) != len(bb): f.append(f'{yol}: {len(a)}->{len(bb)}'); return f
        for j, (x, y) in enumerate(zip(a, bb)): kars(x, y, f'{yol}[{j}]', f, atla, alt)
    elif a != b and not (yol.endswith('phone') and str(a).replace(' ', '').replace('-', '') == str(b).replace(' ', '').replace('-', '')):  # telefon bicimi dile gore
        f.append(f'{yol}: {str(a)[:25]!r} -> {str(b)[:25]!r}')
    return f
V = {"personalInfo": {"fullname": "Ayse Yilmaz", "profession": "Uzman", "phone": "5321234567", "email": "ayse@example.com"},
     "about": "Ozet.", "experience": [{"title": "Uzman", "company": "Firma A", "duration": "2019-2023", "description": "Is."}],
     "education": [{"institution": "Universite", "date": "2014-2018"}], "skills": ["Excel", "Word"],
     "references": [{"name": "Ref", "position": "Mudur", "phone": "5559876543"}], "languages": [{"name": "Ingilizce", "level": "B2"}]}
C = '() => autoSaveManager.collectData()'
DIL = "() => [document.getElementById('language-select').value, window.MOBILCV_PAGE_LANG || 'tr', document.querySelector('#cv-form .experience-section .section-title, #cv-form .section-title')?.textContent.trim()]"
def yol(u): return u.replace(BASE, '/')
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    def yeni(sayfa, ham=None):
        ctx = b.new_context(accept_downloads=True); pg = ctx.new_page(); pg.on('dialog', lambda d: d.accept())
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}")
        if ham: ctx.add_init_script(ham)
        pg.goto(BASE + sayfa); time.sleep(1.8); return ctx, pg
    def doldur(pg):
        pg.evaluate('d => autoSaveManager.applyData(d)', V); time.sleep(2); pg.evaluate('() => autoSaveManager.saveAllData()'); return pg.evaluate(C)
    # 1) Dil sayfasinda dil secimi
    for kaynak, hedef in (('en/', 'de'), ('', 'ja'), ('de/', 'tr'), ('ar/', 'en')):
        ctx, pg = yeni(kaynak); once = doldur(pg)
        with pg.expect_navigation(): pg.select_option('#language-select', hedef)
        time.sleep(2.5); d1 = pg.evaluate(DIL); sonra = pg.evaluate(C)
        beklenen = '/' if hedef == 'tr' else f'/{hedef}/'
        f = kars(once, sonra) + ([f'adres {yol(pg.url)}'] if yol(pg.url) != beklenen else []) + ([f'dil {d1}'] if d1[0] != hedef or d1[1] != hedef else [])
        pg.reload(); time.sleep(2.5); d2 = pg.evaluate(DIL)
        f += ([f'yenileme dil {d2}'] if d2[0] != hedef else []) + kars(once, pg.evaluate(C))
        sonuc(f'{kaynak or "tr"} -> {hedef}', f); ctx.close()
    # 2) CV'lerim: baska dilde kopya, sonra ilk CV'yi ac
    ctx, pg = yeni('en/'); once = doldur(pg)
    pg.click('#mcv-cvlerim-btn'); time.sleep(0.5); pg.select_option('#mcv-dil-kopya-sec', 'fr')
    with pg.expect_navigation(): pg.click('#mcv-dil-kopya-btn')
    time.sleep(2.5); f = kars(once, pg.evaluate(C)) + ([f'adres {yol(pg.url)}'] if yol(pg.url) != '/fr/' else [])
    f += [] if pg.locator('.mcv-toast').count() else ['bildirim yok']
    pg.click('#mcv-cvlerim-btn'); time.sleep(0.5); n = pg.locator('.mcv-cv-satir').count(); f += [] if n == 2 else [f'{n} CV']
    with pg.expect_navigation(): pg.locator('.mcv-cv-satir:not(.aktif) .mcv-ac').first.click()
    time.sleep(2.5); f += kars(once, pg.evaluate(C)) + ([f'ilk CV adresi {yol(pg.url)}'] if yol(pg.url) != '/en/' else []) + ([f'ilk CV dili {pg.evaluate(DIL)}'] if pg.evaluate(DIL)[0] != 'en' else [])
    sonuc("CV'lerim baska dilde kopya + ilk CV'ye donus", f); ctx.close()
    # 3) Yedek: /de/ yedegi /en/ sayfasinda ice aktarilir -> /de/
    ctx, pg = yeni('de/'); once = doldur(pg)
    with pg.expect_download() as dl: pg.evaluate('() => autoSaveManager.exportToFile()')
    yedek = '/tmp/dil_sayfasi_yedek.json'; dl.value.save_as(yedek); ctx.close()
    ctx, pg = yeni('en/')
    with pg.expect_navigation(): pg.set_input_files('input[type=file][accept*=json]', yedek)
    time.sleep(2.5); sonuc('yedek (de) /en/ sayfasinda ice aktarma', kars(once, pg.evaluate(C)) + ([f'adres {yol(pg.url)}'] if yol(pg.url) != '/de/' else [])); ctx.close()
    # 4) Eski kayit: kok sayfada Ingilizce secilmis CV -> /en/
    eski = json.dumps(dict(V, language='en'))
    ctx, pg = yeni('', "if(!sessionStorage.getItem('x')){sessionStorage.setItem('x','1');localStorage.setItem('mobilcv_data', %s);localStorage.setItem('mobilcv_lang_chosen','1')}" % json.dumps(eski))
    time.sleep(2); sonuc('eski kayit (kok, en secili) -> /en/', kars(V, pg.evaluate(C), alt=True) + ([f'adres {yol(pg.url)}'] if yol(pg.url) != '/en/' else [])); ctx.close()
    # 5) Turkce kayitli kullanici aramadan /en/ sayfasina gelir: yonlendirilmez, veri kalir
    eski = json.dumps(dict(V, language='tr'))
    ctx, pg = yeni('en/', "if(!sessionStorage.getItem('x')){sessionStorage.setItem('x','1');localStorage.setItem('mobilcv_data', %s);localStorage.setItem('mobilcv_lang_chosen','1')}" % json.dumps(eski))
    time.sleep(2); sonuc('TR kayitli kullanici /en/ sayfasinda kalir', kars(V, pg.evaluate(C), alt=True) + ([f'adres {yol(pg.url)}'] if yol(pg.url) != '/en/' else [])); ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
