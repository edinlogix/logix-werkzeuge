# -*- coding: utf-8 -*-

"""TL-Adress-Exporte (Montagsroutine) -> JSON/Arrays. Aufruf: python adr_parse_kw50.py <art> <datei.xlsx>

art: kunden_aktiv | fraechter_aktiv | kunden_gesperrt | fraechter_gesperrt | ladestellen"""

import openpyxl, json, sys, io, collections

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

COLS = ["matchcode", "name1", "name2", "strasse", "lkz", "plz", "ort", "kunden_nr", "unternehmer_nr", "telefon", "email",

        "zahlungskondition_kunde", "zahlungskondition_unternehmer", "benutzerliste"]





def clean(v):

    if v is None:

        return None

    s = str(v).strip()

    return s or None





def load(fn):

    ws = openpyxl.load_workbook("/".join([r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw50/daten/adr", fn]), read_only=True).worksheets[0]

    it = ws.iter_rows(values_only=True)

    print("Kopf:", [c for c in next(it)][:14])

    out = []

    for r in it:

        r = list(r) + [None] * 14

        d = dict(zip(COLS, [clean(x) for x in r[:14]]))

        if not d["name1"] and not d["matchcode"]:

            continue

        for c in ("kunden_nr", "unternehmer_nr"):

            if d[c]:

                d[c] = int(float(d[c]))

        out.append(d)

    return out





art, fn = sys.argv[1], sys.argv[2]

rows = load(fn)

if art == "kunden_aktiv":

    k = {d["kunden_nr"]: d for d in rows if d["kunden_nr"]}

    json.dump(list(k.values()), open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw50/out/kdn_aktiv_kw50.json", "w", encoding="utf-8"), ensure_ascii=False)

    print("Kunden aktiv eindeutig:", len(k), "| mit UnternehmerNr:", sum(1 for d in k.values() if d["unternehmer_nr"]))

elif art == "fraechter_aktiv":

    f = {d["unternehmer_nr"]: d for d in rows if d["unternehmer_nr"]}

    json.dump(list(f.values()), open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw50/out/fr_aktiv_kw50.json", "w", encoding="utf-8"), ensure_ascii=False)

    print("Fraechter aktiv eindeutig:", len(f), "| LKZ:", collections.Counter(d["lkz"] for d in f.values()).most_common(6))

elif art in ("kunden_gesperrt", "fraechter_gesperrt"):

    key = "kunden_nr" if art == "kunden_gesperrt" else "unternehmer_nr"

    nr = sorted({d[key] for d in rows if d[key]})

    print(art, len(nr), "| ohne Nr:", [d["name1"] for d in rows if not d[key]])

    print("ARRAY:", ",".join(map(str, nr)))

    open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw50/out/" + art + "_kw50.txt", "w").write(",".join(map(str, nr)))

elif art == "ladestellen":

    l = {}

    for d in rows:

        l[(d["kunden_nr"] or -1, d["unternehmer_nr"] or -1, d["matchcode"] or "")] = d

    json.dump(list(l.values()), open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw50/out/lst_kw50.json", "w", encoding="utf-8"), ensure_ascii=False)

    print("Ladestellen eindeutig:", len(l), "| ohne Nummer:", sum(1 for d in l.values() if not d["kunden_nr"] and not d["unternehmer_nr"]))
