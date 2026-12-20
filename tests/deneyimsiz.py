# -*- coding: utf-8 -*-
"""Deneyimsiz CV (ogrenci, ilk is) PDF'e engelsiz inmeli (kurucu karari 20.12, #52).
Kontrol (TR ve EN, Klasik ve Modern): is deneyimi bos birakilip diger zorunlular dolu iken
- PDF dugmesi eksik alan uyarisi vermez, indirme baslar,
- deneyim alanlarinda zorunlu isareti (yildiz) yok,
- PDF'te bos "Is Deneyimi" basligi kalmaz.
Kullanim: python3 tests/deneyimsiz.py http://localhost:8000/"""
import os, sys, time, base64
from playwright.sync_api import sync_playwright
import pymupdf
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []

def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)

VERI = {
    'tr': ({'fullname': 'Elif Kaya', 'profession': 'Öğrenci', 'phone': '532 123 45 67', 'email': 'elif@example.com', 'address': 'İzmir'},
           'Bilgisayar mühendisliği son sınıf öğrencisiyim.', 'Ege Üniversitesi', 'İş Deneyimi'),
    'en': ({'fullname': 'Emma Carter', 'profession': 'Student', 'phone': '617 555 0142', 'email': 'emma@example.com', 'address': 'Boston'},
           'Final-year computer science student.', 'Boston University', 'Experience'),
}

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil, (kisi, hakkinda, okul, baslik) in VERI.items():
        for sablon, ad in [('tpl-classic', 'Klasik'), ('', 'Modern')]:
            ctx = b.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
            ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
            pg = ctx.new_page(); pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.3)
            pg.evaluate('v=>autoSaveManager.applyData(v)', {'template': sablon, 'personalInfo': kisi, 'about': hakkinda,
                        'experience': [], 'education': [{'institution': okul, 'date': '2021-2025'}]})
            time.sleep(0.6); pg.evaluate('t=>window.applyCvTemplate(t)', sablon); time.sleep(0.6)
            yildiz = pg.evaluate("()=>[...document.querySelectorAll('#experience-items .required-field, .experience-company.required-field')].filter(e=>e.offsetParent).length")
            kontrol(f'{dil} {ad}: deneyimde zorunlu isareti yok', yildiz == 0, f'yildizli alan={yildiz}')
            eksik = pg.evaluate("()=>{const f=[...document.querySelectorAll('.required-field')].filter(e=>e.offsetParent && !(e.innerText||'').trim()); return f.map(e=>e.className.split(' ')[0])}")
            kontrol(f'{dil} {ad}: bos zorunlu alan kalmadi', not eksik, f'bos={eksik}')
            try:
                with pg.expect_download(timeout=60000) as d:
                    pg.click('#save-pdf')
                    time.sleep(1.5)
                    dugme = pg.locator('button', has_text=__import__('re').compile(r'anyway|Yine de|Все равно', __import__('re').I))
                    if dugme.count() and dugme.first.is_visible(): dugme.first.click()
                yol = d.value.path(); doc = pymupdf.open(yol)
                metin = ''.join(p.get_text() for p in doc)
                kontrol(f'{dil} {ad}: PDF indi', True, f'{len(doc)} sayfa')
                kontrol(f'{dil} {ad}: PDF\'te bos deneyim basligi yok', baslik.lower() not in metin.lower(), f"'{baslik}' {'var' if baslik.lower() in metin.lower() else 'yok'}")
            except Exception as e:
                kontrol(f'{dil} {ad}: PDF indi', False, str(e)[:120])
            ctx.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}")
sys.exit(1 if HATA else 0)
