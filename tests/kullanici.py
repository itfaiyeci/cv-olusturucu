# -*- coding: utf-8 -*-
"""Gercek kullanici hareketleri (12.12): klavyeyle yazma, bicimli yapistirma (XSS dahil), emoji/ozel karakter, uzun CV (11 dil, PDF+Word),
Tumunu temizle, Onizleme, yazdirma, paylasim, renk temasi, sosyal medya, bozuk/eski yedek. Kullanim: python3 tests/kullanici.py http://localhost:8000/"""
import base64, html, json, os, re, sys, time, unicodedata, zipfile
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
OUT = '/tmp/kullanici_cikti'; os.makedirs(OUT, exist_ok=True)
HATA = []
def sonuc(ad, fark):
    print(f"| {'✅' if not fark else '❌'} | {ad} | {fark[:6] if fark else ''} |", flush=True)
    if fark: HATA.append(ad)
C = '() => autoSaveManager.collectData()'
DILLER = ('tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'ja', 'zh')
def sayfa_yolu(d): return '' if d == 'tr' else d + '/'
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    def yeni(sayfa, **kw):
        ctx = b.new_context(accept_downloads=True, viewport={'width': 1280, 'height': 900}, **kw); pg = ctx.new_page(); hata = []
        pg._msj = []; pg.on('dialog', lambda d: (pg._msj.append(d.message), d.accept())); pg.on('pageerror', lambda e: hata.append('JS: ' + str(e)[:120]))
        ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}")
        pg.goto(BASE + sayfa, wait_until='load'); time.sleep(1.8); return ctx, pg, hata
    def pdf(pg, ad):
        b64 = pg.evaluate("() => generateCvPdf().then(d => d.output('datauristring').split(',')[1])")
        p = f'{OUT}/{ad}.pdf'; open(p, 'wb').write(base64.b64decode(b64)); return p
    def pdf_metin(p): return unicodedata.normalize('NFKC', re.sub(r'\s+', ' ', ' '.join(x.get_text() for x in pymupdf.open(p))))
    def docx_metin(pg):
        with pg.expect_download() as dl: pg.click('#mcv-docx-btn')
        return html.unescape(re.sub(r'<[^>]+>', '', zipfile.ZipFile(dl.value.path()).read('word/document.xml').decode('utf-8')))
    def yaz(pg, sec, metin, n=0):
        el = pg.locator(sec).nth(n); el.scroll_into_view_if_needed(); el.click(); time.sleep(0.1)
        pg.keyboard.press('Control+A') if False else None
        pg.keyboard.type(metin, delay=5); time.sleep(0.1)

    # 1) Klavyeyle yazma (tr, en, ar, ja) -> kayit, yenileme, PDF, Word
    ORNEK = {'tr': ('Çağla Şenyüz', 'İnsan Kaynakları Uzmanı', 'Örnek Lojistik A.Ş.', 'İşe alım süreçlerini yönettim.'),
             'en': ('Jane O\'Neil', 'HR Specialist', 'Acme & Sons Ltd.', 'Managed recruiting end-to-end.'),
             'ar': ('سارة أحمد', 'أخصائية موارد بشرية', 'شركة مثال', 'إدارة عمليات التوظيف.'),
             'ja': ('山田 花子', '人事担当', '株式会社サンプル', '採用業務を担当しました。')}
    for dil, (ad, unvan, sirket, acik) in ORNEK.items():
        ctx, pg, hata = yeni(sayfa_yolu(dil))
        yaz(pg, '#cv-form .name-item .editable, #cv-form [data-field="fullname"]', ad)
        yaz(pg, '#cv-form .experience-company', sirket); yaz(pg, '#experience-container .item-description', acik)
        time.sleep(2); d1 = pg.evaluate(C); pg.reload(); time.sleep(2.5); d2 = pg.evaluate(C)
        f = []
        if d2['personalInfo'].get('fullname') != ad: f.append(f"ad: {d2['personalInfo'].get('fullname')!r}")
        if (d2['experience'] or [{}])[0].get('company') != sirket: f.append(f"sirket: {(d2['experience'] or [{}])[0].get('company')!r}")
        t = pdf_metin(pdf(pg, f'klavye-{dil}'))
        for k in (ad, sirket, acik.rstrip('.。')):
            if k.replace(' ', '') not in t.replace(' ', ''): f.append(f'PDF eksik {k}')
        w = docx_metin(pg)
        for k in (ad, sirket, acik):
            if k not in w: f.append(f'Word eksik {k}')
        sonuc(f'klavyeyle yazma {dil}', f + hata); ctx.close()

    # 2) Bicimli yapistirma + XSS denemesi
    ctx, pg, hata = yeni('en/')
    el = pg.locator('#experience-container .item-description').first; el.click()
    yap_html = '<b style="color:red;font-size:40px">Kalin</b> <a href="javascript:window.__xss=1">link</a><img src=x onerror="window.__xss=2"><script>window.__xss=3</script><table><tr><td>Hucre</td></tr></table>'
    pg.evaluate("""h => { const dt = new DataTransfer(); dt.setData('text/html', h); dt.setData('text/plain', 'Kalin link Hucre');
        document.activeElement.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true})); }""", yap_html)
    time.sleep(1); ic = el.inner_html(); xss = pg.evaluate('() => window.__xss')
    f = []
    if re.search(r'<(b|a|img|script|table|span style)', ic, re.I): f.append('etiket kaldi: ' + ic[:80])
    if xss: f.append(f'XSS calisti {xss}')
    if 'Kalin' not in el.inner_text(): f.append('metin yok')
    sonuc('bicimli yapistirma (HTML, XSS)', f + hata); ctx.close()

    # 3) Emoji ve ozel karakterler
    OZEL = 'Zoë Ñuñez-Łukasz ß «quote» “x” ‘y’ — & <b>tag</b> 😀👍 ①'
    ctx, pg, hata = yeni('en/')
    pg.evaluate('d => autoSaveManager.applyData(d)', {"personalInfo": {"fullname": "Test Kisi"}, "experience": [{"title": "T", "company": "C", "duration": "2019-2023", "description": OZEL}]}); time.sleep(1.5)
    f = []
    try:
        t = pdf_metin(pdf(pg, 'ozel'))
        for k in ('Zoë', 'Ñuñez-Łukasz', 'ß', '«quote»', '<b>tag</b>'):
            if k not in t: f.append(f'PDF eksik {k}')
    except Exception as e: f.append(f'PDF hata {str(e)[:80]}')
    w = docx_metin(pg)
    for k in ('Zoë', 'Ñuñez-Łukasz', '&lt;b&gt;tag' if False else 'tag', '😀'):
        if k not in w: f.append(f'Word eksik {k}')
    sonuc('emoji ve ozel karakterler', f + hata); ctx.close()

    # 4) Uzun CV, 11 dil: tum aciklamalar PDF ve Word'de
    for dil in DILLER:
        ctx, pg, hata = yeni(sayfa_yolu(dil))
        isler = [{"title": f"Unvan {i}", "company": f"Firma{i}X", "duration": "2010-2012" if dil != 'ja' else '2010/04-2012/03',
                  "description": f"Aciklama{i}Z " + ("Uzun metin parcasi. " * 45)} for i in range(1, 6)]
        pg.evaluate('d => autoSaveManager.applyData(d)', {"personalInfo": {"fullname": "Uzun Cv"}, "about": "Ozet " * 60, "experience": isler,
                     "education": [{"institution": f"Okul{i}Y", "date": "2000-2004"} for i in range(1, 4)], "skills": [f"Beceri{i}" for i in range(1, 11)]}); time.sleep(2)
        f = []
        try:
            p = pdf(pg, f'uzun-{dil}'); t = pdf_metin(p).replace(' ', ''); n = len(pymupdf.open(p))
            eks = [k for k in [f'Firma{i}X' for i in range(1, 6)] + [f'Aciklama{i}Z' for i in range(1, 6)] + [f'Okul{i}Y' for i in range(1, 4)] + ['Beceri10'] if k not in t]
            if eks: f.append(f'PDF eksik {eks[:4]}')
            if n < 2: f.append(f'{n} sayfa')
        except Exception as e: f.append(f'PDF hata {str(e)[:80]}')
        w = docx_metin(pg).replace(' ', '')
        eks = [k for k in [f'Aciklama{i}Z' for i in range(1, 6)] + ['Beceri10'] if k not in w]
        if eks: f.append(f'Word eksik {eks[:4]}')
        sonuc(f'uzun CV {dil} ({n if "n" in dir() else "?"} sayfa)', f + hata); ctx.close()

    # 5) Tumunu temizle
    ctx, pg, hata = yeni('en/')
    pg.evaluate('d => autoSaveManager.applyData(d)', {"personalInfo": {"fullname": "Silinecek Kisi"}, "experience": [{"title": "T", "company": "Silinecek Firma"}]}); time.sleep(2)
    pg.click('#clear-all'); time.sleep(1.5)
    d1 = pg.evaluate(C); pg.reload(); time.sleep(2.5); d2 = pg.evaluate(C)
    f = [x for x in ('Silinecek' in json.dumps(d1, ensure_ascii=False) and 'temizlemeden sonra veri duruyor', 'Silinecek' in json.dumps(d2, ensure_ascii=False) and 'yenilemede veri geri geldi') if x]
    sonuc('Tumunu temizle', f + hata); ctx.close()

    # 6) Onizleme ve yazdirma
    ctx, pg, hata = yeni('en/')
    pg.evaluate('d => autoSaveManager.applyData(d)', {"personalInfo": {"fullname": "Onizleme Kisi"}, "experience": [{"title": "T", "company": "Onizleme Firma"}]}); time.sleep(1.5)
    pg.click('#preview-cv'); time.sleep(2.5)
    acik = pg.locator('#preview-overlay').is_visible(); icerik = pg.inner_text('#preview-content') if acik else ''
    pg.locator('#close-preview').click() if acik else None; time.sleep(0.5)
    kapandi = not pg.locator('#preview-overlay').is_visible()
    f = ([] if acik else ['onizleme acilmadi']) + ([] if 'Onizleme Firma' in icerik or pg.locator('#preview-content img, #preview-content canvas').count() else ['onizlemede CV yok']) + ([] if kapandi else ['kapanmadi'])
    sonuc('Onizleme', f + hata)
    if MOTOR == 'chromium':
        pg.emulate_media(media='print'); pg.pdf(path=f'{OUT}/yazdir.pdf'); t = pdf_metin(f'{OUT}/yazdir.pdf')
        f = ([] if 'Onizleme Firma' in t else ['yazdirmada CV yok']) + (['yazdirmada arac dugmeleri var'] if re.search(r'Clear All|Download PDF|Preview', t) else [])
        sonuc('Tarayicidan yazdir (Ctrl+P)', f)
    ctx.close()

    # 7) Paylasim: dosya paylasimi desteklenmiyorsa PDF iner ve sayfanin dilinde aciklama cikar
    f = []
    for dil in DILLER:
        ctx, pg, hata = yeni(sayfa_yolu(dil)); msj = pg._msj
        pg.evaluate("() => { try { Object.defineProperty(navigator, 'canShare', {value: undefined}); Object.defineProperty(navigator, 'share', {value: undefined}); } catch(e) {} }")
        try:
            with pg.expect_download(timeout=20000) as dl: pg.click('#share-cv')
            indi = dl.value.suggested_filename
        except Exception: indi = None
        time.sleep(0.8)
        if not indi: f.append(f'{dil}: PDF inmedi')
        if dil != 'tr' and any(re.search(r'tarayıcıda|indirildi|oluştu', m) for m in msj): f.append(f'{dil}: Turkce mesaj {msj[:1]}')
        f += [f'{dil}: {h}' for h in hata]; ctx.close()
    sonuc('paylas dugmesi (11 dil, paylasim desteklenmeyen tarayici)', f)

    # 8) Renk temasi: PDF'te degisir, yenilemede kalir
    ctx, pg, hata = yeni('en/')
    pg.evaluate('d => autoSaveManager.applyData(d)', {"personalInfo": {"fullname": "Tema Kisi"}, "experience": [{"title": "T", "company": "Tema Firma"}]}); time.sleep(1.5)
    renkler = {}; f = []
    for th in ('', 'theme-mono', 'theme-emerald', 'theme-executive'):
        pg.locator(f'#theme-options [data-theme="{th}"]').click(); time.sleep(0.8)
        p = pdf(pg, f'tema-{th or "mavi"}'); pix = pymupdf.open(p)[0].get_pixmap(dpi=30)
        renkler[th] = pix.samples[:]
    if len(set(renkler.values())) < 4: f.append('temalarda PDF ayni')
    pg.reload(); time.sleep(2.5)
    if pg.evaluate("() => document.querySelector('#theme-options .active')?.getAttribute('data-theme')") != 'theme-executive': f.append('tema yenilemede kalmadi')
    sonuc('renk temasi', f + hata); ctx.close()

    # 9) Sosyal medya PDF'te (metin + tiklanir baglanti)
    ctx, pg, hata = yeni('en/')
    pg.evaluate('d => autoSaveManager.applyData(d)', {"personalInfo": {"fullname": "Sosyal Kisi"}, "socialMedia": {"linkedin": "linkedin.com/in/sosyalkisi", "github": "github.com/sosyalkisi"}}); time.sleep(1.5)
    p = pdf(pg, 'sosyal'); d = pymupdf.open(p); t = pdf_metin(p); links = [l.get('uri') for l in d[0].get_links()]
    f = ([] if 'linkedin.com/in/sosyalkisi' in t else ['PDF metninde LinkedIn yok'])
    print('   not: PDF\'te tiklanir LinkedIn baglantisi', 'var' if any('linkedin' in (u or '') for u in links) else 'yok (iyilestirme)')
    sonuc('sosyal medya PDF', f + hata); ctx.close()

    # 10) Bozuk ve eski yedek
    for ad, icerik in (('bozuk json', '{"personalInfo": {"fullname": "X"'), ('baska dosya', 'Merhaba bu bir metin dosyasi'),
                       ('eski surum (eksik alanlar)', json.dumps({"personalInfo": {"fullname": "Eski Yedek"}, "skills": "Excel, Word"})),
                       ('cok buyuk deger', json.dumps({"personalInfo": {"fullname": "B" * 200000}}))):
        ctx, pg, hata = yeni('en/')
        pg.evaluate('d => autoSaveManager.applyData(d)', {"personalInfo": {"fullname": "Mevcut Kisi"}, "experience": [{"title": "T", "company": "Mevcut Firma"}]}); time.sleep(2)
        yol = f'{OUT}/yedek-{ad.split()[0]}.json'; open(yol, 'w', encoding='utf-8').write(icerik)
        pg.set_input_files('#import-data-input', yol); time.sleep(2.5)
        d = pg.evaluate(C); s = json.dumps(d, ensure_ascii=False); f = []
        if ad in ('bozuk json', 'baska dosya') and 'Mevcut Firma' not in s: f.append('mevcut CV bozuldu')
        if ad.startswith('eski') and d['personalInfo'].get('fullname') != 'Eski Yedek': f.append('eski yedek yuklenmedi')
        sonuc(f'yedek: {ad}', f + hata); ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
