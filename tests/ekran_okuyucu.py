# -*- coding: utf-8 -*-
"""#30: 26.12 telefonda TalkBack denemesinde bulunan 5 engel, 11 dilde (erisilebilirlik agaci ve odak).
Sinir: gercek ekran okuyucunun sesini olcmez; roller, adlar, duyuru metinleri ve odak olculur."""
import os, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'; hata = 0; gecen = 0
D = 'tr en de fr es it pt ru ar zh ja'.split()
def yaz(ok, d, ad, x=''):
    global hata, gecen; hata += not ok; gecen += bool(ok)
    if not ok: print(f'| ❌ | {d} | {ad} | {x} |', flush=True)
INIT = "try{for(const k of ['popupShown','mcvKarsilama1'])localStorage.setItem(k,'true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}"
with sync_playwright() as pw:
    b = getattr(pw, os.environ.get('MCV_TARAYICI', 'chromium')).launch()
    for d in D:
        c = b.new_context(viewport={'width': 390, 'height': 844}); g = c.new_page(); g.add_init_script(INIT); g.set_default_timeout(8000)
        g.on('dialog', lambda x: x.accept())
        g.goto(BASE + ('' if d == 'tr' else d + '/'), wait_until='load'); time.sleep(1.2)
        # 1) bolum adlari baslik
        r = g.evaluate("()=>[...document.querySelectorAll('#cv-form .section-title')].map(e=>[e.getAttribute('role'),e.getAttribute('aria-level')].join())")
        yaz(r and set(r) == {'heading,3'}, d, 'bolum adlari baslik', r)
        # 2) tarih ve referans telefonu: bolum adiyla baslar, ipucu ad olarak kullanilmaz
        r = g.evaluate("""()=>[...document.querySelectorAll('#cv-form .date-input, #cv-form .reference-phone')].map(e=>{
            const t=e.closest('.section').querySelector('.section-title').textContent.trim(),a=e.getAttribute('aria-label')||'';
            return [a.startsWith(t+': ')&&a.length>t.length+2&&a!==e.getAttribute('data-hint'),a]})""")
        yaz(len(r) >= 5 and all(x[0] for x in r), d, 'tarih/telefon adi', r)
        # 3) fotograf: klavye ve ekran okuyucuyla acilan dugme
        r = g.evaluate("()=>{const e=document.getElementById('avatarText'),x=document.getElementById('delAvatar');return [e.getAttribute('role'),e.tabIndex,x.getAttribute('role'),x.tabIndex,!!(x.getAttribute('aria-label')||'').trim()]}")
        yaz(r == ['button', 0, 'button', 0, True], d, 'fotograf dugmeleri', r)
        try:
            with g.expect_file_chooser(timeout=3000): g.evaluate("document.getElementById('avatarText').focus()"); g.keyboard.press('Enter')
            yaz(True, d, 'Enter ile fotograf secimi')
        except Exception as e: yaz(False, d, 'Enter ile fotograf secimi', str(e)[:60])
        # 4) eksik alan: uyari canli bolge + odaklanan alanin adinda; yazinca kalkar
        g.evaluate("document.getElementById('sticky-pdf-btn').click()"); time.sleep(0.9)
        r = g.evaluate("()=>{const t=document.getElementById('missing-field-toast'),a=document.activeElement;return [t.getAttribute('role'),!!t.textContent&&(a.getAttribute('aria-label')||'').startsWith(t.textContent),a.getAttribute('aria-invalid')]}")
        yaz(r == ['alert', True, 'true'], d, 'eksik alan duyurusu', r)
        g.keyboard.type('Abc'); time.sleep(0.4)
        r = g.evaluate("()=>{const t=document.getElementById('missing-field-toast'),a=document.activeElement;return [(a.getAttribute('aria-label')||'').includes(t.textContent),a.hasAttribute('aria-invalid')]}")
        yaz(r == [False, False], d, 'yazinca uyari kalkar', r)
        # 5) satir ekle/sil duyurusu (sayi ile)
        m = []
        for i in ('add', 'remove'):
            g.evaluate(f"document.getElementById('{i}-education-btn').click()"); time.sleep(0.4)
            m.append(g.evaluate("()=>(document.getElementById('mcv-duyuru')||{textContent:''}).textContent"))
        yaz(m[0].rstrip().endswith('2') and m[1].rstrip().endswith('1') and m[0][:-1] != m[1][:-1], d, 'satir duyurusu', m)
        # 6) oneri kutusu dokunmadan (ekran okuyucu/klavye) kapaninca odak alana doner, kutu geri acilmaz, metin durur
        g.locator('.title-item .personal-info-value').click(); g.keyboard.insert_text('Test'); time.sleep(0.3)
        g.evaluate("()=>{window.__o=[];document.addEventListener('focusin',e=>__o.push(e.target.className))}")
        g.evaluate("document.querySelector('.mcv-help-x').click()"); time.sleep(0.6)
        r = g.evaluate("()=>[document.activeElement===document.querySelector('.title-item .personal-info-value'),__o.length,document.querySelectorAll('.mcv-help').length,document.querySelector('.title-item .personal-info-value').textContent.trim()]")
        yaz(r == [True, 1, 0, 'Test'], d, 'oneri kapaninca odak', r)
        # 7) dokunarak kapatan kullanicida davranis degismez (odak kipirdamaz: klavye kapanip acilmaz)
        g.evaluate("()=>{localStorage.removeItem('mobilcv_help_kapat');document.activeElement.blur()}"); time.sleep(0.2)
        g.locator('.title-item .personal-info-value').click(); time.sleep(0.2); g.evaluate("()=>{__o.length=0}"); g.locator('.mcv-help-x').click(); time.sleep(0.5)
        r = g.evaluate("()=>[__o.length,document.querySelectorAll('.mcv-help').length]")
        yaz(r == [0, 0], d, 'dokunarak kapatma degismedi', r)
        # 8) onizleme penceresi (29.12): pencere rolu ve adi, odak iceride, arka plan okunmaz, kopya yazi alani degil; kapaninca odak dugmeye doner
        g.evaluate("()=>{const b=document.getElementById('sticky-preview-btn');b.focus();b.click()}"); time.sleep(1.5)
        r = g.evaluate("""()=>{const k=document.querySelector('.preview-container'),x=document.getElementById('close-preview'),b=document.getElementById(k.getAttribute('aria-labelledby'));
            return [k.getAttribute('role'),k.getAttribute('aria-modal'),!!(b&&b.textContent.trim()),k.contains(document.activeElement),(x.getAttribute('aria-label')||'').length>1,
            document.querySelectorAll('#preview-content [contenteditable="true"],#preview-content [role="textbox"]').length,!!document.getElementById('cv-form').closest('[inert]'),!!k.closest('[inert]')]}""")
        yaz(r == ['dialog', 'true', True, True, True, 0, True, False], d, 'onizleme penceresi', r)
        g.wait_for_function("()=>{const e=document.querySelector('#mcv-sablon-sec');return e&&[...e.querySelectorAll('button span')].every(x=>x.textContent)&&!window.__mcvOlcIs}", timeout=15000)
        g.locator('#mcv-sablon-sec button[aria-pressed="false"]').first.click(); time.sleep(1.2)
        r = g.evaluate("()=>[document.activeElement.getAttribute('aria-pressed'),document.querySelectorAll('#preview-content [contenteditable=\"true\"]').length]")
        yaz(r == ['true', 0], d, 'sablon degisince odak secili dugmede', r)
        g.keyboard.press('Escape'); time.sleep(0.3)
        r = g.evaluate("()=>[document.activeElement.id,document.querySelectorAll('[inert]').length,document.querySelectorAll('#cv-form [contenteditable=\"true\"][role=\"textbox\"]').length>5]")
        yaz(r == ['sticky-preview-btn', 0, True], d, 'onizleme kapaninca', r)
        c.close()
    b.close()
print(f'\n{gecen}/{gecen + hata} kontrol gecti'); sys.exit(1 if hata else 0)
