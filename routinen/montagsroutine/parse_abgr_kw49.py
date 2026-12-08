# -*- coding: utf-8 -*-

"""Translogica-Auftragsexport abgrenzung102.xlsx -> auf_kw41.json (Schluessel wie logix.auftraege)."""

import openpyxl, json, sys, io, datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

FN = r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/daten/tl/abgrenzung108.xlsx"

KEYS = ["auftrag","fremdtour_nr","kunde","verr_art","unternehmer","disponent","ladedatum","ladestellen","entladedatum","entladestellen",

        "umsatz","aufwand","db","db_pct","abgerechnet","storniert","re_datum","abgerechnet_2","re_datum_2"]

def conv(k, v):

    if v is None or v == "": return None

    if k in ("ladedatum","entladedatum","re_datum","re_datum_2"):

        if isinstance(v, datetime.datetime): return v.isoformat(sep=" ")

        return str(v)

    if k in ("umsatz","aufwand","db","db_pct"): return float(v)

    if k == "verr_art": return int(float(v))

    if k in ("abgerechnet","storniert","abgerechnet_2"): return str(v).strip().lower() in ("true","1","ja","wahr")

    return str(v).strip()

wb = openpyxl.load_workbook(FN, read_only=True, data_only=True)

ws = wb["Tabelle1"]

rows = []

for i, r in enumerate(ws.iter_rows(values_only=True)):

    if i < 3: continue

    if r[0] is None: continue

    rows.append({k: conv(k, v) for k, v in zip(KEYS, r)})

alt = [dict.fromkeys(KEYS)]

print("Schluessel vollstaendig:", set(alt[0].keys()) == set(KEYS), "| fehlend:", set(alt[0].keys()) - set(KEYS), "| zusaetzlich:", set(KEYS) - set(alt[0].keys()))

print("Auftraege:", len(rows), "| Umsatz %.2f | Aufwand %.2f | DB %.2f" % (sum(a["umsatz"] or 0 for a in rows), sum(a["aufwand"] or 0 for a in rows), sum(a["db"] or 0 for a in rows)))

print("Ladedatum von", min(a["ladedatum"] for a in rows if a["ladedatum"]), "bis", max(a["ladedatum"] for a in rows if a["ladedatum"]))

print("storniert:", sum(1 for a in rows if a["storniert"]), "| Disponent gefuellt:", sum(1 for a in rows if a["disponent"]), "| doppelte Auftragsnr:", len(rows) - len({a["auftrag"] for a in rows}))



json.dump(rows, open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/out/auf_kw49.json", "w", encoding="utf-8"), ensure_ascii=False)
