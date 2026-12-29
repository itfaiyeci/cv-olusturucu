# -*- coding: utf-8 -*-
"""MobilCV ATS testi: metin PDF yolu (?metinpdf=1) kabul olcutleri (mobilcv-veri docs/ATS-PROJESI.md).
Kullanim: python3 tests/ats.py http://localhost:8000/   (MCV_TARAYICI=webkit ile Safari altyapisi)
Gerekenler: playwright, pymupdf, pypdf, pdfminer.six, pdftotext (poppler-utils).
Kontroller (her biri gecmiste gercekten bulunmus bir hataya karsilik gelir):
  A  11 dil sayfasinda metin PDF kodu birebir ayni (yama yalniz koke uygulanmis olmasin)
  B  8 dil x 4 tek sutunlu sablon: gorunmez/beyaz/saydam metin yok, resim yok (olcut 1);
     7 okuma aracinda sira DOM sirasiyla ayni (olcut 2); telefon okunuyor; satir sag kenari tasmiyor
  C  Veri cesitleri (TR): 2 sayfalik resume ve klasik, fotograf (klasik/ust/kompakt), cok az veri,
     ozel harfler (Latin + Kiril), 10 yetenek, Letter kagit
  D  Fontta olmayan harf (emoji, CJK): belge butunuyle resimli yol, metin eksiksiz, cift metin yok
  E  Cizim bir sayfada bozulursa: butun belge resimli yol, cift metin yok, ekran geri gelir, sonraki uretim yine metinle
  F  Word (.docx) 8 dil: tablo, metin kutusu, ust/alt bilgi yok (olcut 4)
  G  Varsayilan sablon Klasik (11 dil); Modern secilince ATS notu
  H  Arapca (ar/) 4 sablon: resim yok, gorunmez metin yok, telefon/e-posta okunuyor ve Arapca yaziyla AYNI SATIRDA DEGIL
     (Affinda o satiri sagdan sola okuyup telefonu/e-postayi ters ceviriyordu, 12.12)
  I  Japonca/Cince (ja/, zh/) 4 sablon: resim yok, gorunmez metin yok, ad/telefon/e-posta/sirket okunuyor; nadir kanji (髙) birikimli 2. dosyayi yukluyor; belgede tek CJK fontu
Hata varsa cikis kodu 1. Ozet GITHUB_STEP_SUMMARY'ye yazilir."""
import base64, copy, hashlib, io, os, re, subprocess, sys, time, zipfile
import fitz, pypdf
from pdfminer.high_level import extract_text
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000/").rstrip("/") + "/"
TARAYICI = os.environ.get("MCV_TARAYICI", "chromium")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("ATS_OUT", "/tmp/mcv_ats"); os.makedirs(OUT, exist_ok=True)
INIT = "try{localStorage.setItem('popupShown','true');localStorage.setItem('mcvKarsilama1','true');localStorage.setItem('mobilcv_consent','denied')}catch(e){}"
DILLER = ["", "en", "de", "fr", "es", "it", "pt", "ru"]
TUM_DIL = DILLER + ["ar", "zh", "ja"]
SABLON = ["tpl-classic", "tpl-top", "tpl-compact", "tpl-resume"]
ORNEK = {
    "personalInfo": {"fullname": "Ayşe Yılmaz", "profession": "Kurumsal İletişim Uzmanı", "phone": "0532 123 45 67",
                     "email": "ayse.yilmaz@example.com", "address": "Ankara"},
    "about": "Basın ilişkileri ve iç iletişim alanında 6 yıllık deneyim. Kriz iletişimi, etkinlik yönetimi ve metin yazarlığı.",
    "experience": [{"title": "Kurumsal İletişim Uzmanı", "company": "Örnek Enerji A.Ş.", "duration": "2021 - Halen",
                    "description": "Basın bültenleri ve medya ilişkileri. İç iletişim bülteni ve çalışan etkinlikleri."},
                   {"title": "Halkla İlişkiler Uzman Yardımcısı", "company": "Örnek Ajans", "duration": "2018-2021",
                    "description": "Sosyal medya içerikleri ve etkinlik organizasyonu."}],
    "education": [{"institution": "Ankara Üniversitesi İletişim Fakültesi", "date": "2014-2018"}],
    "skills": ["Basın ilişkileri", "İç iletişim", "Etkinlik yönetimi", "Metin yazarlığı"],
    "languages": [{"name": "Türkçe", "level": "Ana dil"}, {"name": "İngilizce", "level": "İleri"}],
}
PARCA = ["Ayşe Yılmaz", "Kurumsal İletişim Uzmanı", "ayse.yilmaz@example.com", "Basın ilişkileri ve iç iletişim alanında",
         "Ankara Üniversitesi", "Örnek Enerji", "Örnek Ajans", "Metin yazarlığı", "İngilizce"]
