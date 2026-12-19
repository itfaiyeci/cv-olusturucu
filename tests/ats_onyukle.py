# -*- coding: utf-8 -*-
"""Metin PDF yazi tipleri, kullanici CV ile ugrasirken onceden inmeli; gereksiz yere inmemeli (18.12).
Sorun: yavas agda Japonca metin PDF 8.1 sn; ~1 MB yazi tipi PDF dugmesine basildiktan sonra iniyordu.
Senaryolar (ja sayfasi, Klasik):
  1) metin yolu acik + kullanici bir alana yazar -> 10 sn icinde jp-1.ttf ve latin yazi tipi iner (PDF'e basmadan)
  2) metin yolu kapali -> hicbiri inmez
  3) veri tasarrufu (navigator.connection.saveData) acik -> hicbiri inmez
  4) kayitli CV ile acilis (yazmadan) -> 10 sn icinde iner
Kullanim: python3 tests/ats_onyukle.py http://localhost:8000/"""
import os, sys, time, json
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
V = {"personalInfo": {"fullname": "山田 花子", "profession": "広報担当", "phone": "090-1234-5678", "email": "hanako@example.com", "address": "東京都"},
     "about": "広報とメディア対応の経験が6年あります。", "template": "tpl-classic",
     "experience": [{"title": "広報担当", "company": "サンプル株式会社", "duration": "2021-", "description": "プレスリリースとメディア対応。"}]}
INDI = "() => performance.getEntriesByType('resource').map(e => e.name).filter(n => /jp-1\\.ttf|pdf-font-latin\\.js/.test(n)).length"

def dene(ad, metin, tasarruf, kayitli, yaz, bekle):
    ctx = b.new_context(viewport={'width': 412, 'height': 900})
    s = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1');"
    s += ("localStorage.setItem('mcvMetinPdf','1');" if metin else "localStorage.setItem('mcvMetinPdf','0');")  # 19.12: metin yolu varsayilan, kapatma '0'
    if kayitli: s += "localStorage.setItem('mobilcv_data', " + json.dumps(json.dumps(dict(V, language='ja'), ensure_ascii=False)) + ");"
    s += "}catch(e){}"
    if tasarruf: s += "try{Object.defineProperty(navigator,'connection',{get:()=>({saveData:true})})}catch(e){}"
    ctx.add_init_script(s)
    pg = ctx.new_page(); pg.goto(BASE + 'ja/'); time.sleep(1.5)
    if not kayitli:
        pg.evaluate("t => window.applyCvTemplate(t)", 'tpl-classic'); time.sleep(0.5)
    if yaz:
        el = pg.locator('#cv-form .editable').nth(3); el.click(); pg.keyboard.type('a'); pg.keyboard.press('Backspace')
    time.sleep(bekle)
    n = pg.evaluate(INDI); ctx.close(); return n

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for ad, metin, tasarruf, kayitli, yaz, beklenen in (
            ('metin acik, kullanici yazdi', True, False, False, True, 2),
            ('metin yolu kapali', False, False, False, True, 0),
            ('veri tasarrufu acik', True, True, False, True, 0),
            ('kayitli CV ile acilis', True, False, True, False, 2)):
        n = dene(ad, metin, tasarruf, kayitli, yaz, 10)
        ok = (n >= beklenen) if beklenen else n == 0
        print(f"| {'✅' if ok else '❌'} | {ad} | inen dosya {n} (beklenen {'>=' + str(beklenen) if beklenen else '0'}) |", flush=True)
        if not ok: HATA.append(ad)
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
