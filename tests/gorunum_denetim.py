# -*- coding: utf-8 -*-
"""#52 gorunum denetimi. 11 dil x 5 sablon x 8 durum + sayfa siniri (dolum) + ja Rirekisho (3 durum).
26.12 DUZELTME: onceki surum ayni sayfada applyData'yi ust uste cagiriyordu; applyData yalniz dolu alanlari yazdigi icin onceki CV'nin
bilgileri kaliyor, 'zorunlu' durumu gercekte dolu CV'yi siniyordu. Artik her durum, kullanicidaki gibi, kayittan TEMIZ yuklenir.
Durumlar: tam5, zorunlu (deneyimsiz), zorunlu+deneyim, tek kayit, uzun metin; tam5/zorunlu/tek ayrica fotografli.
Hata sayilanlar (test kirmizi olur):
- ekranda tasan duzenlenebilir alan; sayfa disina tasan yazi; sayfa sonunda yalniz kalan bolum basligi; bos sayfa,
- 'zorunlu' durumlarin 1 sayfayi asmasi (bos bolum boslugu, #19 dersi),
- fotograf: verilip PDF'te olmamasi, verilmeyip olmasi, ustune yazi binmesi (ABD sablonu bilerek fotografsiz),
- formdaki bir kelimenin PDF'te bulunmamasi (ar haric: PDF metni gorsel sirada).
Dolum (MCV_DOLUM=1): kayitlar birer birer eklenir; sayfa sinirinin iki yaninda ayni denetimler yapilir (tr, de, ja).
Kullanim: python3 tests/gorunum_denetim.py http://localhost:8000/   |   MCV_DIL=tr,de ile yalniz o diller"""
import time, base64, sys, json, re, os, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gorunum_veri as G
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium'); KAYIT = os.environ.get('MCV_PDF_KLASOR')
DILLER = os.environ.get('MCV_DIL', 'tr,en,de,fr,es,it,pt,ru,ar,zh,ja').split(',')
SAB = [('tpl-classic', 'Klasik'), ('tpl-top', 'Standart'), ('tpl-compact', 'Kompakt'), ('tpl-resume', 'ABD'), ('', 'Modern')]
def uzun(dil):
    v = G.tam(dil, 1); p = v['personalInfo']
    p['fullname'] = (p['fullname'] + ' ') * 3; p['profession'] = (p['profession'] + ' / ') * 4
    v['experience'][0]['description'] = (v['experience'][0]['description'] + ' ') * 8
    return v
SEN = [('tam5', lambda d: G.tam(d, 5)), ('zorunlu', lambda d: G.zorunlu(d, False)), ('zorunlu+deneyim', lambda d: G.zorunlu(d, True)),
       ('tek', lambda d: G.tam(d, 1)), ('uzun', uzun), ('tam5+foto', lambda d: G.tam(d, 5, True)),
       ('zorunlu+foto', lambda d: G.zorunlu(d, False, True)), ('tek+foto', lambda d: G.tam(d, 1, True))]
N = lambda s: re.sub(r'\s+', ' ', s).strip().lower()
S = lambda s: re.sub(r'[\s\u200b\u00ad-]+', '', unicodedata.normalize('NFKC', s)).lower()
INIT = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
bulgu, sayi = [], 0

def yukle(ctx, dil, v):
    """Kullanicidaki gibi: kayit cihazda, sayfa bastan acilir."""
    v = json.loads(json.dumps(v)); v['language'] = dil
    pg = ctx.new_page(); url = BASE + ('' if dil == 'tr' else dil + '/')
    pg.add_init_script("try{localStorage.setItem('mobilcv_data'," + json.dumps(json.dumps(v)) + ")}catch(e){}")
    pg.goto(url); pg.wait_for_function('()=>window.autoSaveManager&&window.applyCvTemplate'); time.sleep(1.6)
    return pg

