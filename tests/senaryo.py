# -*- coding: utf-8 -*-
"""Kullanici akislari veri kaybi testi (12.12): her alan kullanici gibi doldurulur; yenileme (11 dil), yedek disa/ice aktarma,
TR sayfasinda dil degistirme, sablon gezme, Japonca rirekisho, fotograf, uygulama ici tarayicidan aktarim (sablon dahil).
Kullanim: python3 tests/senaryo.py http://localhost:8000/"""
import base64, json, os, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
def sonuc(ad, fark):
    print(f"| {'✅' if not fark else '❌'} | {ad} | {fark[:6] if fark else ''} |")
    if fark: HATA.append(ad)
DOLDUR = """() => {
  const out=[]; let i=0;
  document.querySelectorAll('#cv-form .editable').forEach(el => {
    if (!el.offsetParent) return; const c=el.className;
    let v;
    if (/date-input|duration/.test(c)) v = document.documentElement.lang==='ja' ? '2015/04-2019/03' : '20152019';
    else if (/birth-date/.test(c)) v='01/02/1990';
    else if (/phone/.test(c)) v='5321234567';
    else if (/email/.test(c)) v='k'+(i)+'@example.com';
    else v='Deger'+(i);
    i++;
    el.focus(); el.textContent=v; el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('blur')); el.blur();
    out.push(c.split(' ')[0]);
  });
  return out.length;
}"""
def kars(a,b,yol='',fark=None):
    fark=[] if fark is None else fark
    if isinstance(a,dict):
        for k in set(a)|set(b or {}):
            if k in ('timestamp',): continue
            kars(a.get(k),(b or {}).get(k),yol+'.'+k,fark)
    elif isinstance(a,list):
        bb=b or []
        if len(a)!=len(bb): fark.append(f'{yol}: {len(a)}->{len(bb)}'); return fark
        for j,(x,y) in enumerate(zip(a,bb)): kars(x,y,f'{yol}[{j}]',fark)
    elif a!=b: fark.append(f'{yol}: {str(a)[:30]!r} -> {str(b)[:30]!r}')
    return fark
def yeni(b,yol):
    ctx=b.new_context(accept_downloads=True); pg=ctx.new_page(); pg.on('dialog', lambda d: d.accept())
    pg.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}")
    pg.goto(BASE + yol); time.sleep(1.5); return ctx,pg
def doldur(pg):
    for btn in ('add-experience-btn','add-education-btn','add-skill-btn','add-language-btn','add-project-btn','add-course-btn','add-reference-btn'):
        pg.evaluate(f"() => document.getElementById('{btn}')?.click()")
    pg.evaluate(DOLDUR); time.sleep(2.5); return pg.evaluate('() => autoSaveManager.collectData()')
