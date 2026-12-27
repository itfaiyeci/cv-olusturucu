# -*- coding: utf-8 -*-
"""Modern duzenleme ekrani, telefon: dar yan sutundaki yardim / oneri kutusunun icerigi kutudan tasmamali, kutu CV sayfasinin icinde kalmali (27.12, mobilcv-veri #64).
Sorun: yetenek ve kurs yan sutuna gecince "Yetenek Ekle" kutusundaki yazilar sag sutunun ustune biniyordu.
Kullanim: python3 tests/modern_ekran.py http://localhost:8000/"""
import copy, os, sys, time
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
OLC = """()=>{const k=[...document.querySelectorAll('#cv-form .mcv-help:not(.mcv-help-mini)')].filter(e=>e.getClientRects().length).pop();if(!k)return null;const r=k.getBoundingClientRect(),f=document.querySelector('#cv-form .cv-layout').getBoundingClientRect();
 return {genis:Math.round(r.width),tasan:[...k.querySelectorAll('*')].filter(e=>e.getClientRects().length&&(e.getBoundingClientRect().right>r.right+1||e.getBoundingClientRect().left<r.left-1)).length,sayfada:r.left>=f.left-1&&r.right<=f.right+1,ekran:innerWidth}}"""
HATA = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'de', 'ar', 'ja'):
        c = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, locale='tr-TR', **({'is_mobile': True} if MOTOR == 'chromium' else {}))
        c.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
        g = c.new_page(); g.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.2)
        g.evaluate('v=>autoSaveManager.applyData(v)', copy.deepcopy(G.tam(dil, 2))); g.evaluate("applyCvTemplate('')"); time.sleep(.9)
        for bol in ('skills', 'courses', 'languages'):
            g.evaluate("s=>document.querySelector('#cv-form #'+s+'-section .add-btn').click()", bol); time.sleep(.5)
            r = g.evaluate(OLC); ok = r is None or (not r['tasan'] and r['sayfada'] and r['genis'] <= r['ekran'] - 30)
            print(f"| {'✅' if ok else '❌'} | {dil} {bol} | {r or 'kutu acilmiyor'} |", flush=True)
            if not ok: HATA.append((dil, bol))
        c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})"); sys.exit(1 if HATA else 0)