def denetle(pg, dil, s, ad, sad, foto, zor):
    global sayi
    pg.evaluate('t=>window.applyCvTemplate(t)', s); time.sleep(0.5); sayi += 1
    etk = f'{dil} {ad} {sad}'
    bas = [N(x) for x in pg.evaluate("()=>[...document.querySelectorAll('.section-title')].filter(e=>e.offsetParent&&(e.innerText||'').trim()).map(e=>e.innerText.trim())")]
    tas = pg.evaluate("()=>[...document.querySelectorAll('#cv-content [contenteditable], .cv-container [contenteditable]')].filter(e=>e.offsetParent&&e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).overflowX!=='visible').map(e=>e.className.split(' ')[0]).slice(0,5)")
    if tas: bulgu.append((etk, 'ekranda tasma', tas))
    raw = base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])"))
    if KAYIT: open(os.path.join(KAYIT, etk.replace(' ', '_') + '.pdf'), 'wb').write(raw)
    doc = pymupdf.open(stream=raw, filetype='pdf'); sp = []
    for p in doc:
        sp.append([(x['bbox'], x['text']) for bl in p.get_text('dict')['blocks'] for l in bl.get('lines', []) for x in l['spans'] if x['text'].strip()])
    if zor and len(doc) > 1: bulgu.append((etk, 'zorunlu alanlar 1 sayfayi asti', len(doc)))
    # fotograf: 40-200 pt genisliginde, dikey oranli resim (sosyal simge ve kenar cubugu zemini haric)
    fo = [q['bbox'] for q in doc[0].get_image_info() if 40 < q['bbox'][2] - q['bbox'][0] < 200 and q['bbox'][3] - q['bbox'][1] < 260]
    if foto and s != 'tpl-resume' and not fo: bulgu.append((etk, 'fotograf PDF\'te yok', ''))
    if fo and (not foto or s == 'tpl-resume'): bulgu.append((etk, 'beklenmeyen fotograf', [round(z) for z in fo[0]]))
    for q in fo:
        u = [t for x, t in sp[0] if x[0] < q[2] - 2 and x[2] > q[0] + 2 and x[1] < q[3] - 2 and x[3] > q[1] + 2]
        if u: bulgu.append((etk, 'fotograf ustunde yazi', u[:2]))
    for i, p in enumerate(doc):
        W, H = p.rect.width, p.rect.height
        if not sp[i]: bulgu.append((etk, f's{i+1} bos sayfa', '')); continue
        dis = [t for (x0, y0, x1, y1), t in sp[i] if x1 > W - 2 or x0 < 2 or y1 > H - 2]
        if dis: bulgu.append((etk, f's{i+1} sayfa disi metin', dis[:3]))
        bs = [(bb, t) for bb, t in sp[i] if N(t) in bas]
        for bb, t in bs:
            if i < len(doc) - 1 and not [1 for sb, st in sp[i] if sb[1] > bb[3] - 0.5 and (sb, st) != (bb, t)]: bulgu.append((etk, f's{i+1} sayfa sonunda yalniz baslik', t))
        gaps = []
        for bb, t in bs:
            ust = [sb[3] for sb, st in sp[i] if sb[3] <= bb[1] + 0.5 and sb[3] > bb[1] - 200]
            if ust: gaps.append(round(bb[1] - max(ust), 1))
        if len(gaps) >= 2 and max(gaps) - min(gaps) > 8: bulgu.append((etk, f's{i+1} baslik ustu bosluk tutarsiz', gaps))
    if dil != 'ar':
        hep = S(' '.join(t for y in sp for _, t in y))
        for d2 in pg.evaluate("""()=>{const d=autoSaveManager.collectData(),o=[d.about];for(const k of ['experience','education','projects','courses','references','languages'])(d[k]||[]).forEach(x=>o.push(...Object.values(x)));o.push(...(d.skills||[]));return o.filter(x=>typeof x==='string'&&x.trim())}"""):
            # satir sonu bolunmesi olabilir: kelime kelime (cjk: 4'lu parca) aranir
            par = [w for w in re.split(r'[\s/]+', d2) if len(S(w)) > 2] if dil not in ('zh', 'ja') else [d2[k:k + 4] for k in range(0, len(d2) - 3, 4)]
            yok = [w for w in par if S(w) not in hep]
            if yok: bulgu.append((etk, 'PDF\'te bulunmayan kelime', yok[:4]))
    return len(doc)

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in DILLER:
        ctx = b.new_context(viewport={'width': 1280, 'height': 900}); ctx.add_init_script(INIT)
        for sad, fn in SEN:
            pg = yukle(ctx, dil, fn(dil))
            for s, ad in SAB: denetle(pg, dil, s, ad, sad, 'foto' in sad, sad.startswith('zorunlu'))
            pg.close()
        if os.environ.get('MCV_DOLUM') and dil in ('tr', 'de', 'ja'):
            tek, hep = G.tam(dil, 1), G.tam(dil, 5); sira = []
            for k in range(1, 5):
                for bol in ('experience', 'education', 'courses', 'projects', 'skills', 'languages'):
                    if k < len(hep[bol]): sira.append((bol, hep[bol][k]))
            for a in range(len(sira) + 1):
                v = json.loads(json.dumps(tek))
                for bol, x in sira[:a]: v[bol].append(x)
                pg = yukle(ctx, dil, v); r = [denetle(pg, dil, s, ad, f'dolum{a}', False, False) for s, ad in SAB]; pg.close()
                if min(r) > 1: print(f'{dil} dolum: {a}. eklemede bes sablon da 2+ sayfa {r}', flush=True); break
        if dil == 'ja':  # Rirekisho: ayri cizici; hep 2 sayfa, yazi ve fotograf
            for sad, v in (('tam5+foto', G.tam('ja', 5, True)), ('tam5', G.tam('ja', 5)), ('zorunlu', G.zorunlu('ja', False))):
                v['template'] = 'tpl-rirekisho'; pg = yukle(ctx, 'ja', v); sayi += 1; etk = f'ja Rirekisho {sad}'
                d = pymupdf.open(stream=base64.b64decode(pg.evaluate("()=>Promise.resolve(window.buildRirekishoPdf()).then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
                if len(d) != 2: bulgu.append((etk, 'sayfa sayisi 2 degil', len(d)))
                if [p for p in d if len(p.get_text().strip()) < 50]: bulgu.append((etk, 'bos sayfa', ''))
                if S(v['personalInfo']['fullname']) not in S(d[0].get_text()): bulgu.append((etk, 'ad PDF\'te yok', ''))
                pg.close()
        ctx.close(); print(f'{dil} bitti: {sayi} PDF, {len([x for x in bulgu if "bosluk" not in x[1]])} hata', flush=True)
    b.close()
hata = [x for x in bulgu if 'bosluk tutarsiz' not in x[1]]; bilgi = [x for x in bulgu if 'bosluk tutarsiz' in x[1]]
for x in hata: print('| ❌ |', x[0], '|', x[1], '|', str(x[2])[:140], '|')
print(f'bilgi: baslik ustu bosluk farki > 8 pt: {len(bilgi)} sayfa (orn. {bilgi[0][0]} {bilgi[0][2]})' if bilgi else 'bilgi: bosluk farki yok')
print(f"\nSONUC: {'GECTI' if not hata else f'{len(hata)} HATA'} ({sayi} PDF, {len(DILLER)} dil)")
sys.exit(1 if hata else 0)
