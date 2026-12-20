# -*- coding: utf-8 -*-
""""№" (ve "™") PDF'te kaybolmasin (20.12, #54 sirasinda bulundu).
Sorun: gomulu Noto Sans alt kumesinde "№" yoktu. Rusca CV'de "Школа № 5" gibi bir satir varsa
- metin PDF (Klasik, Standart...) harf denetimine takilip BUTUN belgeyi resimli yola dusuruyordu (ATS metni gider),
- resimli yoldaki gorunmez katmanda "№" sessizce dusuyordu.
Kontrol: Rusca Klasik metin yolunda kalir ve "№ 5" metinde; Modern katmaninda "№ 5" var; Turkce "™" ayni sekilde.
Kullanim: python3 tests/numero_isareti.py http://localhost:8000/"""
import os, sys, time, base64
from playwright.sync_api import sync_playwright
import pymupdf
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
SABLON = [('tpl-classic', 'Klasik'), ('tpl-top', 'Standart'), ('tpl-compact', 'Kompakt'), ('tpl-resume', 'ABD'), ('', 'Modern')]

def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)

def veri(dil, sablon):
    if dil == 'ru':
        return {'template': sablon, 'personalInfo': {'fullname': 'Анна Петрова', 'profession': 'Бухгалтер', 'phone': '912 345 67 89', 'email': 'anna@example.com', 'address': 'Екатеринбург'},
                'about': 'Бухгалтер с опытом работы пять лет.', 'experience': [{'title': 'Бухгалтер', 'company': 'ООО «Пример»', 'duration': '2019-2024', 'description': 'Вела учёт по договору № 12.'}],
                'education': [{'institution': 'Школа № 5 г. Екатеринбурга', 'date': '2005-2015'}]}, ['№ 5', '№ 12']
    return {'template': sablon, 'personalInfo': {'fullname': 'Ayşe Yılmaz', 'profession': 'Pazarlama Uzmanı', 'phone': '532 123 4567', 'email': 'ayse@example.com', 'address': 'Ankara'},
            'about': 'Marka yönetiminde deneyimliyim.', 'experience': [{'title': 'Uzman', 'company': 'Örnek™ A.Ş.', 'duration': '2019-2024', 'description': 'Örnek™ markasının kampanyalarını yönettim.'}],
            'education': [{'institution': 'Ankara Üniversitesi', 'date': '2010-2014'}]}, ['Örnek™']

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil, sablon, ad in [('ru', s, a) for s, a in SABLON] + [('tr', s, a) for s, a in SABLON]:
        ctx = b.new_context(viewport={'width': 1280, 'height': 900})
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
        pg = ctx.new_page(); uyari = []
        pg.on('console', lambda m: uyari.append(m.text) if 'Metin PDF' in m.text else None)
        pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.3)
        v, aranan = veri(dil, sablon)
        pg.evaluate('v=>autoSaveManager.applyData(v)', v); time.sleep(0.6); pg.evaluate('t=>window.applyCvTemplate(t)', sablon); time.sleep(0.6)
        doc = pymupdf.open(stream=base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
        ctx.close()
        metin = ''.join(p.get_text() for p in doc)
        eksik = [a for a in aranan if a not in metin]
        kontrol(f'{dil} {ad}: isaret metinde', not eksik, f'eksik={eksik}')
        if sablon:  # metin yolu varsayilan olan sablonlar resimli yola dusmemeli
            resim = sum(len(p.get_images()) for p in doc)
            kontrol(f'{dil} {ad}: metin PDF yolunda kaldi', resim == 0 and not uyari, f'resim={resim} uyari={uyari[:1]}')
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}")
sys.exit(1 if HATA else 0)
