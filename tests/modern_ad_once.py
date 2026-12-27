# -*- coding: utf-8 -*-
"""mobilcv-veri #64: Modern PDF'te ad sayfanin en ustunde, govdenin ilk satiri meslek satirinin altinda olmali; yoksa CV okuyucu (Textkernel)
sayfayi govdeden okuyup aday adini referanstan aliyor. 11 dil x fotografli/fotografsiz; uzun ad iki satira inince de. Birim pt."""
import base64, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gorunum_veri as G, pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'; hata = n = 0
INIT = "try{for(const k of ['popupShown','mcvKarsilama1'])localStorage.setItem(k,'true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
with sync_playwright() as pw:
    b = getattr(pw, os.environ.get('MCV_TARAYICI', 'chromium')).launch()
    for d, foto, uzun in [(d, f, 0) for d in ('tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'zh', 'ja') for f in (0, 1)] + [('de', 0, 1), ('de', 1, 1)]:
        c = b.new_context(viewport={'width': 1280, 'height': 900}); g = c.new_page(); g.add_init_script(INIT); g.goto(BASE + ('' if d == 'tr' else d + '/')); time.sleep(1.2)
        v = G.tam(d, 1)
        if foto: v['photo'] = G.foto()
        else: v.pop('photo', None)
        if uzun: v['personalInfo']['fullname'] = 'Maximiliane Alexandra Freifrau von Hohenberg-Schwarzenfeld'
        g.evaluate('v=>autoSaveManager.applyData(v)', v); time.sleep(.4); g.evaluate("applyCvTemplate('')"); time.sleep(.4)
        s = pymupdf.open(stream=base64.b64decode(g.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')[0]
        en = s.rect.width; S = [l['bbox'] for k in s.get_text('dict')['blocks'] for l in k.get('lines', []) if ''.join(x['text'] for x in l['spans']).strip()]
        yan = sorted(x[1] for x in S if ((x[0] + x[2]) / 2 > en * .65 if d == 'ar' else (x[0] + x[2]) / 2 < en * .35)); gov = min(x[1] for x in S if ((x[0] + x[2]) / 2 < en * .65 if d == 'ar' else (x[0] + x[2]) / 2 > en * .35))
        ad, meslek = yan[0], yan[1]; ok = ad < 30 and gov - ad >= 40; n += 1; hata += not ok
        print(f"| {'✅' if ok else '❌'} | {d} {'foto' if foto else 'fotosuz'}{' uzun ad' if uzun else ''} | ad {ad:.1f} | sonraki yan satir {meslek:.1f} | govde {gov:.1f} (ad+40'tan asagida) |", flush=True); c.close()
    b.close()
print(f'\n{n - hata}/{n}'); sys.exit(1 if hata else 0)
