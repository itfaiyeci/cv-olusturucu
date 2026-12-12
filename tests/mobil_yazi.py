# -*- coding: utf-8 -*-
"""Tum sablonlarda (Modern, Klasik, Resume, Ust, Kompakt, Japonca rirekisho): telefonda yeni eklenen alan odak kalkinca yazi boyutu digerleriyle ayni mi (#51: iOS yakinlastirma onlemi 16px kaliyordu).
Sablon veriyle birlikte verilir ve test oncesi dogrulanir (12.12: sablonsuz applyData canli kodda Modern'e donuyordu; test 5 sablonu yanlislikla Modern'de olcuyordu).
Rirekisho'da form gizlidir; orada kendi '+ satir ekle' dugmeleri ve .rk-ed hucreleri olculur. Kullanim: python3 tests/mobil_yazi.py http://localhost:8000/"""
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
        pg.evaluate("t => autoSaveManager.applyData({template: t, personalInfo:{fullname:'Ad'}, experience:[{title:'T',company:'C',duration:'2019-2023',description:'Mevcut'}], education:[{institution:'Mevcut',date:'2014-2018'}], skills:['Mevcut'], languages:[{name:'Mevcut',level:'B2'}], courses:[{title:'K',institution:'Mevcut',date:'2020'}], references:[{name:'Mevcut',position:'P',phone:'5551234567'}]})", tpl); time.sleep(1)
        f = []
        if (pg.evaluate('() => window.currentCvTemplate || ""') or '') != tpl:
            f.append('sablon uygulanmadi: ' + str(pg.evaluate('() => window.currentCvTemplate')))
        elif tpl == 'tpl-rirekisho':
            dug = pg.locator('.rk-ctrl button'); ilk = pg.locator('.rk-ed').count()
            for i in range(dug.count()):
                if dug.nth(i).inner_text().strip().startswith('+'):
                    dug.nth(i).scroll_into_view_if_needed(); dug.nth(i).tap() if MOTOR != 'firefox' else dug.nth(i).click(); time.sleep(0.4)
            eds = pg.locator('.rk-ed'); k = eds.count()
            if k <= ilk: f.append('rirekisho: satir eklenmedi')
            for j in range(ilk, k):
                el = eds.nth(j); el.scroll_into_view_if_needed(); el.tap() if MOTOR != 'firefox' else el.click(); pg.keyboard.type('Yeni', delay=5)
                eds.nth(0).tap() if MOTOR != 'firefox' else eds.nth(0).click(); time.sleep(0.2)
            kalan = pg.evaluate("() => [...document.querySelectorAll('.rk-ed')].filter(e => e.style.fontSize).length")
            yeni = pg.evaluate(f"() => [...document.querySelectorAll('.rk-ed')].slice({ilk}).map(e => getComputedStyle(e).fontSize)")
            eski = pg.evaluate(f"() => [...document.querySelectorAll('.rk-ed')].slice(1, {ilk}).map(e => getComputedStyle(e).fontSize)")
            if kalan: f.append(f'rirekisho: {kalan} hucrede satir ici yazi boyutu kaldi')
            if set(yeni) - set(eski): f.append(f'rirekisho: yeni hucre boyutu {set(yeni)} eski {set(eski)}')
            ALAN_BU = []
        else:
            ALAN_BU = ALAN
            # 12.12: yeni bos yetenek alani odak gidince de dokunulabilir genislikte kalmali (US Resume'de 0 px idi)
            pg.evaluate("() => document.getElementById('add-skill-btn').click()"); time.sleep(0.3)
            pg.evaluate("() => document.activeElement && document.activeElement.blur()"); time.sleep(0.3)
            gy = pg.evaluate("() => { const r = [...document.querySelectorAll('.skill-item')].pop().getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }")
            if gy[0] < 40 or gy[1] < 16: f.append(f'bos yetenek alani dokunulamayacak kadar kucuk: {gy}')
            pg.evaluate("() => document.getElementById('remove-skill-btn') && document.getElementById('remove-skill-btn').click()"); time.sleep(0.3)
        for btn, kap, sec in (ALAN_BU if not f else []):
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
