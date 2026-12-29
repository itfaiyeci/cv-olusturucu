# -*- coding: utf-8 -*-
"""Arapca CV: PDF'te sayi, isaret, parantez ve Latin harflerin GORUNEN sirasi ekrandakiyle ayni olmali (27.12, mobilcv-veri #66).
Sorunlar: "18%." PDF'te "18.%"; "(5 سنوات)" -> ")5 سنوات("; tek Latin harfli satir (C++, ehliyet B) tumuyle ters diziliyordu.
Yontem: her ornek ayri deneyim aciklamasi; soldan saga gorunen sira karsilastirilir (Arapca harf obegi = A; sagdan sola
parcadaki parantez ekranda aynalanir, PDF'te aynali harf beklenir).
Kullanim: python3 tests/arapca_sayi.py http://localhost:8000/"""
import base64, os, re, sys, time
import pymupdf
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'
MOTOR = os.environ.get('MCV_TARAYICI', 'chromium')
ORNEK = ['زيادة بنسبة 18%. ثم تحسن', 'زيادة بنسبة 18% ثم تحسن', 'خفض التكاليف 10%.', 'نمو 25%، ثم 30%؛ ثم ثبات', 'بين 10-15% سنويا', 'المعدل 3.5 من 4.', 'المعدل 3.42/4.00 في الجامعة',
         'دعم 24/7 للعملاء', 'ميزانية 1,250,000 درهم.', 'فريق من 12 موظفا.', 'منذ 2019. ثم 2021', 'خبرة (5 سنوات) في الإدارة', 'خبرة +10 سنوات', 'أكثر من 200+ عميل', 'استخدام Excel و SAP.',
         'لغة C++ ولغة C# معا', 'نظام ISO 9001:2015، المستوى 2', 'تقييم 4.8/5 (120 رأيا).', 'خصم %20 للعملاء', 'مبلغ 500$ شهريا', 'رقم #7 في القائمة', 'العمل 9:00-17:00 يوميا', 'هدف: 100%!',
         'شهادة "PMP" عام 2020.', 'نسبة ٢٥٪. ثم تحسن', 'رخصة قيادة B', 'فيتامين C مع D.', 'شهادة [PMP] ثم (ISO).', 'دورة «Excel» متقدمة', 'مستوى B2 (جيد).', 'Excel.', '10%.', 'CRM (Salesforce).', '2015-2019', '3 لغات، 5 دورات']
OLC = r"""(o)=>{const el=[...document.querySelectorAll('#cv-form .item-description')].find(e=>e.textContent.trim()===o);if(!el)return null;
 const n=el.firstChild,r=document.createRange(),k=[];for(let i=0;i<n.data.length;i++){if(/\s/.test(n.data[i]))continue;r.setStart(n,i);r.setEnd(n,i+1);const b=r.getBoundingClientRect();k.push([b.left+b.width/2,n.data[i]])}
 return k.sort((a,b)=>a[0]-b[0]).map(x=>x[1]).join('')}"""
AYNA = str.maketrans('()[]«»', ')(][»«')
INIT = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied');localStorage.setItem('mobilcv_tpl_chosen','1')}catch(e){}"
def sade(t): return re.sub('[\u0621-\u065f\u066e-\u06d3\ufb50-\ufdff\ufe70-\ufeff]+', 'A', t)
HATA = []
with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch()
    for tpl in ('', 'tpl-classic', 'tpl-resume'):
        for i in range(0, len(ORNEK), 5):
            pg = b.new_page(viewport={'width': 1280, 'height': 1000}, locale='tr-TR'); pg.add_init_script(INIT); pg.goto(BASE + 'ar/'); time.sleep(1)
            grup = ORNEK[i:i + 5]
            pg.evaluate('d => autoSaveManager.applyData(d)', {'personalInfo': {'fullname': 'سارة أحمد', 'phone': '050', 'email': 'a@example.com'}, 'about': 'نبذة',
                        'experience': [{'title': 'وظيفة', 'company': 'شركة', 'duration': '', 'description': o} for o in grup], 'language': 'ar'})
            pg.evaluate('t => applyCvTemplate(t)', tpl); time.sleep(.6); ekran = [pg.evaluate(OLC, o) for o in grup]
            p = pymupdf.open(stream=base64.b64decode(pg.evaluate("generateCvPdf().then(d=>d.output('datauristring').split(',')[1])")), filetype='pdf'); pg.close()
            satir = {}
            for sf in p:
                for bl in sf.get_text('rawdict')['blocks']:
                    for l in bl.get('lines', []):
                        for s in l['spans']:
                            for ch in s['chars']:
                                if not ch['c'].isspace(): satir.setdefault((sf.number, round(ch['origin'][1])), []).append(((ch['bbox'][0] + ch['bbox'][2]) / 2, ch['c']))
            pdf = [sade(''.join(c for _, c in sorted(v))) for v in satir.values()]
            for o, e in zip(grup, ekran):
                e = sade(e or ''); e = e.translate(AYNA) if 'A' in e else e  # Arapca harfsiz ornekte parantez soldan saga
                ok = bool(e) and e in pdf
                if not ok: HATA.append((tpl, o))
                yakin = next((x for x in pdf if sorted(re.sub(r'[()\[\]«»A]', '', x)) == sorted(re.sub(r'[()\[\]«»A]', '', e))), None)
                print(f"| {'✅' if ok else '❌'} | {tpl or 'modern'} | {o} | ekran {e} | pdf {yakin} |", flush=True)
    b.close()
print(f"\nSONUC: {'GECTI' if not HATA else f'{len(HATA)} HATA'} ({MOTOR})"); sys.exit(1 if HATA else 0)
