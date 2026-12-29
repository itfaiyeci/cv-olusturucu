# -*- coding: utf-8 -*-
"""Onizleme acilip kapandiktan sonra yazinca kayit bozulmamali (27.12).
Sorun: onizleme formun kopyasini sayfada birakiyordu; kayit hem formu hem kopyayi topluyordu: butun kayitlar iki kat oluyor,
onizlemeden sonra degisen ad ve LinkedIn eski haliyle kaydediliyordu.
Kontrol (tr/de/ar x Modern/Klasik; onizleme kapali ve acikken): kayit sayilari ayni, yeni ad ve yeni LinkedIn kayitta, yeniden acilista da ayni.
Kullanim: python3 tests/onizleme_kayit.py http://localhost:8000/"""
import copy, os, sys, time
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
ALAN = ['skills', 'courses', 'languages', 'experience', 'projects', 'education', 'references']
SAY = "()=>{const d=window.autoSaveManager.collectData();return " + str(ALAN) + ".map(k=>(d[k]||[]).length)}"
OZET = "()=>{const d=window.autoSaveManager.collectData();return [d.personalInfo.fullname,d.socialMedia.linkedin]}"
YAZ = "a=>{for(const [s,v] of a){const e=document.querySelector('#cv-form '+s);e.textContent=v;e.dispatchEvent(new Event('input',{bubbles:true}))}}"
HATA = []
def kontrol(ad, tamam, ayrinti=''):
    print(f"| {'✅' if tamam else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not tamam: HATA.append(ad)
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'de', 'ar'):
        for tpl in ('', 'tpl-classic'):
            for acik in (False, True):
                c = b.new_context(viewport={'width': 1280, 'height': 900}, locale='tr-TR')
                c.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
                g = c.new_page(); g.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.2)
                v = copy.deepcopy(G.tam(dil, 2)); v.pop('photo', None)
                g.evaluate('v=>autoSaveManager.applyData(v)', v); g.evaluate('t=>applyCvTemplate(t)', tpl); time.sleep(0.9)
                once = g.evaluate(SAY)
                g.evaluate("()=>document.getElementById('preview-cv').click()"); time.sleep(0.5)
                if not acik: g.evaluate("()=>document.getElementById('close-preview').click()")
                kopya = g.evaluate("()=>document.querySelectorAll('#preview-content .cv-layout').length")
                yeni = ['Deneme Kisi', 'linkedin.com/in/yeni-adres']
                g.evaluate(YAZ, [['.name-item .personal-info-value', yeni[0]], ['.social-media-value[data-type="linkedin"]', yeni[1]]]); time.sleep(2.5)
                sonra, ozet = g.evaluate(SAY), g.evaluate(OZET); g.reload(); time.sleep(1.5); acilis = g.evaluate(SAY)
                ad = f"{dil} {tpl or 'modern'} onizleme {'acik' if acik else 'kapandi'}"
                kontrol(ad + ': kayit sayisi ayni', all(once) and once == sonra == acilis, f'{once} -> {sonra} -> {acilis}, kopya={kopya}')
                kontrol(ad + ': yeni ad ve LinkedIn kayitta', ozet[0] == yeni[0] and yeni[1] in (ozet[1] or ''), str(ozet))
                c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}"); sys.exit(1 if HATA else 0)
