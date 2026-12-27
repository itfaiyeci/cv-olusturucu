# -*- coding: utf-8 -*-
"""Telefonda kayitli CV ile acilan sayfa ustte kalmali (27.12, gercek telefonda goruldu; mobilcv-veri #64).
Neden: kayittan yetenek yuklenirken "Yetenek Ekle" dugmesi son yetenege odaklaniyor, sayfa ona kayiyordu.
Ayrica: kullanici dugmeye basinca yeni yetenek ODAKTA olmali (telefonda klavye boyle aciliyor).
Kullanim: python3 tests/acilis_kaymasi.py http://localhost:8000/"""
import copy, os, sys, time
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium'); HATA = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'en', 'ar'):
        c = b.new_context(viewport={'width': 412, 'height': 800}, has_touch=True, locale='tr-TR', **({'is_mobile': True} if MOTOR == 'chromium' else {}))
        c.add_init_script("""try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}
window.__enCok=0;addEventListener('scroll',()=>{window.__enCok=Math.max(window.__enCok,scrollY)})""")
        g = c.new_page(); g.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.5)
        g.evaluate('v=>autoSaveManager.applyData(v)', copy.deepcopy(G.tam(dil, 2)))
        g.evaluate("()=>{const e=document.querySelector('#cv-form .name-input, #name-input, #email-input');e.dispatchEvent(new Event('input',{bubbles:true}))}"); time.sleep(3)
        c2 = c.new_page(); c2.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(3)  # yeni sekme: tarayicinin eski konumu geri yuklemesi karismasin
        n, y, ust = c2.evaluate("()=>[document.querySelectorAll('#skills-container .skill-item').length,scrollY,window.__enCok]")
        ok = n >= 2 and y == 0 and ust == 0
        print(f"| {'✅' if ok else '❌'} | {dil} acilis | {n} yetenek, kayma {y}, en cok {ust} |", flush=True)
        if not ok: HATA.append((dil, 'acilis'))
        c2.locator('#add-skill-btn').click(); time.sleep(.3)
        ok = c2.evaluate("()=>document.activeElement===document.querySelector('#skills-container').lastElementChild")
        print(f"| {'✅' if ok else '❌'} | {dil} dugme: yeni yetenek odakta |", flush=True)
        if not ok: HATA.append((dil, 'odak'))
        c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})"); sys.exit(1 if HATA else 0)
