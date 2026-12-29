# -*- coding: utf-8 -*-
"""Sablon degisince yazilanlar aynen kalir (28.12.2026).
Sorun: Standart'ta onizleme acilip baska sablona gecilir ve Standart'a donulurse kod, onizleme kopyasindaki #tpl-top-row
satirini forma tasiyordu; Diller ve Sosyal Medya CV'de ve kayitta IKI kez yer aliyordu.
Kontrol: her sablondan her sablona, arada onizleme acilarak gecis; her adimda form bolumleri tek, veri baslangicla ayni.
Kullanim: python3 tests/sablon_gidis_donus.py http://localhost:8000/"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
I = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
S = ['', 'tpl-classic', 'tpl-top', 'tpl-compact', 'tpl-resume']
AL = """()=>{const f=document.getElementById('cv-form'),v=autoSaveManager.collectData();
 const cift=['.languages-section','#tpl-top-row','.personal-info-item[data-field="social-media"]','#skills-section','#courses-section','#personal-info-section'].filter(s=>f.querySelectorAll(s).length>1);
 delete v.template;for(const k of Object.keys(v))if(/time|date|stamp|saved/i.test(k))delete v[k];return {v:JSON.stringify(v),cift}}"""
hata = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'en', 'ar'):
        c = b.new_context(viewport={'width': 1280, 'height': 900}, locale='tr-TR'); c.add_init_script(I); pg = c.new_page()
        pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.2)
        pg.evaluate('v=>autoSaveManager.applyData(v)', G.tam(dil, 2)); time.sleep(.4)
        def git(s): pg.evaluate("s=>{const e=document.getElementById('template-select');e.value=s;e.dispatchEvent(new Event('change',{bubbles:true}))}", s); time.sleep(.08)
        def onizle(): pg.evaluate("()=>{document.getElementById('preview-cv').click();document.getElementById('close-preview').click()}")
        git(''); ilk = pg.evaluate(AL); kotu = []
        for a in S:
            for h in S:
                if a == h: continue
                git(a); onizle(); git(h); git(a); s = pg.evaluate(AL)
                if s['cift'] or s['v'] != ilk['v']: kotu.append(f"{a or 'modern'}>{h or 'modern'}>{a or 'modern'} {s['cift']}")
        print(f"| {'❌' if kotu else '✅'} | {dil}: 20 gidis-donus, veri ve bolumler ayni | {kotu[:3]} |", flush=True)
        if kotu: hata.append(dil)
        c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not hata else 'HATA ' + str(hata)} ({MOTOR})")
sys.exit(1 if hata else 0)
