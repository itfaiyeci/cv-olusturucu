# -*- coding: utf-8 -*-
"""PDF metin katmaninda ayni satirdaki bosluklu ogeler arasinda bosluk karakteri olmali (18.12).
Sorun: katmanda "Address" ile "Manchester", "Leeds" ile "2014-2018", beceri etiketleri arasinda bosluk karakteri
yoktu; metni duz birlestiren araclar (pdf-parse, bazi ATS denetleyicileri) "AddressManchester" okuyordu.
Kontrol: her satirda ardisik iki karakter arasinda yazi boyunun 0.15 katindan genis bosluk varsa,
aralarinda bosluk karakteri olmali. 5 sablon x 4 dil.
Kullanim: python3 tests/katman_bosluk.py http://localhost:8000/"""
import os, sys, time, base64
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
METIN = os.environ.get('MCV_METINPDF') == '1'  # ATS dali: metin PDF yolu
HATA = []
V = {"personalInfo": {"fullname": "Emma Carter", "profession": "Marketing Specialist", "phone": "+44 7700 900123",
                      "email": "emma.carter@example.com", "address": "Manchester"},
     "about": "Marketing specialist with six years of experience.",
     "experience": [{"title": "Marketing Specialist", "company": "Northwind Retail", "duration": "2021 - 2024", "description": "Digital campaigns."},
                    {"title": "Marketing Assistant", "company": "Bluebridge Media", "duration": "2018 - 2021", "description": "Campaign reports."}],
     "education": [{"institution": "University of Leeds", "date": "2014 - 2018"}],
     "skills": ["Google Analytics", "Content Strategy", "SEO", "Email Marketing"],
     "languages": [{"name": "English", "level": "Native"}, {"name": "Spanish", "level": "B2"}]}

def yapisik(pdf_bayt):
    # pdf-parse gibi: icerik akisindaki sirayla ardisik iki yazi parcasi ayni satirdaysa, aradaki genis
    # bosluk bir bosluk karakteriyle temsil edilmeli. (get_text('rawdict') parcalari ayri satira
    # ayirdigi icin bu hatayi GORMUYOR; 18.12'de duzeltmesiz kodda yesil verdi.)
    d = pymupdf.open(stream=pdf_bayt, filetype='pdf'); bul = []
    for s in d:
        tr = [t for t in s.get_texttrace() if t['chars']]
        for a, b in zip(tr, tr[1:]):
            ca, cb = a['chars'], b['chars']; boy = max(1.0, a['size'])
            if abs(ca[-1][2][1] - cb[0][2][1]) < boy * 0.3 and cb[0][3][0] - ca[-1][3][2] > boy * 0.15 \
                    and not chr(ca[-1][0]).isspace() and not chr(cb[0][0]).isspace():
                bul.append(''.join(chr(c[0]) for c in ca[-8:]) + '|' + ''.join(chr(c[0]) for c in cb[:8]))
    return bul

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('en', 'tr', 'de', 'ru'):
        for tpl in ('', 'tpl-classic', 'tpl-resume', 'tpl-top', 'tpl-compact'):
            ctx = b.new_context(viewport={'width': 1280, 'height': 1000})
            ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1');" + ("localStorage.setItem('mcvMetinPdf','1');" if METIN else "localStorage.setItem('mcvMetinPdf','0');") + "}catch(e){}")
            pg = ctx.new_page(); pg.on('dialog', lambda x: x.accept())
            pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.5)
            v = dict(V); v['template'] = tpl
            pg.evaluate('d => autoSaveManager.applyData(d)', v); time.sleep(1)
            pg.evaluate('t => window.applyCvTemplate(t)', tpl); time.sleep(0.8)
            b64 = pg.evaluate("() => generateCvPdf().then(d => d.output('datauristring').split(',')[1])")
            bul = yapisik(base64.b64decode(b64))
            print(f"| {'✅' if not bul else '❌'} | {dil} {tpl or 'modern'} | {len(bul)} {bul[:3]} |", flush=True)
            if bul: HATA.append(f'{dil}/{tpl or "modern"}')
            ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR}{' metin PDF' if METIN else ''})")
sys.exit(1 if HATA else 0)
