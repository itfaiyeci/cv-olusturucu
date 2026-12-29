# -*- coding: utf-8 -*-
"""Modern: iletisim blogunun altinda fazla bosluk olmamali, sonuc sayfanin kaydirma konumuna bagli olmamali (27.12).
Sorun: kutusu olmayan (display:contents) sosyal medya kabi yukseklik hesabina giriyordu; sayfa kaydirilmissa baslik ~260 px uzuyor, CV 2 sayfaya cikiyordu.
Kontrol: tr/en/de/ar/zh x fotografli/fotografsiz x adres yok/bir/uc x kaydirma ust/orta/alt: PDF'te son iletisim satiri ile ilk bolum basligi arasi 2-24 pt (Arapca yazi kutusu uzun: 3-8),
uc kaydirmada ayni, sayfa sayisi ayni; onizlemede de bosluk 45 px'ten az.
Kullanim: python3 tests/modern_baslik.py http://localhost:8000/"""
import base64, copy, os, sys, time
import pymupdf
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_veri as G
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
SOSYAL = {'yok': {}, 'bir': {'linkedin': 'linkedin.com/in/ornek'}, 'uc': {'linkedin': 'linkedin.com/in/ornek', 'github': 'github.com/ornek', 'twitter': 'x.com/ornek'}}
HATA = []
def olc(bayt):
    d = pymupdf.open(stream=bayt, filetype='pdf'); p = d[0]
    # basliklarin altindaki tema rengi cizgi: ana sutundaki en ustteki genis, ince kutu/cizgi
    cizgi = min((x['rect'].y0 for x in p.get_drawings() if x['rect'].width > 250 and x['rect'].height < 4), default=None)
    if cizgi is None: return len(d), 999
    kelime = [w for w in p.get_text('words')]; r = p.rect.width
    sag = [w for w in kelime if (w[0] < r * .7 if ar else w[0] > r * .3)]
    baslik = max((w for w in sag if w[3] <= cizgi + 2), key=lambda w: w[3]); ust = [w[3] for w in sag if w[3] < baslik[1] + 1]
    return len(d), round(baslik[1] - max(ust), 1)
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for dil in ('tr', 'en', 'de', 'ar', 'zh'):
        ar = dil == 'ar'
        c = b.new_context(viewport={'width': 1280, 'height': 900}, locale='tr-TR')
        c.add_init_script("try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}")
        for foto in (True, False):
            for ad, sm in SOSYAL.items():
                g = c.new_page(); g.goto(BASE + ('' if dil == 'tr' else dil + '/')); g.evaluate('localStorage.removeItem("mobilcv_data")'); g.reload(); time.sleep(1.1)
                v = copy.deepcopy(G.tam(dil, 2)); v.pop('photo', None); v['socialMedia'] = sm
                if foto: v['photo'] = G.foto()
                g.evaluate('v=>autoSaveManager.applyData(v)', v); g.evaluate("applyCvTemplate('')"); time.sleep(.9)
                R = []
                for k in (0, .5, 1):
                    g.evaluate("k=>{document.activeElement&&document.activeElement.blur();document.documentElement.style.scrollBehavior='auto';window.scrollTo(0,k*document.body.scrollHeight)}", k); time.sleep(.15)
                    R.append(olc(base64.b64decode(g.evaluate("()=>generateCvPdf().then(x=>x.output('datauristring').split(',')[1])"))))
                g.evaluate("()=>document.getElementById('preview-cv').click()"); time.sleep(.4)
                on = g.evaluate("""()=>{const f=document.querySelector('#preview-content .a4-container');const L=[...f.querySelectorAll('.personal-info .personal-info-value,.personal-info .social-media-value')].filter(e=>e.getClientRects().length&&e.textContent.trim());
                    const t=f.querySelector('.right-column .section-title');return Math.round(t.getBoundingClientRect().top-Math.max(...L.map(e=>e.getBoundingClientRect().bottom)))}""")
                tamam = len(set(R)) == 1 and 2 <= R[0][1] <= 24 and 0 <= on < 45
                print(f"| {'✅' if tamam else '❌'} | {dil} {'fotografli' if foto else 'fotografsiz'} adres={ad} | (sayfa, bosluk pt) ust/orta/alt={R}, onizleme={on} px |", flush=True)
                if not tamam: HATA.append((dil, foto, ad))
                g.close()
        c.close()
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})"); sys.exit(1 if HATA else 0)
