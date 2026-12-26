# -*- coding: utf-8 -*-
"""LinkedIn / GitHub / X adresi PDF'te kelime ortasindan bolunmemeli, tasmamali ve tam adrese giden baglanti olmali (mobilcv-veri #59, 26.12).
Modern'in dar kenar cubugunda "https://linkedin.com/in/ornek-a" / "yse" kiriliyordu; PDF goruntuleyici yarim adresi baglanti yapiyordu.
Kontrol: 11 dil Modern (telefon) + tr/en/ar 5 sablon x telefon/masaustu; kisa, orta, LinkedIn'in verdigi turden ve cok uzun kullanici adi.
 1) adres tek satirda ya da yalniz son '/' sonrasinda bolunur (kullanici adi butun; tek basina sigmayan cok uzun ad '-' sonrasinda bolunebilir)
 2) satir kenar cubugundan tasmaz  3) yazi 9 pt altina inmez  4) PDF'te tam adrese giden baglanti var
 5) PDF sonrasi alandaki metin ve kayit degismez
 6) "https://" olmadan kayitli adres (alandan cikmadan yenilenen sayfa) ayni kurallara uyar, baglantisi https:// ile tam olur
Kullanim: python3 tests/sosyal_adres.py http://localhost:8000/"""
import os, sys, time, base64
from playwright.sync_api import sync_playwright
import pymupdf
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
KOK = ('https://linkedin.com/in/', 'https://github.com/', 'https://x.com/')
ADLAR = {'kisa': ('ayse', 'ayse', 'ayse'), 'orta': ('ornek-ayse', 'ornek-ayse', 'ornek_ayse'),
         'linkedin-turu': ('ayse-yilmaz-1a2b3c4d5', 'ayseyilmazmuhendis', 'ayseyilmaz_1990'),
         'semasiz': ('ayse-yilmaz-1a2b3c4d5', 'ayseyilmazmuhendis', 'ayseyilmaz_1990'),
         'cok-uzun': ('ayse-yilmaz-karadeniz-insaat-muhendisi', 'ayse-yilmaz-muhendis-1990-ankara-tr', 'ayseyilmaz_1990')}
HATA = []
def satirlar(doc):  # parca parca: ust baslikli sablonda simge ("in") ile adres ayni satirda okunur
    return [(s['text'].strip(), s['bbox'], s['size']) for b in doc[0].get_text('dict')['blocks'] for l in b.get('lines', []) for s in l['spans'] if s['text'].strip()]
def parcala(L, url):
    for i in range(len(L)):
        k, p = url, []
        for t, bb, pt in L[i:]:
            if t and k.startswith(t): p.append((t, bb, pt)); k = k[len(t):]
            else: break
            if not k: return p
    return None
TUM = [(d, ('',), ('telefon',)) for d in ('de', 'fr', 'es', 'it', 'pt', 'ru', 'ja', 'zh')] + [(d, ('', 'tpl-classic', 'tpl-top', 'tpl-compact', 'tpl-resume'), ('telefon', 'masaustu')) for d in ('tr', 'en', 'ar')]
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil, tpls, cihazlar in TUM:
        for cihaz in cihazlar:
            mob = cihaz == 'telefon'
            ctx = b.new_context(viewport={'width': 390, 'height': 844} if mob else {'width': 1280, 'height': 900}, is_mobile=mob and MOTOR == 'chromium', has_touch=mob)
            ctx.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
            for tpl in tpls:
                pg = ctx.new_page(); pg.goto(BASE + ('' if dil == 'tr' else dil + '/')); time.sleep(1.2)
                pg.evaluate('v=>autoSaveManager.applyData(v)', {'template': tpl, 'personalInfo': {'fullname': 'Ayse Yilmaz', 'profession': 'Engineer', 'email': 'ayse@example.com', 'address': 'Ankara'}, 'about': 'Engineer.'})
                pg.evaluate('t=>window.applyCvTemplate(t)', tpl); time.sleep(0.4)
                for tur, adlar in ADLAR.items():
                    urls = [k + a for k, a in zip(KOK, adlar)]
                    tam = list(urls)
                    if tur == 'semasiz': urls = [u.replace('https://', '') for u in urls]
                    pg.evaluate("u=>[...document.querySelectorAll('.social-media-value')].forEach((e,i)=>{e.textContent=u[i];e.dispatchEvent(new Event('input',{bubbles:true}))})", urls)
                    doc = pymupdf.open(stream=base64.b64decode(pg.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])")), filetype='pdf')
                    L = satirlar(doc); bag = [l.get('uri') for l in doc[0].get_links()]; f = []
                    sinir = doc[0].rect.width
                    if not tpl:  # kenar cubugunun kutusu: sayfadaki en buyuk gri dolgu
                        kutu = [d['rect'] for d in doc[0].get_drawings() if d.get('fill') and d['rect'].height > 500 and d['rect'].width < 300]
                        if kutu: yan = max(kutu, key=lambda r: r.height * r.width)
                        else: f.append('kenar cubugu bulunamadi'); yan = doc[0].rect
                    else: yan = doc[0].rect
                    for u, tu in zip(urls, tam):
                        p = parcala(L, u)
                        if not p: f.append('adres okunamadi: ' + u); continue
                        ad = u.rsplit('/', 1)[1]; metin = [t for t, _, _ in p]
                        if len(p) > 1 and not (metin[0].endswith('/') and u == metin[0] + ''.join(metin[1:]) and '/' not in ''.join(metin[1:]) and (len(p) == 2 or (len(ad) > 28 and all(t.endswith('-') for t in metin[1:-1])))): f.append(f'bolunme {metin}')
                        if any(bb[0] < yan.x0 - 0.5 or bb[2] > yan.x1 + 0.5 for _, bb, _ in p): f.append(f'tasma {metin}')
                        if min(pt for _, _, pt in p) < 8.95: f.append(f'punto {min(pt for _, _, pt in p):.1f}')
                        if tu not in bag: f.append('baglanti yok: ' + tu)
                    if [x for x in bag if x and x.startswith('http') and x not in tam]: f.append(f'yanlis baglanti {bag}')
                    son = pg.evaluate("()=>[[...document.querySelectorAll('.social-media-value')].map(e=>e.innerHTML), JSON.stringify(autoSaveManager.collectData())]")
                    if son[0] != urls or not all(u in son[1] for u in urls): f.append(f'alan degisti {son[0]}')
                    print(f"| {'✅' if not f else '❌'} | {dil} {tpl or 'modern'} {cihaz} {tur} | {f[:3] if f else ''} |", flush=True)
                    if f: HATA.append(f'{dil}/{tpl or "modern"}/{cihaz}/{tur}')
                pg.close()
            ctx.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})")
sys.exit(1 if HATA else 0)
