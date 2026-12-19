# -*- coding: utf-8 -*-
"""Metin PDF (?metinpdf=1): kelime icinde harf arasi bosluk olmamali.
Affinda harf araligini kelime arasi sanip kelimeyi boluyor: 11.12 resume basliklari ("Wo rk Expe ri e n ce"),
13.12 tarih alani ("P rese nt" -> isin surdugu kayboldu; tarih/telefon alanindaki 1px harf araligi).
11 dil x 4 metin sablonu; her kelimede ardisik harfler arasi en buyuk bosluk <= 0.3 pt.
Kullanim: python3 tests/ats_harf_araligi.py http://localhost:8000/"""
import base64, os, sys, time
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
SURE = {'tr': 'Halen', 'en': 'Present', 'de': 'Heute', 'fr': 'Aujourd’hui', 'es': 'Actualidad', 'it': 'Presente', 'pt': 'Atual',
        'ru': 'Настоящее время', 'ar': 'حتى الآن', 'ja': '現在', 'zh': '至今'}
SINIR = 0.3
import re
LK = lambda ch: bool(re.match(r'[0-9A-Za-z\u00C0-\u024F\u0400-\u04FF]', ch))
HATA = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for d, simdi in SURE.items():
        for tpl in ('tpl-classic', 'tpl-resume', 'tpl-top', 'tpl-compact'):
            ctx = b.new_context(viewport={'width': 1280, 'height': 1000})
            ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1');localStorage.setItem('mcvMetinPdf','1')}catch(e){}")
            pg = ctx.new_page(); pg.goto(BASE + ('' if d == 'tr' else d + '/') + '?metinpdf=1'); time.sleep(1.3)
            v = {'template': tpl, 'language': d, 'personalInfo': {'fullname': 'Jane Miller', 'profession': 'HR Specialist', 'phone': '+44 20 7946 0958', 'email': 'jane@example.com'},
                 'experience': [{'title': 'HR Specialist', 'company': 'Acme Ltd', 'duration': '2021 - ' + simdi, 'description': 'Recruiting.'}],
                 'education': [{'institution': 'University of Leeds', 'date': '2014 - 2018'}],
                 'references': [{'name': 'John Smith', 'position': 'HR Director', 'phone': '+1 555 987 6543'}], 'skills': ['Excel']}
            pg.evaluate('d => autoSaveManager.applyData(d)', v); time.sleep(0.8)
            doc = pymupdf.open(stream=base64.b64decode(pg.evaluate("() => generateCvPdf().then(d => d.output('datauristring').split(',')[1])")))
            f = []
            if not doc[0].get_text().strip(): f.append('metin yok (resimli yol)')
            for p in doc:
                for bl in p.get_text('rawdict')['blocks']:
                    for l in bl.get('lines', []):
                        ch = [c for sp in l['spans'] for c in sp['chars']]
                        for k in range(len(ch) - 1):
                            a, c = ch[k], ch[k + 1]
                            # Yalniz ayni yazi sistemindeki Latin/Kiril harf ve rakam ciftleri (Affinda'nin boldugu durum).
                            # Arapca (gorsel sira, ayri test: ats_sayfa_sonu/ats H) ve CJK (kenar noktalari, 12.12) disarida.
                            if not (LK(a['c']) and LK(c['c'])): continue
                            bos = c['bbox'][0] - a['bbox'][2]
                            if bos > SINIR:
                                f.append(f"{''.join(x['c'] for x in ch)[:30]!r} {a['c']}{c['c']} {bos:.2f}pt"); break
            f = sorted(set(f))[:4]
            print(f"| {'✅' if not f else '❌'} | {d} {tpl} | {f} |", flush=True)
            if f: HATA.append(f'{d}/{tpl}')
            ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
