"""R+V-Limitliste (Text-PDF aus dem Kreditportal, jsPDF) -> JSON.

Aufruf: python -I parse_rv_pdf.py <limite.pdf> <ausgabe.json>
Spalten ueber x-Anker der Kopfzeile (Kunde | Limit in EUR | Gueltig ab | Gueltig bis | Referenz | Status).
Ein Datensatz beginnt mit einer Zeile, die Limit + Gueltig-ab traegt; die folgenden Zeilen der
Kunde-Spalte sind Namensfortsetzung, die letzte davon ist der Ort. Datensaetze koennen ueber
Seitenwechsel laufen.
"""
import json
import re
import sys

import pdfplumber

BETRAG = re.compile(r"^\d{1,3}(\.\d{3})*$")
DATUM = re.compile(r"^\d{2}\.\d{2}\.\d{4}$")


def iso(d):
    t, m, j = d.split(".")
    return f"{j}-{m}-{t}"


def main(pdf_pfad, aus):
    saetze = []
    aktuell = None
    seiten_info = []
    with pdfplumber.open(pdf_pfad) as pdf:
        for pn, pg in enumerate(pdf.pages, 1):
            ws = pg.extract_words()
            kopf = [w for w in ws if w["text"] == "Kunde"]
            if not kopf:
                raise SystemExit(f"Seite {pn}: keine Kopfzeile")
            kopf_top = kopf[0]["top"]
            anker = {}
            for w in ws:
                if abs(w["top"] - kopf_top) < 3:
                    anker.setdefault(w["text"], w["x0"])
            x_limit = anker["Limit"] - 10
            x_ab = 290
            x_bis = 355
            x_ref = anker["Referenz"] - 5
            x_status = anker["Status"] - 5
            zeilen = {}
            for w in ws:
                if w["top"] <= kopf_top + 3:
                    continue
                zeilen.setdefault(round(w["top"]), []).append(w)
            n_start = 0
            for top in sorted(zeilen):
                z = sorted(zeilen[top], key=lambda w: w["x0"])
                kunde = [w["text"] for w in z if w["x0"] < x_limit]
                lim = [w["text"] for w in z if x_limit <= w["x0"] < x_ab]
                ab = [w["text"] for w in z if x_ab <= w["x0"] < x_bis]
                bis = [w["text"] for w in z if x_bis <= w["x0"] < x_ref]
                ref = [w["text"] for w in z if x_ref <= w["x0"] < x_status]
                st = [w["text"] for w in z if w["x0"] >= x_status]
                if lim and ab:
                    if not (len(lim) == 1 and BETRAG.match(lim[0]) and len(ab) == 1 and DATUM.match(ab[0])):
                        raise SystemExit(f"Seite {pn} Zeile {top}: unerwartet {lim} {ab}")
                    aktuell = {
                        "zeilen": [" ".join(kunde)],
                        "limit": int(lim[0].replace(".", "")),
                        "gueltig_ab": iso(ab[0]),
                        "gueltig_bis": iso(bis[0]) if bis and DATUM.match(bis[0]) else None,
                        "referenz": " ".join(ref) if ref and ref != ["-"] else None,
                        "status": [" ".join(st)] if st else [],
                        "seite": pn,
                    }
                    saetze.append(aktuell)
                    n_start += 1
                else:
                    if aktuell is None:
                        raise SystemExit(f"Seite {pn} Zeile {top}: Folgezeile ohne Datensatz {z}")
                    if kunde:
                        aktuell["zeilen"].append(" ".join(kunde))
                    if bis and DATUM.match(bis[0]):
                        aktuell["gueltig_bis"] = iso(bis[0])
                    if ref and ref != ["-"]:
                        aktuell["referenz"] = ((aktuell["referenz"] or "") + " " + " ".join(ref)).strip()
                    if st:
                        aktuell["status"].append(" ".join(st))
            seiten_info.append(n_start)
    aus_liste = []
    for s in saetze:
        if len(s["zeilen"]) < 2:
            raise SystemExit(f"Datensatz ohne Ort: {s}")
        status = s["status"][0] if s["status"] else None
        detail = " ".join(s["status"][1:]) or None
        aus_liste.append({
            "name": " ".join(s["zeilen"][:-1]),
            "ort": s["zeilen"][-1],
            "limit": s["limit"],
            "gueltig_ab": s["gueltig_ab"],
            "gueltig_bis": s["gueltig_bis"],
            "referenz": s["referenz"],
            "status": status,
            "status_detail": detail,
            "seite": s["seite"],
        })
    with open(aus, "w", encoding="utf-8") as f:
        json.dump(aus_liste, f, ensure_ascii=False, indent=0)
    print("Seiten", len(seiten_info), "Datensaetze je Seite", seiten_info)
    print("Gesamt", len(aus_liste), "Summe", sum(s["limit"] for s in aus_liste))
    print("Status", sorted({(s["status"], s["status_detail"]) for s in aus_liste}, key=str))
    print("mit Referenz", sum(1 for s in aus_liste if s["referenz"]), "befristet", sum(1 for s in aus_liste if s["gueltig_bis"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
