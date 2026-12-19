# -*- coding: utf-8 -*-
"""Arapca metin PDF, resimli PDF'ten daha fazla sayfa tutmamali (18.12).
Sorun: Noto Sans Arabic'in varsayilan satir yuksekligi (1.362 em) line-height:normal olan bolum basliklarini ~14 px uzatiyordu;
canlida (resimli) 1 sayfa olan Arapca CV metin PDF'te 2 sayfaya tasiyordu.
3 icerik (referanssiz, projesiz, hepsi) x 4 sablon x 2 ekran (1280 px, 390 px telefon): metin PDF sayfa sayisi <= resimli PDF sayfa sayisi.
18.12 (iPhone 16 Pro Max, iOS 26.6.2): referanssiz Klasik CV telefonda metin PDF 2 sayfa (resimli 1). Neden: basliklarin satir
yuksekligini Latin MCVNoto (1.362 em) belirliyordu; 1280 px'te 2.7 px pay kaliyor, 390 px'te 0.6 px tasiyordu.
Ikinci tur (iPhone): Safari ascent-override/descent-override desteklemiyor (iOS 26.6); duzeltme orada etkisizdi, yine 2 sayfa.
Bu yuzden 390 px ayrica 'Safari taklidi' ile denenir: sayfadaki *-override tanimlari silinerek (Chromium'da Safari gibi davranir).
Kullanim: python3 tests/ats_ar_sayfa.py http://localhost:8000/"""
import os, sys, time, base64
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
AR = {"personalInfo": {"fullname": "سارة أحمد", "profession": "أخصائية اتصال مؤسسي", "phone": "+971 50 123 4567", "email": "sara@example.com", "address": "دبي، الإمارات", "drivingLicense": "B"},
      "about": "خبرة ست سنوات في العلاقات الإعلامية والاتصال الداخلي وإدارة الفعاليات وكتابة المحتوى.",
      "experience": [{"title": "أخصائية اتصال مؤسسي", "company": "شركة مثال للطاقة", "duration": "2021 - الآن", "description": "البيانات الصحفية والعلاقات الإعلامية. نشرة الاتصال الداخلي وفعاليات الموظفين."},
                     {"title": "مساعدة علاقات عامة", "company": "وكالة مثال", "duration": "2018 - 2021", "description": "محتوى وسائل التواصل الاجتماعي وتنظيم الفعاليات."}],
      "education": [{"institution": "جامعة الإمارات", "degree": "بكالوريوس الاتصال", "date": "2014 - 2018"}],
      "projects": [{"name": "حملة توعية", "tech": "وسائل التواصل", "description": "حملة توعية داخلية للموظفين.", "link": ""}],
      "courses": [{"name": "دورة الاتصال في الأزمات", "institution": "معهد مثال", "date": "2020"}],
      "skills": ["العلاقات الإعلامية", "الاتصال الداخلي", "إدارة الفعاليات", "كتابة المحتوى"],
      "references": [{"name": "خالد علي", "title": "مدير الاتصال", "company": "شركة مثال للطاقة", "phone": "+971 50 765 4321", "email": "khalid@example.com"}],
      "languages": [{"name": "العربية", "level": "اللغة الأم"}, {"name": "الإنجليزية", "level": "متقدم"}]}

OVR = 'ascent-override:94.19%;descent-override:25.81%;line-gap-override:0%;'
def sayfa(b, tpl, veri, metin, gen=1280, safari=False):
    ctx = b.new_context(viewport={'width': gen, 'height': 1000})
    if safari:
        def yol(r):
            y = r.fetch(); g = y.text()
            r.fulfill(response=y, body=g.replace(OVR, ''))
        ctx.route('**/ar/', yol)
    ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1');"
                        + ("localStorage.setItem('mcvMetinPdf','1');" if metin else "localStorage.setItem('mcvMetinPdf','0');") + "}catch(e){}")
    pg = ctx.new_page(); pg.on('dialog', lambda x: x.accept())
    pg.goto(BASE + 'ar/'); time.sleep(1.5)
    v = dict(veri); v['template'] = tpl
    pg.evaluate('d => autoSaveManager.applyData(d)', v); time.sleep(1)
    pg.evaluate('t => window.applyCvTemplate(t)', tpl); time.sleep(0.8)
    d = pymupdf.open(stream=base64.b64decode(pg.evaluate("() => generateCvPdf().then(d => d.output('datauristring').split(',')[1])")), filetype='pdf')
    n = len(d); resim = bool(d[0].get_images()) and len(d[0].get_text().strip()) > 0 and not metin
    ctx.close(); return n

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for ad, cikar in (('referanssiz', ('references',)), ('projesiz', ('projects',)), ('hepsi', ())):
        veri = {k: v for k, v in AR.items() if k not in cikar}
        for tpl in ('tpl-classic', 'tpl-resume', 'tpl-top', 'tpl-compact'):
            for gen, saf in ((1280, False), (390, False), (390, True)):
                r, m = sayfa(b, tpl, veri, False, gen), sayfa(b, tpl, veri, True, gen, saf)
                ok = m <= r
                et = f"{gen}px" + (' safari-taklit' if saf else '')
                print(f"| {'✅' if ok else '❌'} | {ad} {tpl} {et} | resimli {r} sayfa, metin {m} sayfa |", flush=True)
                if not ok: HATA.append(f'{ad}/{tpl}/{et}')
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
