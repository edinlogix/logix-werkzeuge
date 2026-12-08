# -*- coding: utf-8 -*-
"""auf_kw47.json (aus parse_abgr_kw38.py) + tokenbasierter Geo-Parser -> Upload public.import_staging_auf"""
import json, re, subprocess, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
auf = json.load(open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/out/auf_kw49.json", encoding="utf-8"))

def geo(text, letzte):
    """Adresse(n) 'Name, Straße, LKZ-PLZ Ort; Name2, ...' -> (LKZ, PLZ, Ort) der ersten bzw. letzten Stelle.
    Regel KW36: letztes 'LKZ-' im Segment (Segment = Text bis Komma/Semikolon), führende Tokens mit Ziffer (max. 2) = PLZ, Rest = Ort."""
    if not text: return (None, None, None)
    stops = [s for s in re.split(r";\s*", text) if s.strip()]
    s = stops[-1] if letzte else stops[0]
    ms = list(re.finditer(r"\b([A-Z]{1,3})-\s*([^,;]*)", s))
    if not ms: return (None, None, None)
    m = ms[-1]; lkz = m.group(1); rest = m.group(2).strip()
    toks = rest.split(); plz = []
    while toks and len(plz) < 2 and re.search(r"\d", toks[0]): plz.append(toks.pop(0))
    return (lkz, " ".join(plz) or None, " ".join(toks).strip(" ,;-") or None)

luecken = 0
for a in auf:
    a["lade_land"], a["lade_plz"], a["lade_ort"] = geo(a["ladestellen"], False)
    a["entlade_land"], a["entlade_plz"], a["entlade_ort"] = geo(a["entladestellen"], True)
    if not a["lade_land"] or not a["entlade_land"]: luecken += 1
print("Aufträge:", len(auf), "| Geo-Lücken:", luecken)
for a in auf[:3]: print("  ", a["auftrag"], a["lade_land"], a["lade_plz"], a["lade_ort"], "->", a["entlade_land"], a["entlade_plz"], a["entlade_ort"])
json.dump(auf, open(r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/out/auf_kw49_geo.json", "w", encoding="utf-8"), ensure_ascii=False)
subprocess.run([sys.executable, "-I", "C:/Users/ES-SmartCargo/OneDrive - Logix GmbH/Desktop/LogiX GmbH/Claude Projekte/logix-tender-kalkulation/scripts/upload_json.py", "import_staging_auf", r"C:/Users/ES-SMA~1/AppData/Local/Temp/claude/05693658dbbfda6d/72509db1-175c-41ad-bda0-cf1aa02fe2bf/scratchpad/mo_kw49/out/auf_kw49_geo.json"], check=True)
