import sys, openpyxl
wb = openpyxl.load_workbook(sys.argv[1])
out = open(sys.argv[2], "w", encoding="utf-8")
for ws in wb.worksheets:
    out.write(f"== Blatt {ws.title!r} dims={ws.dimensions} max_row={ws.max_row} max_col={ws.max_column}\n")
    out.write(f"merged={list(ws.merged_cells.ranges)[:20]}\n")
    for r in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 25)):
        vals = [(c.coordinate, c.value) for c in r if c.value is not None]
        if vals: out.write(repr(vals) + "\n")
    out.write("...\n")
    for r in ws.iter_rows(min_row=max(1, ws.max_row-5), max_row=ws.max_row):
        vals = [(c.coordinate, c.value) for c in r if c.value is not None]
        if vals: out.write(repr(vals) + "\n")
out.close()