UZUN_METIN = ("Basın bültenleri, medya ilişkileri ve kriz iletişimi süreçlerinin yönetimi. Yıllık iletişim planının hazırlanması, "
              "bütçe takibi ve ajans koordinasyonu. İç iletişim bülteni, çalışan etkinlikleri ve yönetim sunumlarının hazırlanması. "
              "Sosyal medya hesaplarının içerik takvimi ve performans raporları. Kurum içi eğitimlerde sunum ve atölye çalışmaları.")
fails, rows = [], []


def check(name, ok, detail=""):
    rows.append(("✅" if ok else "❌", name, str(detail)[:300]))
    if not ok: fails.append(f"{name}: {detail}")


def norm(t): return re.sub(r"\s+", " ", t)


def araclar(p):
    for ad, arg in (("pdftotext", []), ("pdftotext -raw", ["-raw"]), ("pdftotext -layout", ["-layout"])):
        yield ad, subprocess.run(["pdftotext", *arg, p, "-"], capture_output=True, text=True).stdout
    yield "PyMuPDF", "".join(pg.get_text() for pg in fitz.open(p))
    yield "PyMuPDF sort", "".join(pg.get_text(sort=True) for pg in fitz.open(p))
    yield "pdfminer", extract_text(p)
    yield "pypdf", "".join(pg.extract_text() for pg in pypdf.PdfReader(p).pages)


def incele(p):
    d = fitz.open(p); s = []
    for pg in d:
        words = pg.get_text("words"); sag = max([w[2] for w in words] or [0])
        gizli = []
        for tr in pg.get_texttrace():
            m = "".join(chr(c[0]) for c in tr["chars"]).strip()
            if not m: continue
            if tr["type"] == 3 or tr.get("opacity", 1) < 0.1 or all(c >= 0.94 for c in (tr["color"] or [0])): gizli.append(m[:20])
        s.append({"resim": len(pg.get_images()), "gizli": gizli, "ad": pg.get_text().count("Ayşe Yılmaz"),
                  "sag_bosluk": round(pg.rect.width - sag, 1), "w": round(pg.rect.width / 72 * 25.4, 1), "h": round(pg.rect.height / 72 * 25.4, 1)})
    return s


def sira(t, beklenen):
    t = norm(t); poz = [t.find(k) for k in beklenen]
    if min(poz) < 0: return "eksik " + str([k for k, x in zip(beklenen, poz) if x < 0])
    return sum(1 for i in range(len(poz)) for j in range(i + 1, len(poz)) if poz[i] > poz[j])


def route(r):
    return r.continue_() if r.request.url.startswith(BASE[:BASE.index("/", 8)]) else r.abort()


def sayfa(b, dil="", tpl="tpl-classic", veri=None, bayrak=True, kagit="a4", mobil=False):
    vp = {"width": 390, "height": 844} if mobil else {"width": 1280, "height": 900}
    ctx = b.new_context(viewport=vp, is_mobile=mobil); ctx.add_init_script(INIT); ctx.route("**/*", route)
    pg = ctx.new_page(); err = []; pg.on("pageerror", lambda e: err.append(str(e)[:150]))
    pg.goto(BASE + (dil + "/" if dil else "") + ("?metinpdf=1" if bayrak else ""), wait_until="load", timeout=60000); time.sleep(1.2)
    if veri is not None:
        pg.evaluate("d => autoSaveManager.applyData(d)", veri); time.sleep(0.4)
        pg.evaluate("t => window.applyCvTemplate(t)", tpl); time.sleep(0.4)
        if kagit == "letter": pg.evaluate("() => document.getElementById('paper-btn-letter').click()")
        time.sleep(0.4)
    return ctx, pg, err


def uret(pg, ad):
    b64 = pg.evaluate("() => generateCvPdf().then(d => d.output('datauristring').split(',')[1])")
    yol = f"{OUT}/{ad}.pdf"; open(yol, "wb").write(base64.b64decode(b64)); return yol