C='() => autoSaveManager.collectData()'
if True:
  with sync_playwright() as pw:
    b=getattr(pw, MOTOR).launch()
    # 0) Yenileme, 11 dil
    for dil in ('', 'en/', 'de/', 'fr/', 'es/', 'it/', 'pt/', 'ru/', 'ar/', 'ja/', 'zh/'):
        ctx,pg=yeni(b,dil); once=doldur(pg); pg.reload(); time.sleep(3); sonuc('yenileme ' + (dil or 'tr'), kars(once,pg.evaluate(C))); ctx.close()
    # 1) Yedek disa aktar -> baska tarayicida ice aktar -> yenile (en, ja)
    for dil in ('en/','ja/','ar/'):
        ctx,pg=yeni(b,dil); once=doldur(pg)
        with pg.expect_download() as d: pg.evaluate('() => autoSaveManager.exportToFile()')
        yol='/tmp/yedek_'+dil.strip('/')+'.json'; d.value.save_as(yol); ctx.close()
        ctx,pg=yeni(b,dil)
        pg.set_input_files('input[type=file][accept*=json]', yol) if pg.locator('input[type=file][accept*=json]').count() else pg.evaluate("async () => 0")
        time.sleep(2.5); ara=pg.evaluate(C); pg.reload(); time.sleep(3); sonra=pg.evaluate(C)
        sonuc('yedek ice aktarma ' + dil, kars(once,ara) + kars(once,sonra)); ctx.close()
    # 2) TR sayfasinda dil degistir
    ctx,pg=yeni(b,''); once=doldur(pg)
    pg.select_option('#language-select','en'); time.sleep(3); ara=pg.evaluate(C)
    pg.reload(); time.sleep(3); sonra=pg.evaluate(C)
    sonuc('TR sayfasinda dil degistir', [x for x in kars(once,ara)+kars(once,sonra) if not x.startswith('.language')]); ctx.close()
    # 3) sablon degistir (her sablon) sonra yenile
    for dil in ('','de/','zh/'):
        ctx,pg=yeni(b,dil); once=doldur(pg); f=[]
        for t in ('tpl-resume','tpl-top','tpl-compact','modern','tpl-classic'):
            pg.evaluate('t => window.applyCvTemplate(t)', t); time.sleep(0.6); x=kars(once,pg.evaluate(C)); f+= [t+':'+y for y in x if not y.startswith('.template')]
        pg.reload(); time.sleep(3); f+=['yenile:'+y for y in kars(once,pg.evaluate(C)) if not y.startswith('.template')]
        sonuc('sablon gezme ' + (dil or 'tr'), f); ctx.close()
    # 4) Japonca rirekisho
    ctx,pg=yeni(b,'ja/'); pg.evaluate("t => window.applyCvTemplate(t)", 'tpl-rirekisho'); time.sleep(1); once=doldur(pg)
    pg.reload(); time.sleep(3); sonra=pg.evaluate(C)
    sonuc('ja rirekisho', [x for x in kars(once,sonra) if not x.startswith('.template')]); ctx.close()  # sablon: programla secildi (kullanici secimi isareti yok)
    # 5) Fotograf
    for dil in ('','en/','ja/'):
        ctx,pg=yeni(b,dil); doldur(pg)
        pg.evaluate("""() => { const c=document.createElement('canvas'); c.width=c.height=40; const g=c.getContext('2d'); g.fillStyle='#c33'; g.fillRect(0,0,40,40);
          const a=document.getElementById('avatar'); a.src=c.toDataURL('image/jpeg'); a.dispatchEvent(new Event('load')); autoSaveManager.saveAllData(); }"""); time.sleep(2)
        f1=(pg.evaluate(C).get('photo') or '')[:30]; pg.reload(); time.sleep(3); f2=(pg.evaluate(C).get('photo') or '')[:30]
        sonuc('fotograf ' + (dil or 'tr'), [] if (f1 and f2) else ['fotograf kayboldu']); ctx.close()
    # 6) Uygulama ici tarayicidan aktarim: secilen sablon korunmali
    ctx,pg=yeni(b,'en/'); doldur(pg); pg.locator('[data-tpl="tpl-resume"]').first.click(); time.sleep(1.5)
    h=pg.evaluate("() => (function(){ var d=autoSaveManager.collectData(); var t=localStorage.getItem('mobilcv_tpl_chosen')==='1'?1:0; var u=new TextEncoder().encode(JSON.stringify({v:1,d:d,l:1,k:0,t:t})); var s=''; u.forEach(function(c){s+=String.fromCharCode(c)}); return btoa(s).replace(/\\+/g,'-').replace(/\\//g,'_').replace(/=+$/,''); })()")
    once=pg.evaluate(C); ctx.close()
    ctx,pg=yeni(b,'en/#mcv-aktar='+h); time.sleep(2); sonra=pg.evaluate(C)
    sonuc('uygulama ici aktarim (sablon dahil)', kars(once,sonra)); ctx.close()
    b.close()
print(f"\n{'tum senaryolar gecti' if not HATA else 'HATALI: ' + ', '.join(HATA)} ({MOTOR})")
sys.exit(1 if HATA else 0)
