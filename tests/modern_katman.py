# -*- coding: utf-8 -*-
"""Cok sayfali Modern PDF: gorunmez metin katmani goruntuyle ayni sayfaya dagilmali (mobilcv-veri #54, 20.12).
Sorun: akan katman once 1. sayfayi dolduruyordu; 3 sayfalik CV'de 3. sayfa metinsiz kaliyor, 3. sayfada gorunen
referanslar metinde 2. sayfada duruyordu.
Kontrol (Modern, TR, hayali CV, kayit sayisi 1..5): her sayfada metin var; butun icerik katmanda (her isaret tam bir kez);
son sayfada gorunen referanslar son sayfanin metninde. Tek sayfali CV eskisi gibi.
Kullanim: python3 tests/modern_katman.py http://localhost:8000/"""
import os, sys, time, base64
from playwright.sync_api import sync_playwright
import pymupdf
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []

def veri(n):
    ac = 'Pres hattında çevrim süresini kısaltan iyileştirme projesini yürüttüm; vardiya ekibini koordine ettim ve kalite kayıtlarını düzenledim.'
    return {'template': '', 'personalInfo': {'fullname': 'Ayşe Yılmaz', 'profession': 'Makine Mühendisi', 'phone': '532 123 4567', 'email': 'ayse.yilmaz@example.com', 'address': 'Çankaya, Ankara'},
            'about': 'Otomotiv yan sanayisinde 8 yıllık deneyime sahip makine mühendisiyim. Kalıp tasarımı, üretim planlama ve maliyet azaltma projelerinde ekip yönettim.',
            'experience': [{'title': f'Unvan{i}', 'company': f'Sirket{i} A.Ş.', 'duration': f'{2010+i}-{2011+i}', 'description': ac} for i in range(n)],
            'education': [{'institution': f'Okul{i} Üniversitesi – Makine Mühendisliği', 'date': f'{2000+i}-{2004+i}'} for i in range(n)],
            'projects': [{'title': f'Proje{i}', 'tech': 'Excel, Minitab', 'date': '2023', 'description': 'Montaj hattında darboğaz analizi ve yeniden dengeleme.', 'link': ''} for i in range(n)],
            'courses': [{'title': f'Kurs{i}', 'institution': 'Örnek Eğitim Merkezi', 'date': '2022'} for i in range(n)],
            'skills': [f'Yetenek{i}' for i in range(n)],
            'references': [{'name': f'Referans{i} Kişi', 'position': 'Fabrika Müdürü, Örnek Otomotiv', 'phone': '532 765 4321'} for i in range(min(n, 3))],
            'languages': [{'name': ['Almanca', 'İngilizce', 'Fransızca', 'İspanyolca', 'Rusça'][i], 'level': 'İleri'} for i in range(n)]}

def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for n in (1, 2, 3, 5):
        ctx = b.new_context(viewport={'width': 1280, 'height': 900}, locale='tr-TR')
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
        pg = ctx.new_page(); pg.goto(BASE); time.sleep(1.2)
        v = veri(n); pg.evaluate('v=>autoSaveManager.applyData(v)', v); time.sleep(0.6); pg.evaluate("()=>window.applyCvTemplate('')"); time.sleep(0.6)
        doc = pymupdf.open(stream=base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
        ctx.close()
        metin = [p.get_text() for p in doc]; kelime = [len(p.get_text('words')) for p in doc]
        tum = ''.join(metin)
        isaretler = [f'Unvan{i}' for i in range(n)] + [f'Proje{i}' for i in range(n)] + [f'Kurs{i}' for i in range(n)] + [f'Referans{i}' for i in range(min(n, 3))] + ['Almanca', 'İngilizce', 'Fransızca', 'İspanyolca', 'Rusça'][:n]
        eksik = [m for m in isaretler if tum.count(m) != 1]
        kontrol(f'n={n} ({len(doc)} sayfa) butun icerik katmanda, birer kez', not eksik, f'eksik/fazla={eksik[:4]}')
        kontrol(f'n={n} her sayfada metin var', all(k > 0 for k in kelime), f'kelime/sayfa={kelime}')
        if len(doc) >= 2:
            sayfa = lambda x: [i + 1 for i, t in enumerate(metin) if x in t]
            son = f'Referans{min(n, 3) - 1}'
            # Modern: referanslar en sonda; kenar cubugu (ad, diller) her sayfada tekrar eder, katmanda bir kez 1. sayfada.
            kontrol(f'n={n} son referans son sayfanin metninde', son in metin[-1], f'sayfalar={sayfa(son)}')
            kontrol(f'n={n} diller 1. sayfada, sonraki sayfalarda yalniz "ad · sayfa"', sayfa('Almanca') == [1] and sayfa('Ayşe Yılmaz') == list(range(1, len(doc) + 1)) and all(f'Ayşe Yılmaz · {i + 1}' in metin[i] for i in range(1, len(doc))), f"Almanca={sayfa('Almanca')} ad={sayfa('Ayşe Yılmaz')}")
        if n == 5:
            # Goruntu (27.12 elle bakildi, yan foto): 1. sayfa Egitim + Is (Proje0 sinirda: Chromium'da 1., WebKit'te 2. sayfa), yan sutunda Yetenek + Kurs; 2. sayfa Proje1.. ve Referanslar
            bek = {'Unvan4': [1], 'Okul4': [1], 'Kurs4': [1], 'Yetenek0': [1], 'Proje1': [2], 'Referans0': [2], 'Referans2': [2]}
            gercek = {k: [i + 1 for i, t in enumerate(metin) if k in t] for k in bek}
            kontrol('n=5 bolumler goruntudeki sayfada', gercek == bek, f'{gercek}')
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}")
sys.exit(1 if HATA else 0)
