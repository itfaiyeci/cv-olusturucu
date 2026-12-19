# -*- coding: utf-8 -*-
"""ATS canliya alma guvenceleri (19.12):
  A) Metin PDF bozulup resimli yola dusunce olcum olayi 'pdf_metin_yedek' gider (dil, sablon, neden: cizim/olcum/bos; CV icerigi YOK).
     Sorunsuz metin PDF'te bu olay GITMEZ.
  B) Eski kullanici korunur: kayitli CV'si (adi dolu) olan ve sablon secmemis kullanici, canlidaki gorunumunde (Modern) kalir.
     Yeni kullanici ve bos kayitli veri Klasik'le acilir. Kullanici kendisi Klasik secmisse Klasik kalir.
Kullanim: python3 tests/ats_yayin_guvence.py http://localhost:8000/"""
import os, sys, time, json
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
TEMEL = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');"
CV = {"personalInfo": {"fullname": "Emma Carter", "profession": "Marketing", "phone": "+44 7700 900123", "email": "emma@example.com", "address": "Manchester"},
      "about": "Test.", "experience": [{"title": "Specialist", "company": "Northwind", "duration": "2021 - 2024", "description": "Campaigns."}]}

def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)

def ac(dil='en', ek=''):
    ctx = b.new_context(viewport={'width': 1280, 'height': 900})
    ctx.add_init_script(TEMEL + ek + "}catch(e){}")
    pg = ctx.new_page(); pg.on('dialog', lambda d: d.accept())
    pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(2)
    return ctx, pg

KAYDET = "window.__olaylar=[]; const _t=window.mcvTrack; window.mcvTrack=function(n,p){ window.__olaylar.push([n,p]); };"
URET = "()=>generateCvPdf().then(d=>d.output('datauristring').length)"

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    # A1: zorla bozulan metin PDF -> olay
    ctx, pg = ac(ek="localStorage.setItem('mobilcv_tpl_chosen','1');")
    pg.evaluate('d=>autoSaveManager.applyData(d)', dict(CV, template='tpl-classic')); time.sleep(1)
    pg.evaluate("t=>window.applyCvTemplate(t)", 'tpl-classic'); time.sleep(0.5)
    pg.evaluate(KAYDET)
    pg.evaluate("""() => { const Asil = window.jspdf.jsPDF;
        window.jspdf.jsPDF = function (...a) { const d = new Asil(...a); const o = d.text;
            d.text = function () { if (window.__mcvMetinAktif) throw new Error('zorla bozma'); return o.apply(d, arguments); }; return d; };
        Object.assign(window.jspdf.jsPDF, Asil); }""")
    pg.evaluate(URET); time.sleep(0.5)
    ol = pg.evaluate("() => window.__olaylar.filter(x => x[0] === 'pdf_metin_yedek')")
    icerik_yok = all('Emma' not in json.dumps(x, ensure_ascii=False) for x in ol)
    kontrol('A1 bozulan metin PDF -> pdf_metin_yedek (neden cizim)', len(ol) == 1 and ol[0][1].get('cv_language') == 'en' and ol[0][1].get('cv_template') == 'tpl-classic' and ol[0][1].get('neden') == 'cizim' and icerik_yok, f'olaylar {ol}')
    ctx.close()
    # A2: sorunsuz metin PDF -> olay yok
    ctx, pg = ac(ek="localStorage.setItem('mobilcv_tpl_chosen','1');")
    pg.evaluate('d=>autoSaveManager.applyData(d)', dict(CV, template='tpl-classic')); time.sleep(1)
    pg.evaluate("t=>window.applyCvTemplate(t)", 'tpl-classic'); time.sleep(0.5)
    pg.evaluate(KAYDET); pg.evaluate(URET); time.sleep(0.5)
    ol = pg.evaluate("() => window.__olaylar.filter(x => x[0] === 'pdf_metin_yedek')")
    kontrol('A2 sorunsuz metin PDF -> olay yok', len(ol) == 0, f'olaylar {ol}')
    ctx.close()
    # A3: bos CV (yalniz yer tutucular) -> resimli yol; olay neden 'bos' (gercek hatayla karismasin)
    ctx, pg = ac(ek="localStorage.setItem('mobilcv_tpl_chosen','1');")
    pg.evaluate("t=>window.applyCvTemplate(t)", 'tpl-classic'); time.sleep(0.5)
    pg.evaluate(KAYDET); pg.evaluate(URET); time.sleep(0.5)
    ol = pg.evaluate("() => window.__olaylar.filter(x => x[0] === 'pdf_metin_yedek')")
    kontrol('A3 bos CV -> neden bos', len(ol) == 1 and ol[0][1].get('neden') == 'bos', f'olaylar {ol}')
    ctx.close()
    # B: sablon kararlari (tr ve en)
    for dil in ('tr', 'en'):
        kayit = lambda v: "localStorage.setItem('mobilcv_data'," + json.dumps(json.dumps(v, ensure_ascii=False)) + ");"
        for ad, ek, beklenen in (
                ('eski kullanici, sablon kaydi yok', kayit(dict(CV, language=dil)), ''),
                ('eski kullanici, Modern kayitli', kayit(dict(CV, language=dil, template='')), ''),
                ('yeni kullanici', '', 'tpl-classic'),
                ('bos kayitli veri', kayit({"personalInfo": {"fullname": ""}, "language": dil}), 'tpl-classic'),
                ('Klasik secmis kullanici', kayit(dict(CV, language=dil, template='tpl-classic')) + "localStorage.setItem('mobilcv_tpl_chosen','1');", 'tpl-classic')):
            ctx, pg = ac(dil, ek); time.sleep(1)
            t = pg.evaluate("() => window.currentCvTemplate")
            ctx.close()
            kontrol(f'B {dil} {ad} -> {beklenen or "Modern"}', t == beklenen, f'sablon {t!r}')
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
