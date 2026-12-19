# -*- coding: utf-8 -*-
"""Bos bolum boslugu (19.12, kurucu iPhone: Is Deneyimi ile Diller arasinda fazla bosluk, onizlemede de var).
Neden: PDF/onizleme hazirlanirken bos Projeler/Kurslar/Referanslar (ve Hakkimda/Egitim/Is Deneyimi) bolumunun yalniz
basligi gizleniyordu; bolum gorunur kalip alt bosluk (margin) birakiyordu.
Kontrol (html2canvas kopyasinda, PDF'in fotografi cekilen DOM): gorunur (display != none) ama yuksekligi 0 olan .section olmamali.
Ayrica PDF'te son deneyim satiri ile 'Diller' basligi arasi, dolu CV'deki bolumler arasi bosluktan belirgin buyuk olmamali.
Sablonlar: Klasik, Standart (tpl-top), Modern; yollar: metin (varsayilan) ve resimli (?metinpdf=0); diller tr, en.
Duzenleyici: PDF'ten sonra bos bolumler ekranda gorunur kalmali (kullanici doldurabilsin).
Kullanim: python3 tests/bos_bolum_boslugu.py http://localhost:8000/"""
import os, sys, time, base64
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
DILLER_BASLIK = {'tr': 'Diller', 'en': 'Languages'}

def veri(tpl):
    return {"personalInfo": {"fullname": "Jane Miller", "profession": "Test", "phone": "0532 123 45 67", "email": "test@example.com"},
            "about": "Test about.", "template": tpl,
            "experience": [{"title": "Alpha", "company": "Beta", "duration": "2021 - 2024", "description": ""},
                           {"title": "Gamma", "company": "Delta", "duration": "2018 - 2021", "description": ""}],
            "languages": [{"name": "English", "level": "Native"}, {"name": "German", "level": "B2"}]}

OLC = """async () => { let res = null; const h0 = window.html2canvas;
  window.html2canvas = function (el, o) { const oc = o && o.onclone;
    o = Object.assign({}, o, { onclone: async function (d, e) { if (oc) await oc(d, e); if (!res) res = olc(d); } }); return h0(el, o); };
  let doc; try { doc = await generateCvPdf(); } finally { window.html2canvas = h0; }
  return { sizinti: res, pdf: doc.output('datauristring').split(',')[1] };
  function olc(d) { const out = []; d.querySelectorAll('#cv-form .section').forEach(s => {
      const cs = d.defaultView.getComputedStyle(s); const r = s.getBoundingClientRect();
      if (cs.display !== 'none' && r.height < 1 && (parseFloat(cs.marginTop) + parseFloat(cs.marginBottom)) > 0) out.push(s.id); });
    return out; } }"""

def uret(dil, tpl, sorgu=''):
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1');}catch(e){}")
    pg = ctx.new_page(); pg.on('dialog', lambda d: d.accept())
    pg.goto(BASE + ('' if dil == 'tr' else dil + '/') + sorgu); time.sleep(2)
    pg.evaluate('d=>autoSaveManager.applyData(d)', veri(tpl)); time.sleep(1)
    pg.evaluate('t=>window.applyCvTemplate(t)', tpl); time.sleep(1)
    r = pg.evaluate(OLC)
    gorunur = pg.evaluate("()=>['projects-section','courses-section','references-section'].filter(i=>{const e=document.getElementById(i);return e&&getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().height>0})")
    r['duzenleyici'] = gorunur
    ctx.close()
    m = pymupdf.open(stream=base64.b64decode(r['pdf']), filetype='pdf')
    return r['sizinti'] or [], m, r['duzenleyici']

def y_kelime(m, w):
    for p in m:
        for k in p.get_text('words'):
            if k[4] == w: return k[1], k[3]
    return None

def kontrol(ad, kosul, ayrinti):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'en'):
        for tpl in ('tpl-classic', 'tpl-top', ''):
            for sorgu in ('', '?metinpdf=0'):
                ad = f"{dil} {tpl or 'modern'} {'resimli' if sorgu else 'metin'}"
                sizinti, m, duz = uret(dil, tpl, sorgu)
                kontrol(f'{ad}: PDF sonrasi duzenleyicide bos bolumler gorunur', len(duz) == 3, f'gorunen: {duz}')
                kontrol(f'{ad}: bos bolum yer kaplamiyor', not sizinti, f'gorunur bos bolum: {sizinti or "yok"}')
                if tpl != '':  # tek sutun: son deneyim satiri ile Diller basligi arasi
                    d, l = y_kelime(m, 'Delta'), y_kelime(m, DILLER_BASLIK[dil])
                    a, e = y_kelime(m, 'about.'), y_kelime(m, 'Alpha')  # referans: Hakkimda metni -> ilk deneyim
                    if d and l and a and e:
                        bosluk, ref = l[0] - d[1], e[0] - a[1]
                        kontrol(f'{ad}: Diller oncesi bosluk', bosluk <= ref + 12, f'{bosluk:.0f} pt (referans {ref:.0f} pt)')
                    else:
                        kontrol(f'{ad}: kelimeler bulundu', False, f'Delta {d}, Diller {l}, about {a}, Alpha {e}')
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
