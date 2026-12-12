# -*- coding: utf-8 -*-
"""Kayit kaliciligi (+ yuklemede odak kalmamasi): 11 dilde form doldurulur, kaydedilir, sayfa yenilenir; yuklenen veri kaydedilenle ayni olmali.
12.12: TR disindaki 10 dilde tarihler (egitim, is, proje, kurs) yenilemede siliniyordu (kayittan yuklenen alan 'bos'
isaretli kaliyor, dil cevirisi onu ipucu metniyle eziyordu). Kullanim: python3 tests/kalicilik.py http://localhost:8000/ [chromium|webkit]"""
import json, os, sys, time
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = sys.argv[2] if len(sys.argv) > 2 else os.environ.get('MCV_TARAYICI', 'chromium')
INIT = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}"
V = {"personalInfo": {"fullname": "Test Kisi", "profession": "Uzman", "phone": "5551234567", "email": "a@example.com", "address": "Ankara"},
     "about": "Ozet metni.", "experience": [{"title": "Unvan", "company": "Firma", "duration": "2018-2021", "description": "Aciklama"}],
     "education": [{"institution": "Universite", "date": "2014-2018"}],
     "projects": [{"title": "Proje", "tech": "Python", "date": "2020", "description": "Proje aciklama", "link": "example.com"}],
     "courses": [{"title": "Kurs", "institution": "Kurum", "date": "2019"}], "skills": ["Excel", "Word"],
     "references": [{"name": "Ref Ad", "position": "Mudur", "phone": "5559876543"}], "languages": [{"name": "Ingilizce", "level": "B2"}]}
ALAN = ['personalInfo', 'about', 'experience', 'education', 'projects', 'courses', 'skills', 'references', 'languages']
hatalar = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'ja', 'zh'):
        ctx = b.new_context(); ctx.add_init_script(INIT); pg = ctx.new_page()
        pg.goto(BASE + ('' if dil == 'tr' else dil + '/'), wait_until='load'); time.sleep(1.5)
        v = json.loads(json.dumps(V))
        if dil == 'ja':
            v['experience'][0]['duration'] = '2018/04-2021/03'; v['education'][0]['date'] = '2014/04-2018/03'
        pg.evaluate('d => autoSaveManager.applyData(d)', v); time.sleep(2.5)
        pg.evaluate('() => autoSaveManager.saveAllData()')
        once = pg.evaluate('() => autoSaveManager.collectData()')
        pg.reload(wait_until='load'); time.sleep(2.5)
        sonra = pg.evaluate('() => autoSaveManager.collectData()')
        odak = pg.evaluate("() => { const a = document.activeElement; return a && a.closest && a.closest('#cv-form') ? a.className : '' }")
        fark = [k for k in ALAN if json.dumps(once.get(k), sort_keys=True) != json.dumps(sonra.get(k), sort_keys=True)]
        if odak: fark.append('odak:' + odak)  # 12.12: yuklemede son yetenek odakta kaliyordu (telefonda klavye acilir)
        ok = not fark
        print(f"| {'✅' if ok else '❌'} | {dil} | yenileme sonrasi farkli alan: {fark} " + (f"| once {[once.get(k) for k in fark]} sonra {[sonra.get(k) for k in fark]}" if fark else '') + " |")
        if not ok: hatalar.append(dil)
        ctx.close()
    b.close()
print(f"\n{11 - len(hatalar)}/11 dil gecti ({MOTOR})")
sys.exit(1 if hatalar else 0)
