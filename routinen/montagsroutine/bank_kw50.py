# -*- coding: utf-8 -*-
"""Kontoauszuege (Volksbank Tirol) und A.B.S.-Zahlungsavis parsen."""
import pdfplumber, re, json, os, glob, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
os.chdir(os.path.dirname(os.path.abspath(__file__)))
ZIEL = r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw50/daten/bank"

def zahl(t):
    neg = t.strip().endswith("-")
    v = float(t.strip().rstrip("-").replace(".", "").replace(",", "."))
    return -v if neg else v

# ---------------- Kontoauszuege ----------------
ausz = []
for f in sorted(glob.glob(os.path.join(ZIEL, "*.pdf"))):
    name = os.path.basename(f)
    m = re.match(r"([A-Z]{2}\d+)_EUR_(\d{4})(\d+)\.pdf", name)
    iban, jahr, nr = m.group(1), int(m.group(2)), int(m.group(3))
    with pdfplumber.open(f) as pdf:
        seiten = len(pdf.pages)
        t = "\n".join(p.extract_text() or "" for p in pdf.pages)
    dat = re.search(r"KONTOAUSZUG\s*\n?.*?vom (\d\d)\.(\d\d)\.(\d{4})", t, re.S)
    alt = re.search(r"Alter Saldo per (\d\d)\.(\d\d)\.(\d{4})\s+([\d\.,]+-?)", t)
    gut = re.search(r"Summe der Gutschriften\s+([\d\.,]+-?)", t)
    las = re.search(r"Summe der Lastschriften\s+([\d\.,]+-?)", t)
    neu = re.search(r"Neuer Saldo zu Ihren (Gunsten|Lasten)\s*\n?\s*EUR\s+([\d\.,]+-?)", t)
    ns = zahl(neu.group(2)) if neu else None
    if neu and neu.group(1) == "Lasten" and ns is not None: ns = -abs(ns)
    ausz.append(dict(konto_iban=iban, jahr=jahr, auszug_nr=nr,
                     auszug_datum="%s-%s-%s" % (dat.group(3), dat.group(2), dat.group(1)) if dat else None,
                     alter_saldo=zahl(alt.group(4)) if alt else None,
                     neuer_saldo=ns,
                     gutschriften=zahl(gut.group(1)) if gut else None,
                     lastschriften=zahl(las.group(1)) if las else None,
                     status="importiert", seiten=seiten))
for a in ausz: a["_typ"]="bank"
json.dump(ausz, open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw50/out/bank_kw50.json", "w", encoding="utf-8"), ensure_ascii=False)
print("=== Kontoauszuege ===")
print("%-6s %-12s %12s %12s %12s %12s %6s" % ("Nr", "Datum", "alter Saldo", "Gutschr.", "Lastschr.", "neuer Saldo", "Seiten"))
for a in ausz:
    print("%-6d %-12s %12.2f %12.2f %12.2f %12.2f %6d" % (
        a["auszug_nr"], a["auszug_datum"], a["alter_saldo"] or 0, a["gutschriften"] or 0,
        a["lastschriften"] or 0, a["neuer_saldo"] or 0, a["seiten"]))
# Kontrolle: alter Saldo + Gutschriften + Lastschriften = neuer Saldo
print("")
for a in ausz:
    soll = (a["alter_saldo"] or 0) + (a["gutschriften"] or 0) + (a["lastschriften"] or 0)
    ok = abs(soll - (a["neuer_saldo"] or 0)) < 0.02
    print("   Auszug %d: %.2f %s %.2f" % (a["auszug_nr"], soll, "=" if ok else "!=", a["neuer_saldo"] or 0))

