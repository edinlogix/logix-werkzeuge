# -*- coding: utf-8 -*-
"""Einzelbuchungen aus Volksbank-Kontoauszuegen (PDF) -> bankbuchungen_kw48.json; Kontrolle je Auszug gegen Gutschriften/Lastschriften."""
import pdfplumber, re, json, glob, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
os.chdir(os.path.dirname(os.path.abspath(__file__)))
START = re.compile(r"^(\d\d)\.(\d\d) (.*?) ?(\d\d\.\d\d) ([\d\.]+,\d\d-?)$")
STOP = re.compile(r"^(AT64 4239|VBOEATWWINN|IBAN BIC Filiale|\d{4}R$|8566805630|:\.rnkoD|\d+/\d+$|\d{6}$|Wir ersuchen|Einwände innerhalb|Neuer Saldo)")
def zahl(t):
    neg = t.endswith("-"); v = float(t.rstrip("-").replace(".", "").replace(",", ".")); return -v if neg else v
out, kontrolle = [], []
dateien = sorted(set(glob.glob(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/daten/bank/*.pdf")), key=lambda f: int(re.search(r"_(\d{4})(\d+)\.pdf", f).group(2)))
for f in dateien:
    m = re.search(r"([A-Z]{2}\d+)_EUR_(\d{4})(\d+)\.pdf", os.path.basename(f)); iban, jahr, nr = m.group(1), int(m.group(2)), int(m.group(3))
    with pdfplumber.open(f) as pdf: seiten = [p.extract_text() or "" for p in pdf.pages]
    t_all = "\n".join(seiten)
    gut = re.search(r"Summe der Gutschriften\s+([\d\.,]+-?)", t_all); las = re.search(r"Summe der Lastschriften\s+([\d\.,]+-?)", t_all)
    akt = None; buch = []
    for s in seiten:
        drin = False
        for z in s.split("\n"):
            z = z.strip()
            if z.startswith("Datum Buchungstext Wert Betrag"): drin = True; continue
            if not drin: continue
            if STOP.match(z): akt = None; drin = not z.startswith(("AT64 4239", "Neuer Saldo")) and drin; 
            if STOP.match(z): continue
            mm = START.match(z)
            if mm:
                akt = dict(konto_iban=iban, auszug_jahr=jahr, auszug_nr=nr, buchung_datum="%d-%s-%s" % (jahr, mm.group(2), mm.group(1)),
                           betrag=zahl(mm.group(5)), zeilen=[mm.group(3).strip()])
                buch.append(akt)
            elif akt is not None and z:
                akt["zeilen"].append(z)
    for b in buch:
        erste, rest = b["zeilen"][0], b["zeilen"][1:]
        txt = (erste + (" | " + " ".join(rest) if rest else "")).strip()
        gi = re.search(r"IBAN: ([A-Z]{2}[\d ]{10,40}[\dA-Z])", txt)
        b["buchungstext"] = txt[:1000]; b["gegen_iban"] = gi.group(1).replace(" ", "") if gi and not gi.group(1).replace(" ", "").startswith("AT644239") else None
        b["ocr_hinweis"] = None; del b["zeilen"]
    sg = round(sum(b["betrag"] for b in buch if b["betrag"] > 0), 2); sl = round(sum(b["betrag"] for b in buch if b["betrag"] < 0), 2)
    eg = zahl(gut.group(1)) if gut else 0.0; el = zahl(las.group(1)) if las else 0.0
    ok = abs(sg - eg) < 0.01 and abs(sl - el) < 0.01
    kontrolle.append((nr, len(buch), sg, eg, sl, el, ok)); out += buch
for k in kontrolle: print("Auszug %d: %2d Buchungen | Gutschr. %10.2f (Auszug %10.2f) | Lastschr. %11.2f (Auszug %11.2f) %s" % (k[0], k[1], k[2], k[3], k[4], k[5], "OK" if k[6] else "ABWEICHUNG"))
print("gesamt:", len(out), "Buchungen aus", len(kontrolle), "Auszuegen | alle OK:", all(k[6] for k in kontrolle))
for x in out: x["_typ"]="bankbuchung"
json.dump(out, open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/out/bankbuchungen_kw49.json", "w", encoding="utf-8"), ensure_ascii=False)
