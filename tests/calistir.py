# -*- coding: utf-8 -*-
"""CI test calistirici (26.12): testleri dengeli parcalara boler; her parca ayri iste paralel calisir.
Neden: tek iste toplam 52 dk suruyordu, sinir 55 dk idi.
- Yeni test yazinca LISTE'ye ekle. tests/ altinda olup ne LISTE'de ne CI_DISI'nda olan dosya HATA sayilir (test sessizce unutulmasin).
- Bir test kalirsa digerleri yine calisir; sonda kalanlar yazilir ve cikis kodu 1 olur.
Kullanim: MCV_TARAYICI=chromium python3 tests/calistir.py 1/3 http://localhost:8000/     (yalniz plan: --plan)"""
import os, subprocess, sys, time
IKI, CR = ('chromium', 'webkit'), ('chromium',)
# (dosya, ek ortam, tarayicilar, yaklasik saniye: 26.12 WebKit olcumu; yalniz dengeleme icin)
LISTE = [
    ('tek_sayfa', {}, IKI, 60), ('smoke', {}, IKI, 189), ('guvenlik_test', {}, CR, 160), ('ats', {}, IKI, 262), ('ats_sayfa_sonu', {}, IKI, 137),
    ('ats_harf_araligi', {}, IKI, 136), ('katman_bosluk', {}, IKI, 85), ('katman_bosluk', {'MCV_METINPDF': '1'}, IKI, 87),
    ('ats_ar_sayfa', {}, IKI, 313), ('ats_onyukle', {}, IKI, 50), ('ats_varsayilan', {}, IKI, 46), ('ats_yayin_guvence', {}, IKI, 48),
    ('ats_ios_yazi', {}, CR, 45), ('bos_bolum_boslugu', {}, IKI, 61), ('kalicilik', {}, IKI, 77), ('senaryo', {}, IKI, 209),
    ('dil_sayfasi', {}, IKI, 67), ('araclar', {}, IKI, 121), ('mesajlar', {}, IKI, 47), ('kullanici', {}, IKI, 207),
    ('mobil_yazi', {}, IKI, 59), ('tarih_yazim', {}, IKI, 104), ('tarih_ay', {}, IKI, 150), ('tarih_ipucu', {}, IKI, 90), ('eposta_bolunme', {}, IKI, 136), ('sosyal_adres', {}, IKI, 176),
    ('yapistir', {}, IKI, 20), ('onizleme_kayit', {}, IKI, 90), ('modern_katman', {}, IKI, 16), ('modern_baslik', {}, IKI, 170), ('modern_ekran', {}, IKI, 25), ('numero_isareti', {}, IKI, 35), ('deneyimsiz', {}, IKI, 19),
    ('modern_boyut', {}, IKI, 13), ('bolum_boslugu', {}, IKI, 47), ('modern_sayfa_sonu', {}, IKI, 131), ('ham_dil', {}, IKI, 1),
    ('yardim_kapanma', {}, IKI, 40), ('yetenek_sade', {}, IKI, 60), ('sablon_secimi', {}, IKI, 150), ('sablon_gidis_donus', {}, IKI, 30), ('yedek_sablon', {}, IKI, 134), ('sosyal_pdf', {}, IKI, 46), ('sosyal_etiket', {}, IKI, 60), ('ios_yazi', {}, CR, 35), ('arapca_yon', {}, IKI, 37), ('arapca_etiket', {}, IKI, 40), ('ceviri', {}, CR, 1), ('ikincil_metin_kontrast', {}, CR, 12), ('dil_baglanti', {}, IKI, 25), ('okuyucu_bosluk', {}, IKI, 60), ('acilis_kaymasi', {}, IKI, 30), ('arapca_sayi', {}, IKI, 90), ('modern_renk', {}, IKI, 80), ('sayfa_sonu_kararli', {}, IKI, 70),
]
CI_DISI = {'calistir': 'bu dosya', 'gorunum_veri': 'veri', 'kisa_veri': 'veri', 'gorunum_denetim': '443 PDF, iki parcada ~8 dk, elle (MCV_DIL ile bolunur)',
           'gorunum_veri_kontrol': 'elle', 'guvenlik_kontrol': 'ayri is (guvenlik, butunluk) ve yayin kapisi'}
ADRESSIZ = {'ham_dil', 'ceviri'}  # sunucu adresi almayanlar

def parcalar(tarayici, n):
    p = [[0, []] for _ in range(n)]
    for t in sorted((t for t in LISTE if tarayici in t[2]), key=lambda t: -t[3]):
        k = min(p, key=lambda q: q[0]); k[0] += t[3]; k[1].append(t)
    return p

def main():
    arg = [a for a in sys.argv[1:] if a != '--plan']
    parca, n = (int(x) for x in (arg[0] if arg else '1/1').split('/'))
    adres = arg[1] if len(arg) > 1 else 'http://localhost:8000/'
    tarayici = os.environ.get('MCV_TARAYICI', 'chromium'); kok = os.path.dirname(os.path.abspath(__file__))
    dosyalar = {f[:-3] for f in os.listdir(kok) if f.endswith('.py')}; bilinen = {t[0] for t in LISTE} | set(CI_DISI)
    if dosyalar != bilinen:
        print('HATA: listede olmayan test:', sorted(dosyalar - bilinen), '| dosyasi olmayan kayit:', sorted(bilinen - dosyalar)); return 1
    if not 1 <= parca <= n: print('HATA: parca', arg[0]); return 1
    p = parcalar(tarayici, n)
    print(f'{tarayici} plan: ' + ' | '.join(f'{i}/{n}: {len(q[1])} test ~{q[0] // 60} dk' for i, q in enumerate(p, 1)), flush=True)
    if '--plan' in sys.argv:
        for i, q in enumerate(p, 1): print(i, [t[0] + ('+' if t[1] else '') for t in q[1]])
        return 0
    kalan, sure = [], []
    for ad, ortam, _, _ in p[parca - 1][1]:
        etiket = ad + ''.join(f' {k}={v}' for k, v in ortam.items()); print(f'\n===== {etiket}', flush=True); t0 = time.time()
        kod = subprocess.run([sys.executable, os.path.join(kok, ad + '.py')] + ([] if ad in ADRESSIZ else [adres]), env={**os.environ, **ortam}).returncode
        sure.append((etiket, time.time() - t0, kod))
        if kod: kalan.append(etiket)
    print(f'\n===== OZET {tarayici} {parca}/{n}')
    for e, s, k in sure: print(f"| {'❌' if k else '✅'} | {e} | {s:.0f} sn |")
    print('KALAN: ' + ', '.join(kalan) if kalan else 'HEPSI GECTI')
    return 1 if kalan else 0

if __name__ == '__main__': sys.exit(main())