GORUNEN = "() => [...document.querySelectorAll('#cv-form *')].filter(e => e.offsetParent !== null).length"
DOM_SIRA = """P => { const f = document.getElementById('cv-form'); const tw = document.createTreeWalker(f, NodeFilter.SHOW_TEXT);
    const tum = []; let n; while ((n = tw.nextNode())) tum.push(n.nodeValue); const m = tum.join(' ').replace(/\\s+/g, ' ');
    return P.map(p => [p, m.indexOf(p)]).filter(x => x[1] >= 0).sort((a, b) => a[1] - b[1]).map(x => x[0]); }"""

# A) 11 dil sayfasinda metin PDF kodu ayni
def blok(yol):
    s = open(yol, encoding="utf-8").read()
    i, j = s.find("// ===== MCV_METIN_PDF"), s.find("// ===== /MCV_METIN_PDF =====")
    return hashlib.sha1(s[i:j].encode()).hexdigest() if i >= 0 and j > i else None
hs = {d or "tr": blok(os.path.join(KOK, d, "index.html") if d else os.path.join(KOK, "index.html")) for d in TUM_DIL}
check("A: metin PDF kodu 11 dil sayfasında aynı", len(set(hs.values())) == 1 and None not in hs.values(),
      {k: (v or "YOK")[:8] for k, v in hs.items()})

