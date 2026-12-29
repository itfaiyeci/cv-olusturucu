# -*- coding: utf-8 -*-
"""Tarih alani: sitenin kendi ipucundaki "devam eden is" bicimi yazilinca bozulmamali (mobilcv-veri #53, 19.12).
Sorun: fr "2019 - aujourd'hui" -> "aujourdhui", ru "2019 - н. в." -> "нв", ar "2019 - حتى الآن" -> "حتىالآن".
Nedenler: (1) keydown yildan sonra yalniz harf/bosluk birakiyordu (' ve . engelleniyordu); (2) her harfte alan kirpildigi icin
kelimeden sonra basilan bosluk aninda siliniyordu.
Iki yazma yolu: 'tus' = karakter karakter klavye (masaustu, keydown calisir); 'sanal' = keydown'siz metin ekleme (telefon klavyesine yakin).
Eski davranis korunur: yil araligi "2018 - 2021" -> "2018-2021", yalniz rakam "20182021" -> "2018-2021", harfle baslayan bos kalir, ja "2023/10-" -> "2023/10-現在" (29.12).
Kullanim: python3 tests/tarih_yazim.py http://localhost:8000/"""
import os, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
# her sayfanin kendi ipucundaki ornek (experienceDateHint)
IPUCU = {'tr': '2019 - Halen', 'en': '2019 - Present', 'de': '2019 - heute', 'fr': "2019 - aujourd'hui", 'es': '2019 - actualidad', 'it': '2019 - oggi',
         'pt': '2019 - atual', 'ru': '2019 - настоящее время', 'ar': '2019 - حتى الآن', 'zh': '2019 - 至今', 'ja': '2023/10-現在'}
EK = [('fr', '2019 - aujourd’hui', '2019 - aujourd’hui'),   # iOS akilli kesme isareti
      ('fr', '2021 - en cours', '2021 - en cours'), ('es', '2020 - hasta la fecha', '2020 - hasta la fecha'),
      ('tr', '2019 - Halen ', '2019 - Halen'),              # sondaki bosluk alandan cikinca kirpilir
      ('en', '2018 - 2021', '2018-2021'), ('en', '20182021', '2018-2021'), ('de', 'heute', ''), ('ru', '2019', '2019'),
      ('ja', '2017/04-2021/03', '2017/04-2021/03'),
      # 29.12 (#69): surmekte olan is CV okuyucuda (Affinda) bitmis gorunuyordu; okunan yazima cevrilir
      ('ru', '2019 - н. в.', '2019 - настоящее время'), ('ru', '2019 - н.в.', '2019 - настоящее время'),
      ('ja', '2023/10-', '2023/10-現在'), ('ja', '2023年10月～現在', '2023/10-現在'), ('ja', '2019-', '2019-現在')]

def yaz(b, dil, metin, yol):
    ctx = b.new_context(viewport={'width': 1280, 'height': 900})
    ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
    pg = ctx.new_page(); pg.on('dialog', lambda d: d.accept())
    pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.2)
    sonuc = []
    for sec in ('#experience-container .experience-duration', '#education-container .education-date'):
        el = pg.locator(sec).first; el.scroll_into_view_if_needed(); el.click()
        for ch in metin:
            pg.keyboard.type(ch) if yol == 'tus' else pg.keyboard.insert_text(ch)
            time.sleep(0.01)
        pg.locator('#about-text').click(); time.sleep(0.2)
        sonuc.append(pg.evaluate("e => e.classList.contains('empty-field') || e.textContent === e.getAttribute('data-placeholder') ? '' : e.textContent", el.element_handle()))
    ctx.close()
    return sonuc

def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for yol in ('tus', 'sanal'):
        for dil, ip in IPUCU.items():
            s = yaz(b, dil, ip, yol)
            kontrol(f'{yol} {dil} ipucu "{ip}"', all(x == ip for x in s), f'deneyim={s[0]!r} egitim={s[1]!r}')
        for dil, metin, bek in EK:
            s = yaz(b, dil, metin, yol)
            kontrol(f'{yol} {dil} "{metin}" -> "{bek}"', all(x == bek for x in s), f'deneyim={s[0]!r} egitim={s[1]!r}')
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}")
sys.exit(1 if HATA else 0)
