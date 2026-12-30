# -*- coding: utf-8 -*-
"""MCV_TARIH_AY (30.12, mobilcv-veri #71): tarih alanina istege bagli ay. Sezonluk calisan ayi yazamiyordu: "04/2019 - 10/2022" -> "0420-1910".
Uc yol: 'tus' (klavye), 'sanal' (telefon klavyesi gibi, keydown'siz), 'yapistir' (tek seferde). Ayrica: geri silme takilmaz, kayit/yenileme, on kontrol, Rirekisho, dil degisimi.
Kullanim: python3 tests/tarih_ay.py http://localhost:8000/"""
import os, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium'); HATA = []
SUREN = {'tr': 'Halen', 'en': 'Present', 'de': 'heute', 'fr': "aujourd'hui", 'es': 'actualidad', 'it': 'oggi', 'pt': 'atual', 'ru': 'настоящее время', 'ar': 'حتى الآن'}
D = [(d, f'04/2019 - {w}', f'04/2019 - {w}') for d, w in SUREN.items()] + [
 ('zh', '2019/04 - 至今', '2019/04 - 至今'), ('zh', '2019/04 - 2022/10', '2019/04 - 2022/10'), ('zh', '201904202210', '2019/04 - 2022/10'), ('zh', '2019年4月-2022年10月', '2019/04 - 2022/10'),
 ('zh', '20182022', '2018-2022'), ('zh', '2018-2022', '2018-2022'), ('zh', '04/2019', '2019/04'), ('zh', '2019年4月-至今', '2019/04 - 至今'),
 ('tr', '04/2019 - 10/2022', '04/2019 - 10/2022'), ('tr', '4/2019-9/2022', '04/2019 - 09/2022'), ('tr', '04.2019 - 10.2022', '04/2019 - 10/2022'), ('tr', '042019102022', '04/2019 - 10/2022'),
 ('tr', '122019012022', '12/2019 - 01/2022'), ('tr', '04/2019', '04/2019'), ('tr', '1/2019', '01/2019'), ('tr', '2/2020', '02/2020'), ('tr', '2019/04 - 2022/10', '04/2019 - 10/2022'),
 ('tr', '2019/4', '04/2019'), ('tr', '2019/1-2022/2', '01/2019 - 02/2022'), ('zh', '2019/1-2022/2', '2019/01 - 2022/02'), ('tr', '2019 - 10/2022', '2019 - 10/2022'), ('tr', '4.2019 - Halen', '04/2019 - Halen'), ('en', '04/2019 – 10/2022', '04/2019 - 10/2022'),
 # eskisi gibi kalmali
 ('tr', '20182022', '2018-2022'), ('tr', '2018-2022', '2018-2022'), ('tr', '2018 - 2022', '2018-2022'), ('tr', '2018/2022', '2018-2022'), ('tr', '2019', '2019'), ('tr', '2019 - Halen', '2019 - Halen'), ('tr', 'abc', ''),
 ('ja', '2019/04-2022/10', '2019/04-2022/10'), ('ja', '04/2019-10/2022', '2019/04-2022/10')]
YAP = [('de', '01.04.2019 - 30.09.2022', '04/2019 - 09/2022'), ('tr', 'Nisan 2019 - Ekim 2022', '2019-2022')]
YANLIS = [('tr', '13/2019'), ('tr', '04'), ('tr', '04/20'), ('tr', '2019/15')]
SEC = ('#experience-container .experience-duration', '#education-container .education-date', '#courses-container .course-date')
def kontrol(ad, k, ay=''):
    print(f"| {'✅' if k else '❌'} | {ad} | {ay} |", flush=True)
    if not k: HATA.append(ad)
def ac(b, dil):
    c = b.new_context(viewport={'width': 1280, 'height': 900})
    c.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
    p = c.new_page(); p.h = []; p.on('pageerror', lambda x: p.h.append(str(x))); p.on('dialog', lambda d: d.accept())
    p.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1); return c, p
