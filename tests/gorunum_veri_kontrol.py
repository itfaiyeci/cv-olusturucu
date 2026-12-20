# -*- coding: utf-8 -*-
"""#52 tugla 1: gorunum_veri.py icerigi sitenin kendi koduyla yuklenince hicbir alan kaybolmuyor mu?
11 dil x {tam 5 kayit + foto, zorunlu (deneyimli/deneyimsiz)}: sayfa /<dil>/ acilir, autoSaveManager.applyData(veri) -> collectData() ile geri okunur,
alan alan karsilastirilir (bosluklar normallestirilir). Ayrica her bolumde 5 kayit, 11 dilde ayni yapi, cizim foto yuklendi mi.
Kullanim: python3 tests/gorunum_veri_kontrol.py http://localhost:8000/"""
import os, sys, time, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import gorunum_veri as G
import kisa_veri as KV
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
BOLUM = ('experience', 'education', 'projects', 'courses', 'skills', 'references', 'languages')
n = lambda s: re.sub(r'\s+', ' ', s or '').strip()

def kontrol(ad, kosul, ayrinti=''):
    print(f"| {'✅' if kosul else '❌'} | {ad} | {ayrinti} |", flush=True)
    if not kosul: HATA.append(ad)

def fark(gir, cik):
    f = []
    for k, v in gir['personalInfo'].items():
        if n(cik.get('personalInfo', {}).get(k)) != n(v): f.append(f'personalInfo.{k}: {cik.get("personalInfo", {}).get(k)!r}')
    if n(cik.get('about')) != n(gir['about']): f.append('about')
    for b in BOLUM:
        g, c = gir[b], cik.get(b) or []
        if len(g) != len(c): f.append(f'{b}: {len(g)} girdi, {len(c)} okundu'); continue
        for i, (x, y) in enumerate(zip(g, c)):
            if isinstance(x, str):
                if n(x) != n(y): f.append(f'{b}[{i}]: {y!r}')
            else:
                for k, v in x.items():
                    if n(v) != n(y.get(k)): f.append(f'{b}[{i}].{k}: {y.get(k)!r}')
    for k, v in gir['socialMedia'].items():
        if n((cik.get('socialMedia') or {}).get(k)) != n(v): f.append(f'socialMedia.{k}')
    if gir.get('photo') and cik.get('photo') != gir['photo']: f.append('photo yuklenmedi')
    return f

# 1) Yapi (tarayicisiz): her dilde her bolumde 5 kayit, bos alan yok (baglanti/dogum/ehliyet/sosyal haric)
for d in G.DILLER:
    t = G.tam(d); say = {b: len(t[b]) for b in BOLUM}
    bos = [f'{b}[{i}].{k}' for b in BOLUM if b != 'skills' for i, x in enumerate(t[b]) for k, v in x.items() if not n(v) and k != 'link']
    kontrol(f'{d}: yapi', say == {b_: min(5, G.SINIR[b_]) for b_ in BOLUM} and not bos, f'{say} bos={bos[:3]}')
kontrol('11 dil', len(G.DILLER) == 11 and set(G.DILLER) == {'tr', 'en', 'de', 'fr', 'es', 'it', 'pt', 'ru', 'ar', 'zh', 'ja'}, ','.join(G.DILLER))

# 2) Gidis-donus (sitenin kodu)
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for d in G.DILLER:
        for ad, veri in (('tam+foto', G.tam(d, foto_ile=True)), ('zorunlu', G.zorunlu(d)), ('zorunlu-deneyimsiz', G.zorunlu(d, deneyimli=False)), ('kisa', KV.kisa(d))):
            ctx = b.new_context(viewport={'width': 1280, 'height': 900})
            ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
            pg = ctx.new_page(); pg.on('dialog', lambda x: x.accept())
            pg.goto(BASE + ('' if d == 'tr' else d + '/')); time.sleep(1.5)
            pg.evaluate('v => autoSaveManager.applyData(v)', veri); time.sleep(0.8)
            cik = pg.evaluate('() => autoSaveManager.collectData()')
            f = fark(veri, cik)
            yer = pg.evaluate("() => location.pathname")
            kontrol(f'{d} {ad}: alanlar eksiksiz geri okundu', not f and yer.rstrip('/').endswith('' if d == 'tr' else d), f'{yer} ' + '; '.join(f[:4]))
            ctx.close()
    b.close()

print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}")
sys.exit(1 if HATA else 0)
