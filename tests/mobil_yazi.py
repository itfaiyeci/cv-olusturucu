# -*- coding: utf-8 -*-
"""Tum sablonlarda (Modern, Klasik, Resume, Ust, Kompakt, Japonca rirekisho): telefonda yeni eklenen alan odak kalkinca yazi boyutu digerleriyle ayni mi (#51: iOS yakinlastirma onlemi 16px kaliyordu). Kullanim: python3 tests/mobil_yazi.py http://localhost:8000/"""
import os, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
ALAN = [('add-skill-btn', '#skills-container', '.skill-item'), ('add-experience-btn', '#experience-container', '.item-description'),
        ('add-education-btn', '#education-container', '.education-institution'), ('add-language-btn', '#languages-container, .language-container', '.language-name'),
        ('add-course-btn', '#courses-container', '.course-institution'), ('add-reference-btn', '#references-container', '.reference-name')]
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for sayfa, tpl in [('en/', t) for t in ('', 'tpl-classic', 'tpl-resume', 'tpl-top', 'tpl-compact')] + [('ja/', 'tpl-rirekisho')]:
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=MOTOR != 'firefox', has_touch=True); pg = ctx.new_page(); pg.on('dialog', lambda d: d.accept())
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}")
        pg.goto(BASE + sayfa); time.sleep(1.5)
        pg.evaluate('t => window.applyCvTemplate(t)', tpl); time.sleep(0.4)
        pg.evaluate("() => autoSaveManager.applyData({personalInfo:{fullname:'Ad'}, experience:[{title:'T',company:'C',duration:'2019-2023',description:'Mevcut'}], education:[{institution:'Mevcut',date:'2014-2018'}], skills:['Mevcut'], languages:[{name:'Mevcut',level:'B2'}], courses:[{title:'K',institution:'Mevcut',date:'2020'}], references:[{name:'Mevcut',position:'P',phone:'5551234567'}]})"); time.sleep(1)
        f = []
        for btn, kap, sec in ALAN:
            if not pg.locator('#' + btn).count(): continue
            pg.evaluate(f"() => document.getElementById('{btn}').click()"); time.sleep(0.3)
            el = pg.locator(f'{sec}').last
            try:
                el.scroll_into_view_if_needed(); el.tap() if MOTOR != 'firefox' else el.click(); time.sleep(0.2); pg.keyboard.type('Yeni', delay=10)
                pg.locator('#cv-form .name-item .editable').first.tap() if MOTOR != 'firefox' else pg.locator('#cv-form .name-item .editable').first.click()
                time.sleep(0.4)
            except Exception as e:
                f.append(f'{btn}: {str(e)[:60]}'); continue
            fs = pg.evaluate(f"() => [...document.querySelectorAll('{sec}')].map(e => getComputedStyle(e).fontSize)")
            if len(set(fs)) > 1: f.append(f'{sec}: {fs}')
        print(f"| {'✅' if not f else '❌'} | {sayfa}{tpl or 'modern'} | {f} |", flush=True)
        if f: HATA.append(tpl or 'modern')
        ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
