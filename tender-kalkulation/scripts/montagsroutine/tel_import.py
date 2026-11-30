"""A1-Anrufstatistiken (3 Einzel-CSVs) -> JSON fuer logix.telefon_anrufe.

Aufruf: python -I tel_import.py <abgehend.csv> <eingehend.csv> <verpasst.csv> <ausgabe.json>
Durchwahl = Nummer ohne +43537221907 ("" = Zentrale).
"""
import csv, json, sys
from datetime import datetime

BASIS = "+43537221907"


def dw(nr):
    nr = (nr or "").strip()
    return nr[len(BASIS):] if nr.startswith(BASIS) else None


def zeit(s):
    return datetime.strptime(s.strip(), "%d.%m.%Y %H:%M:%S").isoformat()


def sek(s):
    s = (s or "").strip()
    if not s:
        return None
    if ":" in s:
        h, m, x = (int(t) for t in s.split(":"))
        return h * 3600 + m * 60 + x
    return int(s)


def zahl(s):
    s = (s or "").strip().replace(".", "").replace(",", ".")
    return float(s) if s else None


def lesen(pfad):
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(abg, ein, verp, aus):
    zeilen = []
    for r in lesen(abg):
        weiter = (r.get("Weitergeleitet von") or "").strip() or None
        zeilen.append({
            "richtung": "weitergeleitet" if weiter else "abgehend",
            "zeitpunkt": zeit(r["Anrufzeit"]),
            # weitergeleitet: Anrufer = externer Anrufer, "Weitergeleitet von" = unsere Durchwahl
            "durchwahl": dw(weiter) if weiter else dw(r["Anrufer"]),
            "gegennummer": (r["Anrufer"] if weiter else r["Zielrufnummer"]).strip(),
            "weitergeleitet_von": weiter,
            "netz": r.get("Zielnetz", "").strip() or None,
            "dauer_sek": sek(r.get("Dauer")),
            "netto": zahl(r.get("Netto")),
        })
    for r in lesen(ein):
        zeilen.append({
            "richtung": "eingehend",
            "zeitpunkt": zeit(r["Anrufzeit"]),
            "durchwahl": dw(r["Zielrufnummer"]),
            "gegennummer": r["Anrufer"].strip(),
            "weitergeleitet_von": (r.get("Weitergeleitet von") or "").strip() or None,
            "netz": r.get("Anrufernetz", "").strip() or None,
            "dauer_sek": sek(r.get("Dauer")),
        })
    for r in lesen(verp):
        zeilen.append({
            "richtung": "verpasst",
            "zeitpunkt": zeit(r["Anrufzeit"]),
            "durchwahl": dw(r["Angerufene Rufnummer"]),
            "gegennummer": r["Anrufer"].strip(),
            "weitergeleitet_von": (r.get("Weitergeleitet von") or "").strip() or None,
            "klingel_sek": sek(r.get("Klingeldauer")),
            "art": (r.get("Anrufart") or "").strip() or None,
        })
    ohne = [z for z in zeilen if z["durchwahl"] is None]
    if ohne:
        raise SystemExit(f"{len(ohne)} Zeilen ohne LogiX-Durchwahl, z. B. {ohne[0]}")
    with open(aus, "w", encoding="utf-8") as f:
        json.dump(zeilen, f, ensure_ascii=False)
    for richtung in ("abgehend", "weitergeleitet", "eingehend", "verpasst"):
        print(richtung, sum(1 for z in zeilen if z["richtung"] == richtung))


if __name__ == "__main__":
    main(*sys.argv[1:5])

