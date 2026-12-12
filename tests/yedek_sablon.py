# -*- coding: utf-8 -*-
"""Yedek dosyasi yeni cihazda (bos tarayici) yuklenince secili sablon korunmali (13.12: 11 dilde Modern'e donuyordu).
11 dil sayfasi x 6 sablon donusumlu + baska dil sayfasindan yukleme; yuklemeden sonra ve sayfa yenilenince kontrol.
Kullanim: python3 tests/yedek_sablon.py http://localhost:8000/"""
import json, os, sys, tempfile, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
DILLER = ('tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'ja', 'zh')
SABLON = ('tpl-classic', 'tpl-resume', 'tpl-top', 'tpl-compact', 'tpl-rirekisho', 'tpl-classic')
def yol(d): return '' if d == 'tr' else d + '/'
DURUM = [(yol(d), d, SABLON[i % len(SABLON)]) for i, d in enumerate(DILLER)]
DURUM += [('en/', 'ar', 'tpl-top'), ('', 'ja', 'tpl-rirekisho'), ('ar/', 'de', 'tpl-compact'), ('en/', 'en', '')]
HATA = []
tmp = tempfile.mkdtemp()
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for sayfa, dil, tpl in DURUM:
        ctx = b.new_context(accept_downloads=True); hata = []
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}")
        pg = ctx.new_page(); pg.on('dialog', lambda d: d.accept()); pg.on('pageerror', lambda e: hata.append(str(e)[:80]))
        pg.goto(BASE + sayfa); time.sleep(1.5)
        p = os.path.join(tmp, 'yedek.json')
        open(p, 'w', encoding='utf-8').write(json.dumps({'personalInfo': {'fullname': 'Yedek Ad'}, 'skills': ['Excel'], 'language': dil, 'template': tpl}, ensure_ascii=False))
        pg.set_input_files('#import-data-input', p); time.sleep(3.5)
        try: pg.wait_for_load_state('load')
        except Exception: pass
        time.sleep(1.5)
        r1 = pg.evaluate("() => [location.pathname, window.currentCvTemplate || '', (document.querySelector('.name-item .editable') || {}).textContent || '']")
        pg.reload(); time.sleep(2)
        r2 = pg.evaluate("() => window.currentCvTemplate || ''")
        f = []
        if not r1[0].endswith('/' + yol(dil)): f.append(f'sayfa {r1[0]}')
        if r1[1] != tpl: f.append(f'yuklemede sablon {r1[1]!r}')
        if r2 != tpl: f.append(f'yenilemede sablon {r2!r}')
        if 'Yedek Ad' not in r1[2] and tpl != 'tpl-rirekisho': f.append('ad yok')
        f += hata
        print(f"| {'✅' if not f else '❌'} | /{sayfa} <- yedek {dil} {tpl or 'modern'} | {f} |", flush=True)
        if f: HATA.append(f'{sayfa}{dil}/{tpl}')
        ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
