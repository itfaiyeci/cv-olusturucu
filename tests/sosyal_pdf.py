# -*- coding: utf-8 -*-
"""PDF'te bos sosyal medya satiri cikmamali (13.12: Modern sablonda yalniz LinkedIn doluyken bos GitHub ve X simgeleri cikiyordu).
5 sablon x 3 dil: klavyeyle yalniz LinkedIn yazilir; PDF modunda gorunen sosyal satir sayisi 1 olmali; hic yazilmazsa 0.
Kullanim: python3 tests/sosyal_pdf.py http://localhost:8000/"""
import os, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
GORUNEN = """() => { const f = document.getElementById('cv-form'); f.classList.add('pdf-mode');
  const n = [...f.querySelectorAll('.social-media-item')].filter(e => e.offsetParent !== null && getComputedStyle(e).display !== 'none').length;
  f.classList.remove('pdf-mode'); return n; }"""
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('en', 'tr', 'ar'):
        for tpl in ('', 'tpl-classic', 'tpl-resume', 'tpl-top', 'tpl-compact'):
            ctx = b.new_context(viewport={'width': 1280, 'height': 1000})
            ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}")
            pg = ctx.new_page(); pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.5)
            pg.evaluate('t => window.applyCvTemplate(t)', tpl); time.sleep(0.3)
            pg.locator('.name-item .editable').first.click(); pg.keyboard.type('Ad Soyad')
            bos = pg.evaluate(GORUNEN)
            el = pg.locator('.social-media-item .social-media-value').first
            el.scroll_into_view_if_needed(); el.click(); pg.keyboard.type('linkedin.com/in/ad'); pg.keyboard.press('Tab'); time.sleep(0.5)
            dolu = pg.evaluate(GORUNEN)
            f = ([f'hic yazilmadan {bos} satir'] if bos != 0 else []) + ([f'yalniz LinkedIn doluyken {dolu} satir'] if dolu != 1 else [])
            print(f"| {'✅' if not f else '❌'} | {dil} {tpl or 'modern'} | {f} |", flush=True)
            if f: HATA.append(f'{dil}/{tpl or "modern"}')
            ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
