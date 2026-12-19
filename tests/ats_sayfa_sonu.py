# -*- coding: utf-8 -*-
"""Metin PDF (?metinpdf=1): sayfa sonuna yakin icerik kaybolmamali (13.12: Arapcada son bolum 'Diller' sayfanin
altindan tasip PDF'ten dusuyordu; sayfa sonu sayfanin kendi fontuyla, cizim PDF fontuyla yapiliyordu).
11 dil x 4 metin sablonu: her alan PDF metninde var mi, hicbir yazi blogu sayfa disinda mi.
Kullanim: python3 tests/ats_sayfa_sonu.py http://localhost:8000/"""
import base64, os, re, sys, time, unicodedata
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
YAZI = {
    'tr': ('Ayşe Yılmaz', 'İK Uzmanı', 'İstanbul Üniversitesi', 'Türkçe', 'Ana dil'),
    'en': ('Jane Miller', 'HR Specialist', 'University of Leeds', 'English', 'Native'),
    'de': ('Jana Müller', 'Personalreferentin', 'Universität Köln', 'Deutsch', 'Muttersprache'),
    'fr': ('Jeanne Martin', 'Chargée RH', 'Université de Lyon', 'Français', 'Langue maternelle'),
    'es': ('Juana García', 'Técnica de RR. HH.', 'Universidad de Sevilla', 'Español', 'Nativo'),
    'it': ('Giulia Rossi', 'Specialista HR', 'Università di Bologna', 'Italiano', 'Madrelingua'),
    'pt': ('Joana Silva', 'Técnica de RH', 'Universidade do Porto', 'Português', 'Nativo'),
    'ru': ('Анна Иванова', 'Специалист по кадрам', 'МГУ', 'Русский', 'Родной'),
    'ar': ('سارة أحمد', 'أخصائية موارد بشرية', 'جامعة القاهرة', 'العربية', 'اللغة الأم'),
    'ja': ('山田花子', '人事担当', '東京大学', '日本語', 'ネイティブ'),
    'zh': ('王丽', '人力资源专员', '北京大学', '中文', '母语'),
}
def norm(t): return re.sub(r'\s+', '', unicodedata.normalize('NFKC', t))
def veri(d):
    ad, mes, okul, dil, sev = YAZI[d]
    return {'personalInfo': {'fullname': ad, 'profession': mes, 'phone': '5321234567', 'email': 'a@example.com', 'address': okul},
            'about': mes + ' ' + okul + '. ' * 3,
            'experience': [{'title': mes, 'company': okul + ' A', 'duration': '2021-2024', 'description': (mes + ' ') * 4},
                           {'title': mes + ' 2', 'company': okul + ' B', 'duration': '2018-2021', 'description': (okul + ' ') * 3}],
            'education': [{'institution': okul, 'date': '2014-2018'}],
            'courses': [{'title': 'CIPD Level 5', 'institution': 'CIPD', 'date': '2020'}],
            'skills': [mes, 'Excel', 'Word'],
            'references': [{'name': 'John Smith', 'position': 'HR Director', 'phone': '5559876543'}],
            'languages': [{'name': dil, 'level': sev}], 'language': d}
HATA = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for d in YAZI:
        for tpl in ('tpl-classic', 'tpl-resume', 'tpl-top', 'tpl-compact'):
            ctx = b.new_context(viewport={'width': 1280, 'height': 900}); hata = []
            ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mcvMetinPdf','1')}catch(e){}")
            pg = ctx.new_page(); pg.on('pageerror', lambda e: hata.append(str(e)[:80]))
            pg.goto(BASE + ('' if d == 'tr' else d + '/') + '?metinpdf=1'); time.sleep(1.3)
            v = veri(d); v['template'] = tpl
            pg.evaluate('d => autoSaveManager.applyData(d)', v); time.sleep(0.8)
            pdf = pymupdf.open(stream=base64.b64decode(pg.evaluate("() => generateCvPdf().then(d => d.output('datauristring').split(',')[1])")))
            metin = norm(''.join(p.get_text() for p in pdf))
            ters = norm(''.join(p.get_text() for p in pdf)[::-1])
            eksik = [x for x in YAZI[d] if norm(x) not in metin and norm(x) not in ters]
            disari = [(i + 1, round(bk[3])) for i, p in enumerate(pdf) for bk in p.get_text('blocks') if bk[4].strip() and bk[3] > p.rect.height + 0.5]
            f = ([f'eksik {eksik}'] if eksik else []) + ([f'sayfa disi {disari}'] if disari else []) + hata
            if not metin: f.append('metin yok (resimli yola dusmus)')
            print(f"| {'✅' if not f else '❌'} | {d} {tpl} | sayfa {len(pdf)} | {f} |", flush=True)
            if f: HATA.append(f'{d}/{tpl}')
            ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
