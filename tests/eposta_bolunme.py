# -*- coding: utf-8 -*-
"""Uzun e-posta PDF'te harf ortasindan bolunmemeli (mobilcv-veri #55, 20.12).
Kurucunun telefon PDF'inde Klasik sablonda "emma.carter@example.co" / "m" iki satira bolunmustu (fotografli, dar sutun).
Kontrol: 5 sablon x fotografli/fotografsiz x telefon/masaustu; varsayilan PDF yolu (metin PDF ya da Modern'de resim + metin katmani).
PDF metninde e-posta tek satirda ve birebir ayni olmali (araya karakter eklenmemeli). Ayrica ekranda alandan cikinca tek satir.
Cok uzun e-posta (yazi %70'e kadar kuculup yine sigmazsa) eski davranisa doner: yalniz bilgi olarak yazilir, hata sayilmaz.
Kullanim: python3 tests/eposta_bolunme.py http://localhost:8000/"""
import os, sys, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import pymupdf
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
HATA = []
EPOSTA = 'emma.carter@example.com'
COK_UZUN = 'ayse.yilmaz.muhendislik.basvuru@ornek-firma-example.com'
def _foto():  # cizim avatar (gercek kisi degil)
    import io
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (300, 400), (214, 222, 230)); dr = ImageDraw.Draw(im)
    dr.ellipse((95, 70, 205, 190), fill=(176, 150, 128)); dr.ellipse((40, 220, 260, 470), fill=(60, 82, 110))
    bb = io.BytesIO(); im.save(bb, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(bb.getvalue()).decode()
try:
    FOTO = _foto()
except Exception:
    FOTO = None

def kontrol(ad, kosul, ayrinti, bilgi=False):
    print(f"| {'✅' if kosul else ('ℹ️' if bilgi else '❌')} | {ad} | {ayrinti} |", flush=True)
    if not kosul and not bilgi: HATA.append(ad)

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for cihaz, vp, mob in (('telefon', {'width': 390, 'height': 844}, True), ('masaustu', {'width': 1280, 'height': 900}, False)):
        for tpl in ('tpl-classic', 'tpl-top', '', 'tpl-compact', 'tpl-resume'):
            for foto in ((False, True) if FOTO else (False,)):
                for ep, zorunlu in ((EPOSTA, True), (COK_UZUN, False)):
                    ctx = b.new_context(viewport=vp, is_mobile=mob and MOTOR == 'chromium', has_touch=mob, locale='tr-TR')
                    ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
                    pg = ctx.new_page(); pg.goto(BASE); time.sleep(1.2)
                    veri = {'template': tpl, 'personalInfo': {'fullname': 'Emma Carter', 'profession': 'Marketing Specialist', 'phone': '+44 7700 900123', 'email': ep, 'address': 'Manchester, UK'}, 'about': 'Marketing specialist.'}
                    if foto: veri['photo'] = FOTO
                    pg.evaluate('v=>autoSaveManager.applyData(v)', veri); time.sleep(0.6); pg.evaluate('t=>window.applyCvTemplate(t)', tpl); time.sleep(0.6)
                    pg.evaluate('()=>window.mcvEpostaSigdir && window.mcvEpostaSigdir()')
                    ekran = pg.evaluate("()=>{const e=[...document.querySelectorAll('.personal-info-item[data-field=email] .personal-info-value')].find(x=>x.offsetParent); const r=e.getClientRects(); const rg=document.createRange(); rg.selectNodeContents(e); const sat=new Set([...rg.getClientRects()].map(q=>Math.round(q.top))).size; return [sat, e.textContent.trim()]}")
                    doc = pymupdf.open(stream=base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
                    satirlar = doc[0].get_text().splitlines()
                    tek = any(ep in l for l in satirlar)
                    ad = f"{cihaz} {tpl or 'modern'} {'fotolu' if foto else 'fotosuz'} {'uzun' if zorunlu else 'cok-uzun'}"
                    kontrol(ad + ' PDF tek satir', tek, 'satirlar=' + str([l for l in satirlar if ep[:8] in l or (l.strip() and ep.endswith(l.strip()))][:3]), bilgi=not zorunlu)
                    kontrol(ad + ' ekran tek satir', ekran[0] == 1 and ekran[1] == ep, f'satir={ekran[0]}', bilgi=not zorunlu)
                    ctx.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'}")
sys.exit(1 if HATA else 0)
