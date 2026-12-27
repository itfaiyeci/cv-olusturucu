# -*- coding: utf-8 -*-
"""Arapca PDF: telefon ve e-posta, Arapca etiketle AYNI SATIRDA olmamali; etiket ustte ve ayni sag kenarda (27.12, mobilcv-veri #64).
Neden: ayni satirda Affinda satiri sagdan sola okuyup telefonu ters ceviriyor ("4567 123 50 +971"; 12.12 ve 27.12 olcumu).
Kontrol: 5 sablon x 2 icerik; degerin satirinda yakininda (60 pt) Arapca kelime yok; ABD ve eski Modern disinda etiketin sag kenari degerinkiyle ayni (3 pt).
Kullanim: python3 tests/arapca_etiket.py http://localhost:8000/"""
import base64, os, re, sys, time
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
AR = re.compile('[\u0600-\u06ff\ufb50-\ufdff\ufe70-\ufeff]')
K = [{'fullname': 'سارة أحمد', 'profession': 'محاسبة', 'phone': '+971 50 123 4567', 'email': 'sara.ahmed@example.com', 'address': 'أبو ظبي، الإمارات', 'birth-date': '14.03.1992', 'driving-license': 'B'},
     {'fullname': 'خالد منصور', 'profession': 'مهندس', 'phone': '+966 55 987 6543', 'email': 'khalid@example.com', 'address': 'الرياض'}]
HATA = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch(); c = b.new_context(viewport={'width': 1280, 'height': 900}, locale='tr-TR')
    c.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
    g = c.new_page(); g.goto(BASE + 'ar/'); time.sleep(1.2)
    for n, pi in enumerate(K, 1):
        for tpl in ('', 'tpl-classic', 'tpl-top', 'tpl-compact', 'tpl-resume'):
            g.evaluate('localStorage.removeItem("mobilcv_data")'); g.reload(); time.sleep(1)
            g.evaluate('v=>autoSaveManager.applyData(v)', {'personalInfo': pi, 'about': 'محاسبة بخبرة سبع سنوات.'}); g.evaluate('t=>applyCvTemplate(t)', tpl); time.sleep(.8)
            d = pymupdf.open(stream=base64.b64decode(g.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
            W = d[0].get_text('words'); f = []
            for ad, son in (('telefon', pi['phone'].split()[-1]), ('e-posta', pi['email'])):
                v = [w for w in W if w[4] == son]
                if len(v) != 1: f.append(f'{ad} butun degil'); continue
                v = v[0]; oy = (v[1] + v[3]) / 2
                yan = [w[4] for w in W if AR.search(w[4]) and w[1] < oy < w[3] and max(w[0] - v[2], v[0] - w[2]) < 60]
                if yan: f.append(f'{ad} etiketle ayni satirda: {yan[:2]}')
                if tpl not in ('', 'tpl-resume'):
                    ust = [w for w in W if AR.search(w[4]) and w[3] < oy and v[1] - w[3] < 12 and w[2] > v[0] and w[0] < v[2] + 20]
                    if not ust or abs(max(w[2] for w in ust) - v[2]) > 3: f.append(f'{ad} etiketi ayni kenarda degil')
            print(f"| {'✅' if not f else '❌'} | {tpl or 'modern'} icerik {n} | {f or ''} |", flush=True)
            if f: HATA.append((tpl, n))
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})"); sys.exit(1 if HATA else 0)
