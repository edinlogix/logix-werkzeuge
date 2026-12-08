# -*- coding: utf-8 -*-
"""KB102.xlsx (Kapazitaetsbericht ohne Tournummern) -> kb_kw47.json; Tour-/Auftragsnummer werden spaeter per SQL aus logix.auftraege zugeordnet."""
import openpyxl, json, sys, io, datetime, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
wb = openpyxl.load_workbook(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/daten/tl/kb108.xlsx", read_only=True, data_only=True)
ws = wb["Tabelle1"]
def f(v): return None if v in (None, "") else float(v)
def d(v): return v.date().isoformat() if isinstance(v, datetime.datetime) else (str(v)[:10] if v else None)
def ts(v): return v.isoformat(sep=" ") if isinstance(v, datetime.datetime) else (str(v) if v else None)
rows = []; o_werte = collections.Counter()
for i, r in enumerate(ws.iter_rows(values_only=True)):
    if i < 2 or not any(c is not None for c in r): continue
    o_werte[str(r[14])] += 1
    rows.append(dict(zeile=i + 1, team=r[2], unternehmer=(r[3] or "").strip() or None, kennzeichen=(r[4] or None), umsatz=f(r[5]), aufwand=f(r[6]), db=f(r[7]),
                     km_leer=f(r[9]), km=f(r[10]), km_frei=f(r[11]), satz_voll=f(r[12]), satz_leer=f(r[13]), spalte_o=r[14],
                     kunde=(r[15] or "").strip() or None, ladedatum=d(r[16]), ladezeit=ts(r[16]), entladezeit=ts(r[17])))
print("Zeilen:", len(rows), "| Umsatz %.2f | Aufwand %.2f | DB %.2f" % (sum(x["umsatz"] or 0 for x in rows), sum(x["aufwand"] or 0 for x in rows), sum(x["db"] or 0 for x in rows)))
print("Spalte O Werte:", dict(o_werte.most_common(6)))
print("Team:", dict(collections.Counter(x["team"] for x in rows)), "| Kennzeichen gefuellt:", sum(1 for x in rows if x["kennzeichen"]), "| km>0:", sum(1 for x in rows if (x["km"] or 0) > 0))
print("Ladedatum", min(x["ladedatum"] for x in rows if x["ladedatum"]), "bis", max(x["ladedatum"] for x in rows if x["ladedatum"]))
json.dump(rows, open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/out/kb_kw49.json", "w", encoding="utf-8"), ensure_ascii=False)
