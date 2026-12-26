# -*- coding: utf-8 -*-
"""#62: her dil sayfasinin ham HTML'inde 11 dile duz <a href> baglantisi (JS calistirmayan arama motorlari icin).
Ayrica: CV yazarken baglantiya basinca uyari cikmaz, son yazilan ve fotograf kaybolmaz."""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gorunum_veri as G
from playwright.sync_api import sync_playwright
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = 'tr en de fr es it pt ru ar zh ja'.split(); hata = []
for d in D:
    s = open(os.path.join(KOK, '' if d == 'tr' else d, 'index.html'), encoding='utf-8').read()
    n = re.findall(r'<nav data-dil-baglanti.*?</nav>', s, re.S)
    if len(n) != 1: hata.append((d, 'nav sayisi', len(n))); continue
    a = re.findall(r'<a href="([^"]+)" hreflang="(\w+)" lang="(\w+)"( aria-current="page")?', n[0])
    for (h, x, l, c), b in zip(a, D):
        if h != 'https://www.mobilcv.com/' + ('' if b == 'tr' else b + '/') or x != b or l != b or bool(c) != (b == d): hata.append((d, b, h, c))
    if len(a) != 11: hata.append((d, 'baglanti sayisi', len(a)))
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
OKU = "()=>{const d=autoSaveManager.collectData();return [d.personalInfo.fullname,(d.about||'').endsWith(' SONEK'),d.experience.length,!!d.photo,document.documentElement.lang]}"
with sync_playwright() as pw:
    b = getattr(pw, os.environ.get('MCV_TARAYICI', 'chromium')).launch()
    for d, y in (('tr', 'de'), ('ar', 'ja'), ('en', 'tr')):
        v = G.tam(d, 2, True); v['language'] = d; c = b.new_context(viewport={'width': 390, 'height': 800}); g = c.new_page(); uyari = []
        g.on('dialog', lambda x: (uyari.append(x.type), x.accept()))
        g.add_init_script("try{if(!localStorage.getItem('t0')){for(const k of ['t0','popupShown','mcvKarsilama1','mobilcv_tpl_chosen'])localStorage.setItem(k,k=='t0'||k=='mobilcv_tpl_chosen'?'1':'true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_data'," + json.dumps(json.dumps(v)) + ")}}catch(e){}")
        g.goto(BASE + ('' if d == 'tr' else d + '/')); time.sleep(2)
        g.evaluate("()=>{const t=document.getElementById('about-text');t.focus();if('value' in t)t.value+=' SONEK';else t.append(' SONEK');t.dispatchEvent(new Event('input',{bubbles:true}))}")
        bek = g.evaluate(OKU); g.locator(f'[data-dil-baglanti] a[hreflang={y}]').click(); time.sleep(4); r = g.evaluate(OKU)
        if uyari or r != bek[:4] + [y] or not r[1] or not r[3]: hata.append((d, y, r, uyari))
        print('|', d, '->', y, '|', r, uyari, '|'); c.close()
    b.close()
for h in hata: print('| ❌ |', h)
print('SONUC:', 'GECTI' if not hata else f'{len(hata)} HATA'); sys.exit(1 if hata else 0)
