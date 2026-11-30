# -*- coding: utf-8 -*-
"""RZL-Liste "Offene Posten" positionsgenau parsen (SOLL und HABEN sind zwei Spalten).
Spalten laut Messung: SOLL endet bei x1 ~451, HABEN bei x1 ~544, Saldo bei ~496, BK-Kuerzel ab x0 ~553.
Selbstkontrolle: die Summe der geparsten Posten je Konto muss die Zeile "S u m m e" treffen.
Aufruf: python op_parse.py
"""
import pdfplumber, re, json, os, collections
os.chdir(os.path.dirname(os.path.abspath(__file__)))
DL = r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/daten/buha"
STAND = "November 2026 (30.11.)"

SOLL_X = (435.0, 462.0)
HABEN_X = (528.0, 555.0)
DATUM = re.compile(r"^\d\d\.\d\d\.\d{4}$")
BETRAG = re.compile(r"^-?[\d\.]+,\d\d-?$")

def zahl(t):
    neg = t.endswith("-")
    t = t.rstrip("-")
    v = float(t.replace(".", "").replace(",", "."))
    return -v if neg else v

def zeilen(seite):
    w = seite.extract_words(keep_blank_chars=False, use_text_flow=False)
    gr = collections.defaultdict(list)
    for x in w:
        gr[round(x["top"] / 3.0)].append(x)
    for k in sorted(gr):
        yield sorted(gr[k], key=lambda a: a["x0"])

def parse(datei, typ):
    posten, summen = [], []
    konto = kontoname = None
    with pdfplumber.open(os.path.join(DL, datei)) as pdf:
        seiten = len(pdf.pages)
        for si, seite in enumerate(pdf.pages):
            for zl in zeilen(seite):
                txt = " ".join(x["text"] for x in zl)
                if txt.startswith("Konto"):
                    m = re.match(r"Konto\s+(\d+)\s+(.*)", txt)
                    if m:
                        konto, kontoname = m.group(1), m.group(2).strip()
                        continue
                if txt.startswith("S u m m e"):
                    b = [x for x in zl if BETRAG.match(x["text"])]
                    s = next((zahl(x["text"]) for x in b if SOLL_X[0] <= x["x1"] <= SOLL_X[1]), 0.0)
                    h = next((zahl(x["text"]) for x in b if HABEN_X[0] <= x["x1"] <= HABEN_X[1]), 0.0)
                    summen.append((konto, s, h))
                    continue
                if txt.startswith("S a l d o") or txt.startswith("Übertrag") or txt.startswith("Uebertrag"):
                    continue
                if txt.startswith("DIFFERENZ"):
                    # RZL weist eine noch nicht verbuchte Zahlungsdifferenz aus; sie zaehlt in der Summenzeile mit (Debitor: SOLL, Kreditor: HABEN)
                    b = [x for x in zl if BETRAG.match(x["text"])]
                    if b and posten and posten[-1]["konto"] == konto:
                        v = zahl(b[0]["text"])
                        posten.append(dict(typ=typ, konto=konto, kontoname=kontoname, datum=posten[-1]["datum"], op_nr=None, beleg=None, gegkto=None,
                                           text="DIFFERENZ (Zahlungsdifferenz laut RZL)", soll=round(v, 2) if typ == "debitor" else 0.0,
                                           haben=round(v, 2) if typ == "kreditor" else 0.0, bk="DIFF", stand=STAND, _typ="op"))
                    continue
                if not zl or not DATUM.match(zl[0]["text"]):
                    continue
                b = [x for x in zl if BETRAG.match(x["text"])]
                soll = next((zahl(x["text"]) for x in b if SOLL_X[0] <= x["x1"] <= SOLL_X[1]), 0.0)
                hab = next((zahl(x["text"]) for x in b if HABEN_X[0] <= x["x1"] <= HABEN_X[1]), 0.0)
                if soll == 0.0 and hab == 0.0:
                    continue
                rest = [x for x in zl[1:] if x not in b]
                opnr = next((x["text"] for x in rest if 100 <= x["x0"] <= 145), None)
                beleg = next((x["text"] for x in rest if 142 <= x["x0"] <= 200), None)
                gegkto = next((x["text"] for x in rest if 205 <= x["x0"] <= 235), None)
                text = " ".join(x["text"] for x in rest if 233 <= x["x0"] <= 340)
                bk = next((x["text"] for x in zl if x["x0"] >= 548), None)
                posten.append(dict(typ=typ, konto=konto, kontoname=kontoname,
                                   datum="%s-%s-%s" % (zl[0]["text"][6:], zl[0]["text"][3:5], zl[0]["text"][:2]),
                                   op_nr=opnr, beleg=beleg, gegkto=gegkto, text=text.strip()[:120],
                                   soll=round(soll, 2), haben=round(hab, 2), bk=bk, stand=STAND, _typ="op"))
    return posten, summen, seiten

alles = []
for datei, typ in (("Offene Posten Debitoren_ LogiX.pdf", "debitor"), ("Offene Posten Kreditoren_ LogiX.pdf", "kreditor")):
    p, s, n = parse(datei, typ)
    alles += p
    ps = sum(x["soll"] for x in p); ph = sum(x["haben"] for x in p)
    ss = sum(x[1] for x in s); sh = sum(x[2] for x in s)
    print("=== %s (%d Seiten) ===" % (datei, n))
    print("   Posten geparst: %d ueber %d Konten" % (len(p), len({x['konto'] for x in p})))
    print("   SOLL  geparst %12.2f | laut Summenzeilen %12.2f | Differenz %10.2f" % (ps, ss, ps - ss))
    print("   HABEN geparst %12.2f | laut Summenzeilen %12.2f | Differenz %10.2f" % (ph, sh, ph - sh))
    # Kontrolle je Konto
    proKonto = collections.defaultdict(lambda: [0.0, 0.0])
    for x in p:
        proKonto[x["konto"]][0] += x["soll"]; proKonto[x["konto"]][1] += x["haben"]
    abw = [(k, round(v[0], 2), round(v[1], 2), a, b) for k, a, b in s
           for v in [proKonto.get(k, [0.0, 0.0])] if abs(v[0] - a) > 0.02 or abs(v[1] - b) > 0.02]
    print("   Konten mit Abweichung: %d von %d" % (len(abw), len(s)))
    for x in abw[:6]:
        print("      Konto %s: geparst %.2f/%.2f, Liste %.2f/%.2f" % x)
    print("")

json.dump(alles, open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/out/op_kw49.json", "w", encoding="utf-8"), ensure_ascii=False)
print("op_kw49.json geschrieben:", len(alles), "Posten")
