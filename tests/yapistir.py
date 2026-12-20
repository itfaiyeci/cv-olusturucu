# -*- coding: utf-8 -*-
"""Telefon / tarih alanlarina Ctrl+V ile yapistirma calismali (mobilcv-veri #56, 20.12).
Sorun: bu alanlarin keydown filtresi yalniz rakam birakiyordu; Ctrl+V'deki "v" de engellendigi icin yapistirma hic olmuyordu (alan bos kaliyordu).
Kontrol: 4 dil x (kisisel telefon, referans telefonu, deneyim tarihi, egitim tarihi) gercek pano + Ctrl+V; ayrica telefon alaninda Ctrl+A + Delete alani temizlemeli.
Telefonda beklenen: rakamlar korunur (bicim sayfanin kendi kuralina gore degisebilir). Tarihte beklenen: sitenin bicimi.
Kullanim: python3 tests/yapistir.py http://localhost:8000/"""
import os, re, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
DURUM = [('tr', '532 123 4567', '2019 - Halen'), ('en', '(555) 014-2387', '2019 - Present'), ('de', '+49 151 23456789', '2018-2021'), ('ja', '090-1234-5678', '2017/04-2021/03')]
ALAN = [('telefon', '.personal-info-item[data-field="phone"] .personal-info-value', 'tel'),
        ('referans telefonu', '#references-container .reference-phone', 'tel'),
        ('deneyim tarihi', '#experience-container .experience-duration', 'tarih'),
        ('egitim tarihi', '#education-container .education-date', 'tarih')]
rak = lambda s: re.sub(r'\D', '', s or '')

def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil, tel, tarih in DURUM:
        izin = ['clipboard-read', 'clipboard-write'] if MOTOR == 'chromium' else []
        ctx = b.new_context(locale='tr-TR', permissions=izin)
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
        pg = ctx.new_page(); pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.2)
        mod = 'Meta' if MOTOR == 'webkit' and sys.platform == 'darwin' else 'Control'
        for ad, sec, tur in ALAN:
            metin = tel if tur == 'tel' else tarih
            el = [x for x in pg.locator(sec).all() if x.is_visible()][0]; el.scroll_into_view_if_needed(); el.click()
            if MOTOR == 'chromium':
                pg.evaluate('t=>navigator.clipboard.writeText(t)', metin); pg.keyboard.press(f'{mod}+V')
            else:  # WebKit'te pano izni yok: ayni yolu (keydown + paste olayi) elle uret
                pg.keyboard.down(mod); pg.keyboard.press('v'); pg.keyboard.up(mod)
                el.evaluate("(e,t)=>{const d=new DataTransfer(); d.setData('text/plain',t); e.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true}))}", metin)
            time.sleep(0.3); pg.locator('#about-text').click(); time.sleep(0.2)
            deger = el.evaluate("e=>e.classList.contains('empty-field')?'':e.textContent.trim()")
            iyi = (rak(deger) and rak(metin).endswith(rak(deger))) if tur == 'tel' else (deger == metin)
            kontrol(f'{dil} {ad} Ctrl+V', iyi, f'{metin!r} -> {deger!r}')
        el = [x for x in pg.locator(ALAN[0][1]).all() if x.is_visible()][0]; el.click(); pg.keyboard.press('End'); pg.keyboard.type('123', delay=20)
        pg.keyboard.press(f'{mod}+A'); pg.keyboard.press('Delete'); time.sleep(0.2); pg.locator('#about-text').click(); time.sleep(0.2)
        kalan = el.evaluate("e=>e.classList.contains('empty-field')?'':e.textContent.trim()")
        kontrol(f'{dil} telefon Ctrl+A + Delete temizler', kalan == '', repr(kalan))
        ctx.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}")
sys.exit(1 if HATA else 0)
