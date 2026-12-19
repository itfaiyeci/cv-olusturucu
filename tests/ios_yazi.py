# -*- coding: utf-8 -*-
"""iOS Safari otomatik yazi buyutmesi CV alanina uygulanmamali (18.12, canli site).
Sorun (iPhone 16 Pro Max, iOS 26.6.2; ATS deneme dalinin metin PDF testinde goruldu): 794 px genisligindeki CV 390 px ekranda gosterilirken Safari bolum basliklarini
(16 px, satir yuksekligi normal) ~24 px'e buyuttu; PDF'te basliklar 12 pt yerine 17-18 pt cikti. Canli (resimli) PDF ayni sayfadan cizildigi icin etkilenmesi beklenir.
Cozum: #cv-form icin -webkit-text-size-adjust:100% (yazi tarayicinin istedigi boyutta kalir).
Not: Chromium/Linux bu buyutmeyi yapmaz; test yalniz kuralin 11 sayfada da etkin oldugunu (hesaplanan deger) dogrular.
Gercek etki yalniz iPhone'da gorulur (elle test).
Kullanim: python3 tests/ios_yazi.py http://localhost:8000/"""
import sys
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
DILLER = ['', 'en/', 'de/', 'fr/', 'es/', 'it/', 'pt/', 'ru/', 'ar/', 'ja/', 'zh/']
HATA = []
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');}catch(e){}")
    pg = ctx.new_page()
    for d in DILLER:
        pg.goto(BASE + d, wait_until='domcontentloaded')
        v = pg.evaluate("""() => { const f = document.getElementById('cv-form'), t = f && f.querySelector('.section-title');
            if (!f || !t) return 'cv-form yok'; const c = getComputedStyle(t);
            return (c.getPropertyValue('-webkit-text-size-adjust') || c.getPropertyValue('text-size-adjust') || 'desteklenmiyor'); }""")
        ok = v.strip() == '100%'
        print(f"| {'✅' if ok else '❌'} | /{d} | baslik text-size-adjust = {v} |", flush=True)
        if not ok: HATA.append(d or 'tr')
    b.close()
print('\n' + ('tum sayfalar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)))
sys.exit(1 if HATA else 0)
