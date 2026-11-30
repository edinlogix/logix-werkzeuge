"""RZL-Ergebnisuebersicht (Text-PDF) -> JSON fuer logix.ker_rzl.
Aufruf: python -I ker_parse_pdf.py <pdf> <ausgabe.json> <monat JJJJ-MM-01>
Nimmt je Position Monat und kumuliert (Spalten 1 und 3); Vorjahr wird ignoriert."""
import json, re, sys
import pdfplumber
Z = re.compile(r"^(.+?) (-?[\d.]+) (-?\d+,\d\d) (-?[\d.]+) (-?\d+,\d\d) (-?[\d.]+) (-?\d+,\d\d) (-?[\d.]+) (-?\d+,\d\d)$")
pdf, aus, monat = sys.argv[1:4]
rows = []
with pdfplumber.open(pdf) as d:
    for p in d.pages:
        for l in (p.extract_text() or "").split("\n"):
            m = Z.match(l.strip())
            if m:
                rows.append({"monat": monat, "position": m.group(1), "wert_monat": int(m.group(2).replace(".", "")),
                             "wert_kumuliert": int(m.group(4).replace(".", ""))})
w = {r["position"]: r for r in rows}
def chk(name, teile, feld):
    s = sum(w[t][feld] for t in teile if t in w); return name, w[name][feld], s
aufw = [r["position"] for r in rows[rows.index(w["Rohgewinn"]) + 1: rows.index(w["Summe Aufwendungen"])]]
for feld in ("wert_monat", "wert_kumuliert"):
    print(feld, chk("Summe Erlöse", ["Produktionserlöse", "Leistungserlöse", "Erlösschmälerungen"], feld),
          chk("Summe Aufwendungen", aufw, feld),
          "Roh", w["Summe Erlöse"][feld] - w["Summe Wareneinkauf"][feld], w["Rohgewinn"][feld],
          "Zw", w["Rohgewinn"][feld] - w["Summe Aufwendungen"][feld], w["Zwischenergebnis"][feld])
json.dump(rows, open(aus, "w", encoding="utf-8"), ensure_ascii=False)
print(len(rows), "Positionen:", ascii([r["position"] for r in rows]))
