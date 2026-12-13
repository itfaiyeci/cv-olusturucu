# -*- coding: utf-8 -*-
"""Arapca CV sagdan sola (13.12). Onceden yalniz metin sagdan soladi; basliklar/etiketler solda, icerik sagda kaliyordu.
5 sablon (ekran + PDF + Word) ve telefon:
  - #cv-form sagdan sola, bolum basliklari saga dayali, etiket degerin saginda, Modern kenar sutunu sagda
  - referans cizgisi sagda (US Resume'de cizgi yok), Modern sutun cizgisi kenar sutununun solunda
  - "2021 - حتى الآن" sagdan sola (2021 sagda); "2018 - 2021" ve telefon soldan saga
  - PDF metninde tum alanlar; Word'de paragraflar bidi, telefon soldan saga gomulu (+971 basta)
  - telefonda kaydirma kutusu sagdan sola, ipucu "solda" der ve dokununca sola kaydirir
  - Ingilizce sayfa soldan saga kalir (degisiklik yalniz Arapca)
Kullanim: python3 tests/arapca_yon.py http://localhost:8000/"""
import base64, os, re, sys, time, unicodedata, zipfile, io
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
D = {'personalInfo': {'fullname': 'سارة أحمد', 'profession': 'أخصائية موارد بشرية', 'phone': '+971 50 123 4567', 'email': 'sara@example.com', 'address': 'دبي', 'birth-date': '1990-05-12'},
     'socialMedia': {'linkedin': 'linkedin.com/in/sara'},
     'about': 'ست سنوات في التوظيف وعمليات الموارد البشرية.',
     'experience': [{'title': 'أخصائية موارد بشرية', 'company': 'شركة النور', 'duration': '2021 - حتى الآن', 'description': 'إدارة التوظيف.'},
                    {'title': 'مساعدة موارد بشرية', 'company': 'مجموعة بيتا', 'duration': '2018 - 2021', 'description': 'دعم الرواتب.'}],
     'education': [{'institution': 'جامعة القاهرة', 'date': '2014 - 2018'}],
     'courses': [{'title': 'CIPD Level 5', 'institution': 'CIPD', 'date': '2020'}],
     'skills': ['التوظيف', 'Excel'], 'references': [{'name': 'John Smith', 'position': 'HR Director', 'phone': '+1 555 987 6543'}],
     'languages': [{'name': 'العربية', 'level': 'اللغة الأم'}], 'language': 'ar'}
ALAN = ['سارة أحمد', 'sara@example.com', 'جامعة القاهرة', 'شركة النور', 'مجموعة بيتا', 'CIPD Level 5', 'John Smith', 'العربية', 'linkedin.com/in/sara']
INIT = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
OLC = """() => {
  const f = document.getElementById('cv-form'), r = {};
  function x(el, sub) { const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) { const i = n.textContent.indexOf(sub); if (i >= 0) { const g = document.createRange(); g.setStart(n, i); g.setEnd(n, i + sub.length); return g.getBoundingClientRect().left; } } return null; }
  r.yon = getComputedStyle(f).direction;
  r.baslik = [...f.querySelectorAll('.section-title')].filter(e => e.offsetParent).map(e => { const b = e.getBoundingClientRect(), t = document.createRange(); t.selectNodeContents(e); const q = t.getBoundingClientRect(); return [Math.round(b.right - q.right), Math.round(q.left - b.left)]; });
  r.etiket = [...f.querySelectorAll('.personal-info-item')].filter(e => e.offsetParent && e.querySelector('.personal-info-label') && e.querySelector('.personal-info-value')).map(e => {
    const l = e.querySelector('.personal-info-label').getBoundingClientRect(), v = e.querySelector('.personal-info-value').getBoundingClientRect();
    return Math.abs(l.top - v.top) < 6 ? (l.left > v.left ? 'sag' : 'sol') : 'alt'; });
  const lc = f.querySelector('.left-column'), rc = f.querySelector('.right-column');
  r.sutun = (lc && rc) ? (lc.getBoundingClientRect().left > rc.getBoundingClientRect().left ? 'sag' : 'sol') : null;
  const ref = f.querySelector('.reference-item'); const rs = getComputedStyle(ref); r.refCizgi = [parseFloat(rs.borderLeftWidth), parseFloat(rs.borderRightWidth)];
  const ls = getComputedStyle(lc); r.sutunCizgi = [parseFloat(ls.borderLeftWidth), parseFloat(ls.borderRightWidth)];
  const d = [...f.querySelectorAll('.date-input')].find(e => e.textContent.includes('حتى')), d2 = [...f.querySelectorAll('.date-input')].find(e => e.textContent.includes('2018') && e.textContent.includes('2021'));
  r.sure = [x(d, '2021'), x(d, 'حتى')]; r.aralik = [x(d2, '2018'), x(d2, '2021')];
  const ph = f.querySelector('[data-field="phone"] .personal-info-value'); r.tel = [x(ph, '+971'), x(ph, '4567')];
  return r; }"""
