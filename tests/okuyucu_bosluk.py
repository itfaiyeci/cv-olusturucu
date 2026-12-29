# -*- coding: utf-8 -*-
"""mobilcv-veri #64: CV okuyucu (Textkernel) icin PDF satir araliklari. Referans basligi -> ilk isim ve unvan -> sirket arasi dar kalmali;
genisleyince okuyucu Almanca CV'de aday adini referanstan aliyor / isi kaciriyordu. 5 sablon x 4 dil; satir ustleri arasi pt."""
import base64, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gorunum_veri as G, pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'; hata = n = 0
INIT = "try{for(const k of ['popupShown','mcvKarsilama1'])localStorage.setItem(k,'true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
with sync_playwright() as pw:
    b = getattr(pw, os.environ.get('MCV_TARAYICI', 'chromium')).launch()
    for d in ('de', 'tr', 'ru', 'zh'):
        for t in ('', 'tpl-classic', 'tpl-top', 'tpl-resume', 'tpl-compact'):
            c = b.new_context(viewport={'width': 1280, 'height': 900}); g = c.new_page(); g.add_init_script(INIT); g.goto(BASE + ('' if d == 'tr' else d + '/')); time.sleep(1.2)
            v = G.tam(d, 1); v['projects'] = []; v['courses'] = []; g.evaluate('v=>autoSaveManager.applyData(v)', v); time.sleep(.4); g.evaluate('t=>window.applyCvTemplate(t)', t); time.sleep(.4)
            bas = g.evaluate("()=>document.querySelector('#references-section .section-title').textContent.trim()")
            S = [(l['bbox'][1], l['bbox'][3], ''.join(s['text'] for s in l['spans']).strip()) for p in pymupdf.open(stream=base64.b64decode(g.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')[:1] for k in p.get_text('dict')['blocks'] for l in k.get('lines', [])]
            def y(m, i): return [s[i] for s in S if s[2].lower().startswith(m.lower()[:14])]
            e, r = v['experience'][0], v['references'][0]['name']; u, sk = y(e['title'], 0)[-1], y(e['company'], 0)[0]; ref, isim = y(bas, 1)[0], y(r, 0)[0]
            a1, a2 = round(sk - u, 1), round(isim - ref, 1); ok = 0 < a1 <= 17.5 and a2 <= 13; n += 1; hata += not ok
            print(f"| {'✅' if ok else '❌'} | {d} {t or 'modern'} | unvan-sirket {a1} (<=17.5) | referans basligi-isim {a2} (<=13) |", flush=True); c.close()
    b.close()
print(f'\n{n - hata}/{n}'); sys.exit(1 if hata else 0)
