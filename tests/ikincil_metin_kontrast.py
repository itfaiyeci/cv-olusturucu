# -*- coding: utf-8 -*-
"""İkincil metin (PDF tarihleri --cv-text-muted, dil seviyesi --cv-sidebar-text-muted) kâğıt/tarama ve ATS için
yeterince koyu olmalı (26.12, mobilcv-veri #48 kurucu kararı; yazıcı 'Belge' modunda açık gri soluyordu).
Kontrol: 4 temada iki muted değişken beyazda ≥4.5:1 (WCAG AA), ama metin birincil kadar koyu DEĞİL (hiyerarşi korunur).
Editör görünümünde de tarih/dil-seviyesi gri'si ≥4.5:1. Tarayıcı gerektirir."""
import os, sys, time
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/'; hata = 0
def L(c):
    c = int(c) / 255; return c/12.92 if c <= 0.03928 else ((c+0.055)/1.055)**2.4
def cr(r, g, b):
    l = 0.2126*L(r)+0.7152*L(g)+0.0722*L(b); return round(1.05/(l+0.05), 2)
def yaz(ok, ad, x=''):
    global hata; hata += not ok; print(f"| {'✅' if ok else '❌'} | {ad} | {x} |", flush=True)
RGB = "c=>{const m=getComputedStyle(document.body).getPropertyValue(c).trim().match(/\\d+/g)||getComputedStyle(probe).getPropertyValue(c).trim().match(/\\d+/g);return m?m.slice(0,3).map(Number):null}"
with sync_playwright() as pw:
    b = getattr(pw, os.environ.get('MCV_TARAYICI', 'chromium')).launch(); g = b.new_page()
    g.goto(BASE, wait_until='load', timeout=60000); time.sleep(1)
    for tema in ('', 'theme-mono', 'theme-emerald', 'theme-executive'):
        r = g.evaluate("""t=>{const p=document.createElement('div');p.className='a4-container '+t;document.body.appendChild(p);
            const gv=n=>{const m=getComputedStyle(p).getPropertyValue(n).trim().match(/#?([0-9a-fA-F]{6})|(\\d+),?\\s*(\\d+),?\\s*(\\d+)/);const v=getComputedStyle(p).getPropertyValue(n).trim();
            let h=v.replace('#','');if(/^[0-9a-fA-F]{6}$/.test(h))return[parseInt(h.slice(0,2),16),parseInt(h.slice(2,4),16),parseInt(h.slice(4,6),16)];const mm=v.match(/\\d+/g);return mm?mm.slice(0,3).map(Number):null};
            const o={muted:gv('--cv-text-muted'),smuted:gv('--cv-sidebar-text-muted'),prim:gv('--cv-text-primary')};p.remove();return o}""", tema)
        ad = tema or 'klasik'
        for k in ('muted', 'smuted'):
            v = r[k]; c = cr(*v); yaz(c >= 4.5, f'{ad}: {k} AA (≥4.5:1)', f'{v} → {c}:1')
        pc = cr(*r['prim']); yaz(cr(*r['muted']) < pc, f'{ad}: muted birincilden açık (hiyerarşi)', f"muted {cr(*r['muted'])} < prim {pc}")
    # editör görünümü (a4 dışı) tarih + dil seviyesi
    for sel, ad in (('.experience-duration', 'editör tarih'), ('.language-level', 'editör dil-seviyesi')):
        v = g.evaluate("""s=>{let e=document.querySelector(s);if(!e){e=document.createElement('div');e.className=s.slice(1);document.body.appendChild(e);}
            const m=getComputedStyle(e).color.match(/\\d+/g);return m?m.slice(0,3).map(Number):null}""", sel)
        if v: yaz(cr(*v) >= 4.5, f'{ad} AA (≥4.5:1)', f'{v} → {cr(*v)}:1')
    b.close()
print(f"\nSONUC: {'GECTI' if not hata else f'{hata} HATA'}"); sys.exit(1 if hata else 0)
