"""TL-Managementliste als Text-PDF (Microsoft Print to PDF) -> JSON fuer logix.kunden_limits.

Aufruf: python -I parse_mgmt_pdf.py <Managementliste.pdf> <ausgabe.json> <stand JJJJ-MM-TT>
- Kopfzeile nur auf Seite 1 bzw. beim Listenwechsel; Spalten sind auf allen Seiten gleich.
- Betraege rechtsbuendig, Tausender = Leerzeichen -> Zuordnung ueber x1 (rechter Rand).
- Name und Ort brechen um; Datensaetze laufen ueber Seitenwechsel.
- Summenkontrolle je Liste gegen die Zeile "Summe:" (Saldo, Saldo Kreditor, Betrag).
- liste wird direkt als rot/gelb/gruen geschrieben (Falle 26.10.: nicht rote/gelbe/gruene).
"""
import json
import re
import sys

import pdfplumber

LISTEN = {"Rote": "rot", "Gelbe": "gelb", "Grüne": "gruen"}
NR = re.compile(r"^\d{3,6}$")
ZAHL = re.compile(r"^-?\d{1,3}$")


def betrag(tokens):
    if not tokens:
        return None
    s = "".join(tokens)
    if not re.fullmatch(r"-?\d+", s):
        raise ValueError(f"kein Betrag: {tokens}")
    return int(s)


def spalten(z):
    """Ordnet Woerter einer Zeile den Spalten zu."""
    out = {"nr": [], "name": [], "ort": [], "limit": [], "saldo": [], "kred": [], "betrag": [], "imp": []}
    for w in z:
        x0, x1, t = w["x0"], w["x1"], w["text"]
        if x0 < 95:
            out["nr"].append(t)
        elif x0 < 222:
            out["name"].append(t)
        elif x0 < 300 and not ZAHL.match(t):
            out["ort"].append(t)
        elif x0 >= 515 and re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", t):
            out["imp"].append(t)
        elif x1 <= 345:
            out["limit"].append(t)
        elif x1 <= 400:
            out["saldo"].append(t)
        elif x1 <= 460:
            out["kred"].append(t)
        elif x1 <= 513:
            out["betrag"].append(t)
        else:
            raise ValueError(f"Wort ausserhalb der Spalten: {t}@{x0:.0f}-{x1:.0f}")
    # Tausendergruppen: nur die linke Gruppe darf 1-3 Stellen haben, alle weiteren genau 3.
    # Zahlen davor gehoeren zum Ort (Falle 07.12.2026: "PRAHA 4" + "2 000" wurde 42.000).
    lim = out["limit"]
    if len(lim) > 1:
        i = len(lim) - 1
        while i > 0 and re.fullmatch(r"\d{3}", lim[i]):
            i -= 1
        if i > 0:
            out["ort"].extend(lim[:i])
            out["limit"] = lim[i:]
    return out


def main(pdf_pfad, aus, stand):
    rows, summen, liste, akt = [], {}, None, None
    with pdfplumber.open(pdf_pfad) as pdf:
        for pn, pg in enumerate(pdf.pages, 1):
            # Zeilen clustern: Woerter mit < 2,5 pt Hoehenabstand gehoeren zusammen (Summe-Zeile 218,3/218,7)
            zeilen, start = {}, None
            for w in sorted(pg.extract_words(), key=lambda w: w["top"]):
                if start is None or w["top"] - start > 2.5:
                    start = w["top"]
                zeilen.setdefault(start, []).append(w)
            for top in sorted(zeilen):
                z = sorted(zeilen[top], key=lambda w: w["x0"])
                txt = [w["text"] for w in z]
                if txt[0] == "powered":
                    continue
                if len(txt) == 2 and txt[1] == "Liste" and txt[0] in LISTEN and z[0]["x0"] < 60:
                    liste, akt = LISTEN[txt[0]], None
                    continue
                if liste is None or txt[0] in ("KundenNr", "OP-Betrag"):
                    continue
                if txt[0] == "Summe:":
                    sp = spalten(z[1:])
                    summen[liste] = dict(saldo=betrag(sp["saldo"]), kred=betrag(sp["kred"]), betrag=betrag(sp["betrag"]))
                    akt = None
                    continue
                sp = spalten(z)
                if sp["nr"]:
                    if len(sp["nr"]) != 1 or not NR.match(sp["nr"][0]):
                        raise SystemExit(f"S.{pn} {top}: Kundennr? {txt}")
                    akt = {
                        "kundennr": int(sp["nr"][0]),
                        "name_t": [" ".join(sp["name"])],
                        "ort_t": [" ".join(sp["ort"])] if sp["ort"] else [],
                        "kreditlimit": betrag(sp["limit"]),
                        "saldo": betrag(sp["saldo"]),
                        "saldo_kreditor": betrag(sp["kred"]),
                        "op_fibu": betrag(sp["betrag"]),
                        "importiert": sp["imp"][0] if sp["imp"] else None,
                        "liste": liste,
                        "stand": stand,
                        "seite": pn,
                    }
                    rows.append(akt)
                else:
                    if akt is None:
                        raise SystemExit(f"S.{pn} {top}: Folgezeile ohne Datensatz {txt}")
                    if any(sp[k] for k in ("limit", "saldo", "kred", "betrag", "imp")):
                        raise SystemExit(f"S.{pn} {top}: Betraege in Folgezeile {txt}")
                    if sp["name"]:
                        akt["name_t"].append(" ".join(sp["name"]))
                    if sp["ort"]:
                        akt["ort_t"].append(" ".join(sp["ort"]))
    for r in rows:
        r["name"] = " ".join(r.pop("name_t"))
        r["ort"] = " ".join(r.pop("ort_t"))
        for k in ("saldo", "saldo_kreditor", "op_fibu"):  # kreditlimit bleibt leer, wenn TL keins hat (wie fruehere Staende)
            if r[k] is None:
                r[k] = 0
    fehler = 0
    for l in ("rot", "gelb", "gruen"):
        x = [r for r in rows if r["liste"] == l]
        s = summen.get(l)
        ist = dict(saldo=sum(r["saldo"] for r in x), kred=sum(r["saldo_kreditor"] for r in x), betrag=sum(r["op_fibu"] for r in x))
        ok = s is not None and all(abs(ist[k] - s[k]) <= 2 for k in ist)
        fehler += not ok
        print(f"{l:6s} {len(x):3d} Kunden | Saldo {ist['saldo']:>10,} (Summe {s and s['saldo']}) | Kreditor {ist['kred']:>8,} ({s and s['kred']}) | OP {ist['betrag']:>10,} ({s and s['betrag']}) {'OK' if ok else 'ABWEICHUNG'}")
    nrs = [r["kundennr"] for r in rows]
    dup = sorted({n for n in nrs if nrs.count(n) > 1})
    ohne_ort = [r["kundennr"] for r in rows if not r["ort"]]
    print("Kunden gesamt", len(rows), "| doppelt", dup, "| ohne Ort", ohne_ort)
    gross = [(r["kundennr"], r["kreditlimit"]) for r in rows if (r["kreditlimit"] or 0) > 300000 or (r["kreditlimit"] or 0) % 500]
    if gross:
        print("PRUEFEN Kreditlimit ungewoehnlich:", gross)
    if fehler or dup:
        raise SystemExit("Kontrolle fehlgeschlagen - nichts geschrieben")
    with open(aus, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False)
    print("geschrieben:", aus)


if __name__ == "__main__":
    main(*sys.argv[1:4])
