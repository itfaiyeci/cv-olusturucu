# -*- coding: utf-8 -*-
"""#52 tugla 2: gorunum denetimi (25.12). 11 dil x 5 sablon x 4 durum (tam5, zorunlu-deneyimsiz, tek kayit, uzun ad/unvan/aciklama).
Hata sayilanlar (KANIT gerektirir, test kirmizi olur):
- ekranda tasan duzenlenebilir alan (scrollWidth > clientWidth, overflow gizli),
- metin PDF'te sayfa disina tasan yazi,
- metin PDF'te sayfa sonunda yalniz kalan bolum basligi.
Bilgi (test kirmizi olmaz, rapor edilir): baslik ustu bosluk farki > 8 pt (mobilcv-veri #57'de izleniyor).
Modern resimli PDF'te konum denetimi yok (katman akan metin); yalniz ekran tasmasi bakilir.
Kullanim: python3 tests/gorunum_denetim.py http://localhost:8000/  (yaklasik 9 dk)"""
import time, base64, sys, json, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gorunum_veri as G
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
import pymupdf
from playwright.sync_api import sync_playwright
DILLER=['tr','en','de','fr','es','it','pt','ru','ar','zh','ja']
SAB=[('tpl-classic','Klasik'),('tpl-top','Standart'),('tpl-compact','Kompakt'),('tpl-resume','ABD'),('','Modern')]
def uzun(dil):
    v=G.tam(dil,1); p=v['personalInfo']
    p['fullname']=(p['fullname']+' ')*3; p['profession']=(p['profession']+' / ')*4
    v['experience'][0]['description']=(v['experience'][0]['description']+' ')*8
    return v
SEN=[('tam5',lambda d:G.tam(d,5)),('zorunlu',lambda d:G.zorunlu(d,False)),('tek',lambda d:G.tam(d,1)),('uzun',uzun)]
N=lambda s:re.sub(r'\s+',' ',s).strip().lower()
bulgu=[]
with sync_playwright() as pw:
    b=getattr(pw, MOTOR).launch()
    for dil in DILLER:
        ctx=b.new_context(viewport={'width':1280,'height':900}); ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
        pg=ctx.new_page(); pg.goto(BASE+('' if dil=='tr' else dil+'/')); time.sleep(1.3)
        for sad,fn in SEN:
            for s,ad in SAB:
                v=fn(dil); v['template']=s
                pg.evaluate('v=>autoSaveManager.applyData(v)',v); time.sleep(0.4); pg.evaluate('t=>window.applyCvTemplate(t)',s); time.sleep(0.5)
                bas=pg.evaluate("()=>[...document.querySelectorAll('.section-title')].filter(e=>e.offsetParent&&(e.innerText||'').trim()).map(e=>e.innerText.trim())")
                tas=pg.evaluate("()=>[...document.querySelectorAll('#cv-content [contenteditable], .cv-container [contenteditable]')].filter(e=>e.offsetParent&&e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).overflowX!=='visible').map(e=>e.className.split(' ')[0]).slice(0,5)")
                etk=f'{dil} {ad} {sad}'
                if tas: bulgu.append((etk,'ekranda tasma',tas))
                raw=base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])"))
                doc=pymupdf.open(stream=raw,filetype='pdf')
                # 25.12: Modern de metin PDF (#48); konum denetimi butun sablonlarda
                for i,p in enumerate(doc):
                    W,H=p.rect.width,p.rect.height; spans=[]
                    for bl in p.get_text('dict')['blocks']:
                        for l in bl.get('lines',[]):
                            for sp in l['spans']:
                                if sp['text'].strip(): spans.append((sp['bbox'],sp['text']))
                    dis=[t for (x0,y0,x1,y1),t in spans if x1>W-2 or x0<2 or y1>H-2]
                    if dis: bulgu.append((etk,f's{i+1} sayfa disi metin',dis[:3]))
                    bs=[(bb,t) for bb,t in spans if N(t) in [N(x) for x in bas]]
                    if bs and spans:
                        enalt=max(bb[3] for bb,t in spans)
                        for bb,t in bs:
                            alt=[sb for sb,st in spans if sb[1]>bb[3]-0.5 and (sb,st)!=(bb,t)]
                            if not alt and i<len(doc)-1: bulgu.append((etk,f's{i+1} sayfa sonunda yalniz baslik',t))
                    # bosluk: baslik ustu bosluk tutarliligi (ayni sayfa, sayfa basi haric)
                    gaps=[]
                    for bb,t in bs:
                        ust=[sb[3] for sb,st in spans if sb[3]<=bb[1]+0.5 and sb[3]>bb[1]-200]
                        if ust: gaps.append(round(bb[1]-max(ust),1))
                    if len(gaps)>=2 and max(gaps)-min(gaps)>8: bulgu.append((etk,f's{i+1} baslik ustu bosluk tutarsiz',gaps))
        ctx.close()
    b.close()
hata=[x for x in bulgu if 'bosluk' not in x[1]]; bilgi=[x for x in bulgu if 'bosluk' in x[1]]
for x in hata: print('| ❌ |', x[0], '|', x[1], '|', str(x[2])[:120], '|')
print(f'bilgi: baslik ustu bosluk farki > 8 pt: {len(bilgi)} sayfa (orn. {bilgi[0][0]} {bilgi[0][2]})' if bilgi else 'bilgi: bosluk farki yok')
print(f"\nSONUC: {'GECTI' if not hata else f'{len(hata)} HATA'} (11 dil x 5 sablon x {len(SEN)} durum)")
sys.exit(1 if hata else 0)