def norm(t): return re.sub(r'\s+', '', unicodedata.normalize('NFKC', t))
HATA = []
def sonuc(ad, f):
    print(f"| {'✅' if not f else '❌'} | {ad} | {f} |", flush=True)
    if f: HATA.append(ad)
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for tpl in ('', 'tpl-classic', 'tpl-resume', 'tpl-top', 'tpl-compact'):
        ctx = b.new_context(viewport={'width': 1280, 'height': 1000}, accept_downloads=True); hata = []
        ctx.add_init_script(INIT)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: hata.append(str(e)[:80])); pg.goto(BASE + 'ar/'); time.sleep(1.5)
        pg.evaluate('d => autoSaveManager.applyData(d)', dict(D, template=tpl)); time.sleep(1)
        r = pg.evaluate(OLC); f = []
        if r['yon'] != 'rtl': f.append('form yonu ' + r['yon'])
        if any(s > 3 for s, _ in r['baslik']) or not r['baslik']: f.append(f"baslik saga dayali degil {r['baslik']}")
        if 'sol' in r['etiket']: f.append(f"etiket degerin solunda {r['etiket']}")
        if tpl == '' and r['sutun'] != 'sag': f.append('Modern kenar sutunu solda')
        if tpl == '' and not (r['sutunCizgi'][0] > 0 and r['sutunCizgi'][1] == 0): f.append(f"sutun cizgisi {r['sutunCizgi']}")
        if tpl != 'tpl-resume' and not (r['refCizgi'][1] > 0 and r['refCizgi'][0] == 0): f.append(f"referans cizgisi {r['refCizgi']}")
        if not (r['sure'][0] > r['sure'][1]): f.append(f"'2021 - حتى الآن' sirasi {r['sure']}")
        if not (r['aralik'][0] < r['aralik'][1]): f.append(f"'2018 - 2021' sirasi {r['aralik']}")
        if not (r['tel'][0] < r['tel'][1]): f.append(f"telefon sirasi {r['tel']}")
        pdf = pymupdf.open(stream=base64.b64decode(pg.evaluate("() => generateCvPdf().then(d => d.output('datauristring').split(',')[1])")))
        t = ''.join(p.get_text() for p in pdf); eks = [a for a in ALAN if norm(a) not in norm(t) and norm(a) not in norm(t[::-1])]
        if eks: f.append(f'PDF metninde eksik {eks}')
        with pg.expect_download() as dl: pg.click('#mcv-docx-btn')
        x = zipfile.ZipFile(dl.value.path()).read('word/document.xml').decode('utf-8')
        if x.count('<w:bidi/>') < 5: f.append('Word paragraflari bidi degil')
        if '\u202a+971 50 123 4567\u202c' not in x: f.append('Word telefonu soldan saga gomulu degil')
        if tpl != 'tpl-resume' and '\u202a1990-05-12\u202c' not in x: f.append('Word dogum tarihi soldan saga gomulu degil')  # US Resume dogum tarihini bilerek yazmaz
        sonuc(f'ar {tpl or "modern"}: ekran + PDF + Word', f + hata)
        ctx.close()
    # Telefon: kaydirma kutusu ve ipucu
    for tpl in ('', 'tpl-classic'):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=MOTOR != 'firefox', has_touch=True)
        ctx.add_init_script(INIT)
        pg = ctx.new_page(); pg.goto(BASE + 'ar/'); time.sleep(1.5)
        pg.evaluate('d => autoSaveManager.applyData(d)', dict(D, template=tpl)); time.sleep(1.2)
        pg.evaluate("() => localStorage.removeItem('mobilcv_swipe_seen')"); pg.reload(); time.sleep(2)
        sc = "document.getElementById('cv-form').parentElement"
        r = pg.evaluate(f"() => [getComputedStyle({sc}).direction, {sc}.scrollWidth > {sc}.clientWidth, document.getElementById('swipe-hint').textContent]")
        f = []
        if r[0] != 'rtl': f.append('kaydirma kutusu ' + r[0])
        if 'اليسار' not in r[2]: f.append('ipucu metni ' + r[2])
        pg.evaluate(f"() => {{ {sc}.scrollLeft = 0; }}")
        hint = pg.locator('#swipe-hint')
        if hint.is_visible():
            hint.click(); time.sleep(1)
            if pg.evaluate(f"() => {sc}.scrollLeft") >= 0: f.append('ipucu sola kaydirmadi')
        # Onizleme penceresi: sagdan sola, ad ekranda, kapatma dugmesi solda (13.12)
        pg.evaluate("() => document.getElementById('preview-cv').click()"); time.sleep(1.2)
        o = pg.evaluate("""() => { const c = document.querySelector('.preview-container'), a = document.querySelector('#preview-content .name-item .editable').getBoundingClientRect(),
            k = document.querySelector('.preview-container .close-preview').getBoundingClientRect(), cr = c.getBoundingClientRect();
            return [getComputedStyle(c).direction, a.right > 0 && a.right <= innerWidth + 1, k.left - cr.left < cr.right - k.right]; }""")
        if o[0] != 'rtl': f.append('onizleme ' + o[0])
        if not o[1]: f.append('onizlemede ad ekran disinda')
        if not o[2]: f.append('onizleme kapatma dugmesi sagda')
        sonuc(f'ar telefon {tpl or "modern"}: kaydirma ve onizleme sagdan sola', f)
        ctx.close()
    # Ingilizce degismez
    ctx = b.new_context(viewport={'width': 1280, 'height': 1000}); ctx.add_init_script(INIT)
    pg = ctx.new_page(); pg.goto(BASE + 'en/'); time.sleep(1.5)
    pg.evaluate('d => autoSaveManager.applyData(d)', dict(D, template='', language='en')); time.sleep(1)
    r = pg.evaluate(OLC); f = []
    if r['yon'] != 'ltr': f.append('form yonu ' + r['yon'])
    if r['sutun'] != 'sol': f.append('kenar sutunu sagda')
    if 'sag' in r['etiket']: f.append('etiket sagda')
    sonuc('en modern: soldan saga kaldi', f)
    ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
