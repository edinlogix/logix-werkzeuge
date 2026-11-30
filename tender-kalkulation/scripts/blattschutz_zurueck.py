# -*- coding: utf-8 -*-
"""sheetProtection-Elemente der Angebotsdatei exakt auf den Originalzustand setzen.
Aufruf: python blattschutz_zurueck.py "<Original.xlsx>" "<Angebot.xlsx>"
Excel setzt beim erneuten Schuetzen Standardwerte und verliert die Freigabeflags des Templates.
Es werden nur die sheetProtection-Elemente ersetzt, alles andere bleibt byteidentisch.
"""
import zipfile, re, os, sys

ORIG, NEU = sys.argv[1], sys.argv[2]
TMP = NEU + ".tmp"


def schutz(fn):
    z = zipfile.ZipFile(fn)
    out = {}
    for n in z.namelist():
        if "worksheets/" in n and n.endswith(".xml"):
            m = re.search(r"<sheetProtection [^>]*/>", z.read(n).decode("utf-8"))
            out[n] = m.group(0) if m else None
    z.close()
    return out


soll, ist = schutz(ORIG), schutz(NEU)
unterschiede = {n: (soll.get(n), ist.get(n)) for n in soll if soll.get(n) != ist.get(n)}
for n, (s, i) in unterschiede.items():
    print(n, "\n   Original:", s, "\n   Angebot: ", i)
if not unterschiede:
    print("Blattschutz bereits identisch zum Original.")
    raise SystemExit
zi = zipfile.ZipFile(NEU)
with zipfile.ZipFile(TMP, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        d = zi.read(it.filename)
        if it.filename in unterschiede and unterschiede[it.filename][0] and unterschiede[it.filename][1]:
            d = d.decode("utf-8").replace(unterschiede[it.filename][1], unterschiede[it.filename][0], 1).encode("utf-8")
        zo.writestr(it, d)
zi.close()
os.replace(TMP, NEU)
print("identisch zum Original:", schutz(NEU) == soll)
