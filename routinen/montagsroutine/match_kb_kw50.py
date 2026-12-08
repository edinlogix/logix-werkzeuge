# -*- coding: utf-8 -*-
"""KB100 (ohne Tournummern) positionsweise mit abgrenz100 (Auftragsexport, gleiche Sortierung) abgleichen."""
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
auf = json.load(open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw50/out/auf_kw50_geo.json", encoding="utf-8")); kb = json.load(open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw50/out/kb_kw50.json", encoding="utf-8"))
def key(a): return (a["ladedatum"][:16] if a["ladedatum"] else None, round(a["umsatz"] or 0, 2), (a["kunde"] or "").lower()[:12], (a["unternehmer"] or "").lower()[:10])
def kkey(k): return (k["ladezeit"][:16] if k["ladezeit"] else None, round(k["umsatz"] or 0, 2), (k["kunde"] or "").lower()[:12], (k["unternehmer"] or "").lower()[:10])
i = j = 0; out = []; extra_kb = []; extra_auf = []
while i < len(kb) and j < len(auf):
    if kkey(kb[i]) == key(auf[j]):
        out.append((kb[i], auf[j])); i += 1; j += 1
    elif i + 1 < len(kb) and kkey(kb[i+1]) == key(auf[j]):
        extra_kb.append(kb[i]); i += 1
    elif j + 1 < len(auf) and kkey(kb[i]) == key(auf[j+1]):
        extra_auf.append(auf[j]); j += 1
    else:
        # weicher Vergleich: Datum + Umsatz reichen, wenn Namen anders geschrieben sind
        if kkey(kb[i])[:2] == key(auf[j])[:2]:
            out.append((kb[i], auf[j])); i += 1; j += 1
        else:
            print("ABBRUCH bei KB-Zeile", kb[i]["zeile"], kkey(kb[i]), "vs", auf[j]["auftrag"], key(auf[j])); break
extra_kb += kb[i:]; extra_auf += auf[j:]
print("Paare:", len(out), "| KB ohne Auftrag:", len(extra_kb), "| Auftraege ohne KB:", len(extra_auf))
for k in extra_kb: print("   KB extra: Zeile", k["zeile"], k["unternehmer"], "/", k["kunde"], k["umsatz"], k["aufwand"], k["ladezeit"])
for a in extra_auf: print("   AUF extra:", a["auftrag"], a["fremdtour_nr"], a["kunde"][:30], a["umsatz"], a["ladedatum"])
# Plausibilitaet: DB und Aufwand sollten meist gleich sein (KB = Gesamtkosten inkl. Sonderkosten)
diff = [(k, a) for k, a in out if abs((k["aufwand"] or 0) - (a["aufwand"] or 0)) > 0.01]
print("Paare mit abweichendem Aufwand (Sonderkosten):", len(diff), "| Summe Differenz %.2f" % sum((k["aufwand"] or 0) - (a["aufwand"] or 0) for k, a in diff))
dbl = len(out) - len({a["fremdtour_nr"] for k, a in out})
print("doppelte Tournummern:", dbl)
rows = []
for k, a in out:
    rows.append(dict(tour_nr=a["fremdtour_nr"], auftrag=a["auftrag"], unternehmer=a["unternehmer"], kennzeichen=k["kennzeichen"], umsatz=k["umsatz"], aufwand=k["aufwand"], db=k["db"],
                     km_leer=k["km_leer"], km=k["km"], km_frei=k["km_frei"], satz_voll=k["satz_voll"], satz_leer=k["satz_leer"], ladedatum=k["ladedatum"], kunde=a["kunde"],
                     ladestellen=a["ladestellen"], entladestellen=a["entladestellen"], disponent=a["disponent"], tour_abgerechnet=bool(a["abgerechnet_2"]), team=k["team"]))
json.dump(rows, open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw50/out/kb_kw50_match.json", "w", encoding="utf-8"), ensure_ascii=False)
print("kb_kw50_match.json:", len(rows))