with sync_playwright() as pw:
    b = getattr(pw, TARAYICI).launch()
    # B) 8 dil x 4 sablon
    for dil in DILLER:
        for tpl in SABLON:
            ad = f"{dil or 'tr'}-{tpl}"
            ctx, pg, err = sayfa(b, dil, tpl, ORNEK)
            try:
                beklenen = pg.evaluate(DOM_SIRA, PARCA)
                yol = uret(pg, ad); s = incele(yol)
                kotu = {a: x for a, t in araclar(yol) if (x := sira(t, beklenen)) != 0}
                tel = all(re.search(r"532\D{0,3}123\D{0,3}45\D{0,3}67", norm(t)) for _, t in araclar(yol))
                o1 = all(p["resim"] == 0 and not p["gizli"] for p in s)
                tas = all(p["sag_bosluk"] >= 20 for p in s)
                check(f"B {ad}", o1 and not kotu and tel and tas and len(beklenen) == len(PARCA) and not err,
                      f"resim {[p['resim'] for p in s]}, gizli {[p['gizli'][:2] for p in s]}, sıra {kotu}, tel {tel}, sağ boşluk {[p['sag_bosluk'] for p in s]}, hata {err}")
            except Exception as ex:
                check(f"B {ad}", False, ex)
            ctx.close()
    # C) Veri cesitleri
    uzun = copy.deepcopy(ORNEK); uzun["about"] += (" " + UZUN_METIN) * 3  # tek kopya #67 duzeltmesinden sonra 1-2 sayfa sinirinda kaliyordu
    uzun["experience"] = [{"title": f"Kurumsal İletişim Uzmanı {i}", "company": f"Şirket {i}", "duration": f"{2026 - 3 * i} - {2029 - 3 * i}",
                           "description": UZUN_METIN} for i in range(1, 6)]
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (300, 400), (70, 130, 180)); dr = ImageDraw.Draw(im)
    dr.ellipse((90, 60, 210, 180), fill=(240, 200, 160)); dr.rectangle((60, 200, 240, 400), fill=(200, 60, 60))
    bf = io.BytesIO(); im.save(bf, "JPEG", quality=85)
    foto = copy.deepcopy(ORNEK); foto["photo"] = "data:image/jpeg;base64," + base64.b64encode(bf.getvalue()).decode()
    az = {"personalInfo": {"fullname": "Ayşe Yılmaz", "email": "ayse.yilmaz@example.com"}}
    ozel = copy.deepcopy(ORNEK); ozel["skills"] = ["Größe Äöü ß", "Élève çà ñ", "Łódź Żółć", "Кириллица Ёё", "Çığ şöğüİ"]
    on = copy.deepcopy(ORNEK); on["skills"] = ["Basın ilişkileri", "İç iletişim", "Etkinlik yönetimi", "Metin yazarlığı", "Kriz iletişimi",
                                               "Sosyal medya", "Bütçe", "Excel", "Adobe Creative Suite", "Sunum"]
    durumlar = [("uzun-resume", "tpl-resume", uzun, "a4", 2), ("uzun-klasik", "tpl-classic", uzun, "a4", 2),
                ("foto-klasik", "tpl-classic", foto, "a4", 1), ("foto-ust", "tpl-top", foto, "a4", 1), ("foto-kompakt", "tpl-compact", foto, "a4", 1),
                ("az-veri", "tpl-classic", az, "a4", 1), ("ozel-harf", "tpl-resume", ozel, "a4", 1), ("10-yetenek", "tpl-resume", on, "a4", 1),
                ("letter-resume", "tpl-resume", ORNEK, "letter", 1), ("letter-uzun", "tpl-classic", uzun, "letter", 2)]
    for ad, tpl, veri, kagit, enaz in durumlar:
        ctx, pg, err = sayfa(b, "", tpl, veri, kagit=kagit)
        try:
            once = pg.evaluate(GORUNEN); yol = uret(pg, "C-" + ad); s = incele(yol); sonra = pg.evaluate(GORUNEN)
            metin = norm(subprocess.run(["pdftotext", yol, "-"], capture_output=True, text=True).stdout)
            istenen = [veri["personalInfo"]["fullname"]] + [e["company"] for e in veri.get("experience", [])] + list(veri.get("skills", []))
            eksik = [k for k in istenen if k not in metin]
            fotolu = "photo" in veri
            res_ok = all(p["resim"] == (1 if (fotolu and i == 0) else 0) for i, p in enumerate(s))
            kagit_ok = all(abs(p["w"] - (215.9 if kagit == "letter" else 210.0)) < 0.6 for p in s)
            ok = (len(s) >= enaz and res_ok and not eksik and all(not p["gizli"] and p["sag_bosluk"] >= 20 for p in s)
                  and s[0]["ad"] == 1 and kagit_ok and once == sonra and not err)
            check(f"C {ad}", ok, f"{len(s)} sayfa, resim {[p['resim'] for p in s]}, eksik {eksik}, sağ {[p['sag_bosluk'] for p in s]}, kâğıt {[p['w'] for p in s]}, ekran {once}/{sonra}, hata {err}")
        except Exception as ex:
            check(f"C {ad}", False, ex)
        ctx.close()
    # D) Fontta olmayan harf
    for etiket, ad_ in (("emoji", "Ayşe Yılmaz 😀"), ("CJK", "Ayşe Yılmaz 王芳")):
        v = copy.deepcopy(ORNEK); v["personalInfo"]["fullname"] = ad_
        ctx, pg, err = sayfa(b, "", "tpl-resume", v)
        try:
            yol = uret(pg, "D-" + etiket); s = incele(yol); metin = norm(subprocess.run(["pdftotext", yol, "-"], capture_output=True, text=True).stdout)
            kapali = pg.evaluate("() => !!window.__mcvMetinKapali || !!window.__mcvMetinAktif")
            check(f"D {etiket}: resimli yol, metin tam, çift yok", all(p["resim"] >= 1 for p in s) and "Örnek Enerji" in metin and s[0]["ad"] <= 1 and not kapali and not err,
                  f"resim {[p['resim'] for p in s]}, ad {[p['ad'] for p in s]}, bayrak kaldı {kapali}, hata {err}")
        except Exception as ex:
            check(f"D {etiket}", False, ex)
        ctx.close()
    # E) Cizim bozulursa (1. ve 2. sayfa)
    for bozuk in (0, 1):
        ctx, pg, err = sayfa(b, "", "tpl-classic", uzun)
        try:
            once = pg.evaluate(GORUNEN)
            pg.evaluate("""n => { const Asil = window.jspdf.jsPDF;
                window.jspdf.jsPDF = function (...a) { const d = new Asil(...a); const o = d.setLineDashPattern;
                    d.setLineDashPattern = function () { if (window.__mcvMetinAktif && d.internal.getCurrentPageInfo().pageNumber === n + 1) throw new Error('zorla bozma'); return o.apply(d, arguments); };
                    return d; };
                Object.assign(window.jspdf.jsPDF, Asil); window.__bozGeri = () => { window.jspdf.jsPDF = Asil; }; }""", bozuk)
            s = incele(uret(pg, f"E-bozuk{bozuk + 1}")); sonra = pg.evaluate(GORUNEN)
            pg.evaluate("() => window.__bozGeri()"); s2 = incele(uret(pg, f"E-sonraki{bozuk + 1}"))
            check(f"E sayfa {bozuk + 1} bozulunca", len(s) >= 2 and all(p["resim"] >= 1 for p in s) and s[0]["ad"] == 1 and once == sonra
                  and all(p["resim"] == 0 for p in s2) and not err,
                  f"resim {[p['resim'] for p in s]}, ad {[p['ad'] for p in s]}, ekran {once}/{sonra}, sonraki {[p['resim'] for p in s2]}, hata {err}")
        except Exception as ex:
            check(f"E sayfa {bozuk + 1}", False, ex)
        ctx.close()
    # F) Word 8 dil
    for dil in DILLER:
        ctx, pg, err = sayfa(b, dil, "tpl-classic", ORNEK)
        try:
            dx = pg.evaluate("() => { const z = window.mcvDocx(); return (z instanceof Blob ? z.arrayBuffer() : Promise.resolve(z)).then(b => { const u = new Uint8Array(b); let s = ''; for (let i = 0; i < u.length; i += 8192) s += String.fromCharCode.apply(null, u.subarray(i, i + 8192)); return btoa(s); }); }")
            z = zipfile.ZipFile(io.BytesIO(base64.b64decode(dx))); d = z.read("word/document.xml").decode("utf-8")
            sorun = [k for k, v in (("tablo", "<w:tbl"), ("metin kutusu", "txbxContent"), ("çizim", "<w:drawing"), ("üst/alt bilgi", "headerReference")) if v in d]
            sorun += ["üst/alt bilgi dosyası"] if any(n.startswith(("word/header", "word/footer")) for n in z.namelist()) else []
            metin = norm(re.sub(r"<[^>]+>", " ", d)); eksik = [k for k in PARCA if k not in metin]
            check(f"F Word {dil or 'tr'}", not sorun and not eksik and not err, f"sorun {sorun}, eksik {eksik}, hata {err}")
        except Exception as ex:
            check(f"F Word {dil or 'tr'}", False, ex)
        ctx.close()
    # G) Varsayilan sablon ve Modern notu (11 dil, telefon)
    for dil in TUM_DIL:
        ctx, pg, err = sayfa(b, dil, bayrak=False, mobil=True)
        try:
            d1 = pg.evaluate("() => [window.currentCvTemplate, document.getElementById('tpl-note').hidden]")
            pg.evaluate("() => document.getElementById('tpl-btn-modern').click()"); time.sleep(0.3)
            d2 = pg.evaluate("() => [window.currentCvTemplate, document.getElementById('tpl-note').hidden, document.getElementById('tpl-note').textContent.includes('ATS')]")
            check(f"G varsayılan {dil or 'tr'}", d1 == ["tpl-classic", True] and d2 == ["", False, True] and not err, f"açılış {d1}, modern {d2}, hata {err}")
        except Exception as ex:
            check(f"G varsayılan {dil or 'tr'}", False, ex)
        ctx.close()
    # H) Arapca
    AR = {"personalInfo": {"fullname": "سارة أحمد", "profession": "أخصائية اتصال مؤسسي", "phone": "+971 50 123 4567", "email": "sara@example.com", "address": "دبي، الإمارات", "driving-license": "B"},
          "about": "ست سنوات من الخبرة في العلاقات الإعلامية والاتصال الداخلي.",
          "experience": [{"title": "أخصائية اتصال مؤسسي", "company": "شركة مثال للطاقة", "duration": "2021 - الآن", "description": "البيانات الصحفية والعلاقات الإعلامية."},
                         {"title": "مساعدة علاقات عامة", "company": "وكالة مثال", "duration": "2018 - 2021", "description": "محتوى وسائل التواصل الاجتماعي باستخدام Excel و Canva."}],
          "education": [{"institution": "جامعة الإمارات", "date": "2014-2018"}], "skills": ["العلاقات الإعلامية", "الاتصال الداخلي"],
          "languages": [{"name": "العربية", "level": "اللغة الأم"}, {"name": "الإنجليزية", "level": "متقدم"}]}
    ARAP = re.compile(r"[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]")
    import unicodedata
    ETIKET = ["الهاتف", "الإلكتروني", "العنوان"]
    def ar_karisik(d):
        # Affinda olcumu (12.12): Arapca iletisim ETIKETI telefon/e-posta ile ayni gorsel satirdayken deger ters okundu;
        # etiket ustte iken dogru. (Arapca adresle ayni satir – ust/resume – dogru okundu; harf cogunlugu kurali olcumu karsilamadi.)
        # Satir = dikey ortasi ortusen kelimeler. PDF'te Arapca sunum bicimleriyle yazilir: NFKC ile karsilastirilir.
        ws = d.get_text("words"); kotu = []
        for w in ws:
            if not ("971" in w[4] or "@" in w[4]): continue
            satir = [x for x in ws if x[1] < (w[1] + w[3]) / 2 < x[3]]
            t = " ".join(unicodedata.normalize("NFKC", x[4]) for x in satir)
            # 13.12 (Affinda): US Resume'de Arapca adres + ehliyet telefon/e-postanin 20-89 pt yanindayken telefon "4567 123 50 +971",
            # e-posta "com.example@sara" okundu; Ust sablonda 220 pt uzaktaki (ayri sutun) Arapca adres sorun cikarmadi.
            # Kural: Arapca etiket ayni satirda olmamali ve 150 pt yakininda Arapca kelime olmamali.
            yakin = [x for x in satir if ARAP.search(x[4]) and max(x[0] - w[2], w[0] - x[2]) < 150]
            if any(e in t for e in ETIKET) or yakin: kotu.append(t)
        return kotu
    for tpl in SABLON:
        ctx, pg, err = sayfa(b, "ar", tpl, AR)
        try:
            yol = uret(pg, f"H-ar-{tpl}"); s = incele(yol); d = fitz.open(yol)[0]
            karisik = ar_karisik(d)
            metin = norm(d.get_text())
            tel = re.search(r"\+971\D{0,2}50\D{0,2}123\D{0,2}4567", metin)
            check(f"H ar {tpl}", all(p["resim"] == 0 and not p["gizli"] for p in s) and "sara@example.com" in metin and tel and not karisik and not err,
                  f"resim {[p['resim'] for p in s]}, gizli {[p['gizli'][:2] for p in s]}, tel {bool(tel)}, Arapça ile aynı satırda {karisik}, hata {err}")
        except Exception as ex:
            check(f"H ar {tpl}", False, ex)
        ctx.close()
    # I) Japonca / Cince
    CJK = {"ja": ({"personalInfo": {"fullname": "髙橋 美咲", "profession": "広報担当", "phone": "090-1234-5678", "email": "misaki@example.com", "address": "東京都"},
                   "about": "広報とメディア対応の経験が6年あります。", "experience": [{"title": "広報担当", "company": "サンプル株式会社", "duration": "2021/04-", "description": "プレスリリースとメディア対応。"}],
                   "education": [{"institution": "早稲田大学", "date": "2014/04-2018/03"}], "skills": ["広報", "Excel"], "languages": [{"name": "日本語", "level": "母国語"}]},
                  ["髙橋 美咲", "090-1234-5678", "misaki@example.com", "サンプル株式会社", "早稲田大学"], ["MCVJP2"]),
           "zh": ({"personalInfo": {"fullname": "王 晓燕", "profession": "企业传播专员", "phone": "+86 138 0013 8000", "email": "xiaoyan@example.com", "address": "上海市"},
                   "about": "拥有6年媒体关系经验。", "experience": [{"title": "企业传播专员", "company": "示例能源有限公司", "duration": "2021 - 至今", "description": "撰写新闻稿。"}],
                   "education": [{"institution": "复旦大学", "date": "2014-2018"}], "skills": ["媒体关系", "Excel"], "languages": [{"name": "中文", "level": "母语"}]},
                  ["王 晓燕", "138 0013 8000", "xiaoyan@example.com", "示例能源有限公司", "复旦大学"], ["MCVZH1"])}
    for lg, (veri, anahtar, kademe) in CJK.items():
        for tpl in SABLON:
            ctx, pg, err = sayfa(b, lg, tpl, veri)
            try:
                yol = uret(pg, f"I-{lg}-{tpl}"); s = incele(yol); d = fitz.open(yol)
                metin = re.sub(r"\s+", " ", d[0].get_text()); eksik = [k for k in anahtar if k not in metin]
                fontlar = sorted({f[3] for f in d[0].get_fonts() if f[3].startswith("MCV")})
                check(f"I {lg} {tpl}", all(p["resim"] == 0 and not p["gizli"] for p in s) and not eksik and fontlar == kademe and not err,
                      f"resim {[p['resim'] for p in s]}, gizli {[p['gizli'][:2] for p in s]}, eksik {eksik}, font {fontlar}, hata {err}")
            except Exception as ex:
                check(f"I {lg} {tpl}", False, ex)
            ctx.close()
    b.close()

ozet = "\n".join(f"| {a} | {n} | {d} |" for a, n, d in rows)
print(ozet); print(f"\n{len(rows) - len(fails)}/{len(rows)} geçti ({TARAYICI})")
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        f.write(f"## ATS testi ({TARAYICI})\n\n| | Kontrol | Ayrıntı |\n|---|---|---|\n{ozet}\n")
sys.exit(1 if fails else 0)
