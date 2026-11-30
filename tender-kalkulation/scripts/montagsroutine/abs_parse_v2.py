# -*- coding: utf-8 -*-
"""A.B.S.-Zahlungsbericht „Währungszahlungen“ (001-594-zah-*.pdf) -> JSON für logix.factoring_zahlungen.
Neu gebaut 09.11.2026 (Original vom 26.10. nicht mehr vorhanden). Liest die Textzeilen direkt aus dem Inhaltsstrom,
weil pdfplumber/pypdf/PyMuPDF die WinAnsi-Umlaute dieser PDFs als U+FFFD liefern.
Aufruf: python -I abs_parse_v2.py <pdf> <ausgabe.json> <JJJJ-MM>
Vorzeichen wie im Bericht (Zahlungen negativ, Rückbelastungen positiv). Selbstkontrolle je Land gegen „Summe pro Währung“."""
import re, sys, io, json, collections
from decimal import Decimal as D
import pypdf
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
pdf, ziel, zeitraum = sys.argv[1], sys.argv[2], sys.argv[3]

TJ = re.compile(rb"([-\d.]+) ([-\d.]+) Tm\s*\(((?:\\.|[^\\)])*)\)\s*Tj")
def entstring(b):
    b = re.sub(rb"\\([nrtbf()\\])", lambda m: {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}.get(m.group(1), m.group(1)), b)
    b = re.sub(rb"\\([0-7]{1,3})", lambda m: bytes([int(m.group(1), 8)]), b)
    return b.decode("cp1252")

def zahl(t):
    neg = t.endswith("-"); v = D(t.rstrip("-").replace(".", "").replace(",", "."))
    return -v if neg else v

r = pypdf.PdfReader(pdf)
zeilen = []
for p in r.pages:
    d = p.get_contents().get_data()
    z = [(float(m.group(2)), float(m.group(1)), entstring(m.group(3))) for m in TJ.finditer(d)]
    # Courier-Zeilen: gleiche y = gleiche Zeile; PDF-y wächst nach oben
    gr = collections.OrderedDict()
    for y, x, t in sorted(z, key=lambda a: (-a[0], a[1])):
        gr.setdefault(round(y, 1), []).append(t)
    zeilen += [" ".join(s.strip() for s in v) for v in gr.values()]

KUNDE = re.compile(r"^(\d+)/(\d+)\s+(.+)$")
ZAHL = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})\s+(-?[\d.]+,\d\d-?)\s+(-?[\d.]+,\d\d-?)\s+(-?[\d.]+,\d\d-?)$")
SUMME = re.compile(r"^Summe pro W.hrung:\s+(-?[\d.]+,\d\d-?)\s+EUR\s+(-?[\d.]+,\d\d-?)\s+EUR\s+(-?[\d.]+,\d\d-?)\s+EUR")
LAND = re.compile(r"^L a n d:\s+(.+)$")
ZR = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4}) - (\d{1,2})\.(\d{1,2})\.(\d{4})$")

rows, kontrollen = [], []
land = kunde = None; summe_land = collections.defaultdict(lambda: [D(0), D(0), D(0), 0]); bericht_zr = None
for z in zeilen:
    z = z.strip()
    if not z: continue
    m = ZR.match(z)
    if m and bericht_zr is None: bericht_zr = z
    m = LAND.match(z)
    if m:
        # Seitenkopf wiederholt das Land; ein Kunde kann über den Seitenwechsel weiterlaufen
        if m.group(1).strip() != land: kunde = None
        land = m.group(1).strip(); continue
    m = KUNDE.match(z)
    if m and not ZAHL.match(z):
        kunde = dict(debitor_nr=int(m.group(1)), sub_nr=m.group(2), kunde_name=m.group(3).strip(), uid=None); continue
    if z.startswith("UID:") and kunde is not None:
        kunde["uid"] = z[4:].strip() or None; continue
    m = ZAHL.match(z)
    if m:
        assert kunde is not None and land is not None, z
        zb, sk, ab = zahl(m.group(4)), zahl(m.group(5)), zahl(m.group(6))
        rows.append(dict(land=land, debitor_nr=kunde["debitor_nr"], sub_nr=kunde["sub_nr"], kunde_name=kunde["kunde_name"], uid=kunde["uid"],
                         zahldatum="%s-%02d-%02d" % (m.group(3), int(m.group(2)), int(m.group(1))),
                         zahlbetrag=float(zb), skonto=float(sk), abzuege=float(ab), zeitraum=zeitraum))
        s = summe_land[land]; s[0] += zb; s[1] += sk; s[2] += ab; s[3] += 1
        continue
    m = SUMME.match(z)
    if m:
        kontrollen.append((land, zahl(m.group(1)), zahl(m.group(2)), zahl(m.group(3))))

fehler = 0
print("Bericht:", bericht_zr, "| Zeilen:", len(rows), "| Länder:", len(summe_land))
# Ein Land kann über mehrere Seiten laufen; „Summe pro Währung“ steht am Ende des Landes
for land_k, a, b, c in kontrollen:
    s = summe_land[land_k]
    ok = s[0] == a and s[1] == b and s[2] == c
    if not ok: fehler += 1
    print(f"   {land_k:<16} {s[3]:>4} Zeilen  Zahlbetrag {s[0]:>13} (Liste {a:>13})  Skonto {s[1]:>9} ({b:>9})  Abzüge {s[2]:>10} ({c:>10})  {'OK' if ok else 'ABWEICHUNG'}")
fehlt = set(summe_land) - {k[0] for k in kontrollen}
if fehlt: fehler += 1; print("   Länder ohne Summenzeile:", fehlt)
print("Gesamt Zahlbetrag %s | Skonto %s | Abzüge %s | ohne Debitor-Nr: %d | Rückbelastungen (positiv): %d" % (
    sum(D(str(x["zahlbetrag"])) for x in rows), sum(D(str(x["skonto"])) for x in rows), sum(D(str(x["abzuege"])) for x in rows),
    sum(1 for x in rows if x["debitor_nr"] == 0), sum(1 for x in rows if x["zahlbetrag"] > 0)))
print("Fehler:", fehler)
if fehler == 0:
    json.dump(rows, open(ziel, "w", encoding="utf-8"), ensure_ascii=False); print("geschrieben:", ziel)
