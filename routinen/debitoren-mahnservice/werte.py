import sys, json, openpyxl
wb = openpyxl.load_workbook(sys.argv[1]); ws = wb.worksheets[0]
rows = []
for r in ws.iter_rows(min_row=2, values_only=True):
    if r[2] is None: continue
    rows.append({"abs": r[2], "nr": r[3], "name": r[4], "land": r[5], "plz": str(r[6]).strip() if r[6] is not None else None, "ort": r[7], "mail": r[9]})
json.dump(rows, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
nrs = [x["nr"] for x in rows]
print(len(rows), "Zeilen,", len(set(nrs)), "versch. Nr., ohne Nr:", sum(1 for n in nrs if n is None), ", schon Mail:", sum(1 for x in rows if x["mail"]))
print("Typen Nr:", set(type(n).__name__ for n in nrs))
open(sys.argv[3], "w", encoding="utf-8").write(",".join(str(int(n)) for n in nrs if n is not None))