def yaz(p, sec, metin, yol):
    e = p.locator(sec).first; e.scroll_into_view_if_needed()
    p.evaluate("s=>{const e=document.querySelector(s);e.textContent='';e.classList.add('empty-field')}", sec); e.click()
    if yol == 'yapistir': p.keyboard.insert_text(metin)
    else:
        for ch in metin: p.keyboard.type(ch) if yol == 'tus' else p.keyboard.insert_text(ch)
    ara = e.text_content(); p.locator('#about-text').click(); time.sleep(.05)
    return p.evaluate("s=>{const e=document.querySelector(s);return e.classList.contains('empty-field')||e.textContent===e.getAttribute('data-placeholder')?'':e.textContent}", sec), ara
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'zh', 'ja'):
        c, p = ac(b, dil)
        for yol in ('tus', 'sanal', 'yapistir'):
            for d, m, bek in D + (YAP if yol == 'yapistir' else []):
                if d != dil or (yol == 'yapistir' and m == 'abc'): continue
                s = [yaz(p, x, m, yol)[0] for x in SEC[:2 if '年' in m or len(bek) > 9 else 3]]
                inv = p.evaluate("s=>document.querySelector(s).classList.contains('invalid')", SEC[0])
                kontrol(f'{yol} {dil} "{m}" -> "{bek}"', all(x == bek for x in s) and not inv, f'{s} gecersiz={inv}')
        if dil == 'tr':
            for d, m in YANLIS:
                s, _ = yaz(p, SEC[0], m, 'tus'); inv = p.evaluate("s=>document.querySelector(s).classList.contains('invalid')", SEC[0])
                kontrol(f'yanlis "{m}" isaretlenir', inv, s)
            yaz(p, SEC[0], '', 'tus'); p.locator(SEC[0]).first.click(); p.keyboard.type('04/2019 - 10/2022'); n = 0
            while p.locator(SEC[0]).first.text_content() and n < 40: p.keyboard.press('Backspace'); n += 1
            kontrol('geri silme takilmaz', n < 20, n)
            # on kontrol: ayni yil icinde bitis ayi baslangictan onceyse uyarir, dogruysa uyarmaz
            p.evaluate("d=>autoSaveManager.applyData(d)", {'personalInfo': {'fullname': 'Ece Ak', 'phone': '555 000 0000', 'email': 'ece@example.com', 'profession': 'Garson', 'address': 'Antalya'}, 'about': 'Otelde çalıştım.', 'education': [{'institution': 'Lise', 'date': '2019'}], 'experience': [{'title': '', 'company': '', 'duration': '2022', 'description': 'x'}], 'template': ''}); time.sleep(.5)
            for m, bek in (('10/2022 - 04/2022', True), ('04/2022 - 10/2022', False), ('10/2022 - 04/2021', True)):
                yaz(p, SEC[0], m, 'tus'); p.evaluate("document.querySelector('.mcv-check-ov')&&document.querySelector('.mcv-check-ov').remove()")
                p.evaluate("document.getElementById('save-pdf').click()"); time.sleep(1)
                t = p.evaluate("(document.querySelector('.mcv-check-ov')||{}).textContent||''"); kontrol(f'on kontrol {m}', ('Bitiş tarihi' in t) == bek, t[:160])
                p.evaluate("document.querySelector('.mcv-check-ov')&&document.querySelector('.mcv-check-ov').remove()")
            # Japon formu: ay/yil dogru sutuna
            p.evaluate("d=>autoSaveManager.applyData(d)", {'experience': [{'title': 'Garson', 'company': 'Otel', 'duration': '04/2019 - 10/2022', 'description': 'x'}], 'template': 'tpl-rirekisho'}); p.evaluate("applyCvTemplate('tpl-rirekisho')"); time.sleep(1)
            t = p.evaluate("[...document.querySelectorAll('tr')].map(r=>[...r.cells].map(c=>c.textContent.trim()).join('|')).filter(x=>/Otel/.test(x)).join(' ## ')"); kontrol('Japon formu', '2019|4|' in t and '2022|10|' in t, t[:200])
            p.evaluate("applyCvTemplate('')"); time.sleep(.5)
            yaz(p, SEC[0], '04/2019 - 10/2022', 'tus'); time.sleep(1.5); p.reload(); time.sleep(1.2)
            v = p.locator(SEC[0]).first.text_content(); kontrol('yenilemede kalir', v == '04/2019 - 10/2022', v)
            p.select_option('#language-select', 'ja'); time.sleep(1); p.locator(SEC[0]).first.click(); p.locator('#about-text').click(); time.sleep(.2)
            v = p.locator(SEC[0]).first.text_content(); kontrol('tr -> ja', v == '2019/04-2022/10', v)
        kontrol(f'{dil} sayfa hatasi yok', not p.h, p.h); c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}"); sys.exit(1 if HATA else 0)
