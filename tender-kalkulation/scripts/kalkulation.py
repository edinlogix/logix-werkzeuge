# -*- coding: utf-8 -*-
"""LogiX Tender-Kalkulation nach den verbindlichen Hausregeln (siehe references/kalkulationsregeln.md).

Aufruf:  python kalkulation.py lanes.json regeln.json <praefix> [--diesel-basis-faktor 1.0774] [--floater] [--shuttle]

--shuttle   Werksshuttle-Regel fuer Lanes bis 50 km (Tagessatz / Umlaeufe statt Untergrenze 1.000 EUR).
            Nur setzen, wenn der Kunde Pendelverkehr mit mehreren Umlaeufen am Tag ausschreibt und Edin
            das fuer diesen Tender entschieden hat (Nyrstar ja, Schulte Trebsen nein).

lanes.json: Liste von Lanes mit mindestens
   ref (eindeutig), zeile (Zeile in der Kundendatei), vl/nl (Lade-/Entladeland, Kundenschreibweise),
   vplz/nplz, km (Zahl oder null), lkw (Equipment-Text des Kunden)
 optional: menge_monat oder menge_woche oder menge_jahr, paletten_tausch (bool), abruf (bool)

Ergebnis: <praefix>_preise.json (alle Zwischenwerte), <praefix>_zellen_vorlage.csv (zeile;ref;preis;kommentar), Kontrollausgabe.
Das Skript bricht bei unbekannten Laendercodes ab. Das ist Absicht (Pflichtpruefung 2).
"""
import json, math, sys, collections, csv, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if len(sys.argv) < 4:
    raise SystemExit(__doc__)
LANES, REGELN, PRAEFIX = sys.argv[1], sys.argv[2], sys.argv[3]
DIESEL = float(sys.argv[sys.argv.index("--diesel-basis-faktor") + 1]) if "--diesel-basis-faktor" in sys.argv else 1.0
FLOATER = "--floater" in sys.argv
SHUTTLE = "--shuttle" in sys.argv

R = json.load(open(REGELN, encoding="utf-8"))
lanes = json.load(open(LANES, encoding="utf-8"))
ZIEL_DB = R["ziel_db"]; RUND = R["rundung_eur"]
BAND = [(g, v) for g, v in R["band"]]
HIST = {tuple(k.split("-")): {int(g): v for g, v in kurve.items()} for k, kurve in R["historie"].items()}
ALIAS = R["laender_alias"]; ZU = R["zuschlag"]; OHNE = set(R["ohne_zuschlag"]); NICHT_EU = set(R["nicht_eu"])
FAEHR = set(R["faehrziele"]); NORD = R["nordmodell"]; UG = R["untergrenze"]; SH = R["shuttle"]; KOM = R["kommentar"]


def land(code):
    if not code:
        return None
    c = str(code).strip().upper()
    return ALIAS.get(c, c)


def faktor_fuer(text):
    t = (text or "standard").lower()
    # zuerst Ausschluss, dann Sonderfaktoren, zuletzt Standard
    for name in ("nicht_im_fuhrpark", "reefer", "mt_int_285", "tl_int_285", "mega", "adr"):
        if any(m in t for m in R["equipment"][name]["muster"]):
            return R["equipment"][name]["faktor"], name
    return 1.0, "standard"


def band_fuer(km):
    for g, v in BAND:
        if km <= g:
            return v


def ek_fuer(vl, nl, km):
    h = HIST.get((vl, nl))
    if h:
        for g in sorted(h):
            if km <= g:
                return h[g], "Historie %s-%s" % (vl, nl)
    if nl in FAEHR:
        kurve = HIST.get(("DE", nl)) or next((k for (v_, n_), k in HIST.items() if n_ == nl), None)
        if kurve:
            for g in sorted(kurve):
                if km <= g:
                    return max(kurve[g], band_fuer(km)), "Faehrziel %s (Zielland-Satz, mind. km-Band)" % nl
    return band_fuer(km), "km-Band (kein Satz fuer das Laenderpaar) - duenne Datenlage"


def umlaeufe(km):
    dauer = 2 * km / SH["kmh"] + SH["ladezeit_h"]
    return max(1, int(SH["stunden_tag"] // dauer))


def auf(x):
    return int(math.ceil(x / RUND) * RUND)


# Pflichtpruefung 2: Laendercodes
codes = collections.Counter()
for l in lanes:
    for k in ("vl", "nl"):
        if l.get(k):
            codes[land(l[k])] += 1
unbekannt = sorted(c for c in codes if c not in ZU and c not in OHNE)
print("Laendercodes:", dict(codes))
if unbekannt:
    raise SystemExit("ABBRUCH: unbekannte Laendercodes ohne Zuschlagsregel: %s -> in regeln.json ergaenzen (zuschlag, ohne_zuschlag oder laender_alias)" % unbekannt)

rows = []
for l in lanes:
    r = dict(l)
    vl, nl = land(l.get("vl")), land(l.get("nl"))
    r["vl_norm"], r["nl_norm"] = vl, nl
    km = l.get("km")
    faktor, equip = faktor_fuer(l.get("lkw"))
    r["equip_klasse"] = equip
    if not km or not vl or not nl:
        r.update(angebot=None, grund="km oder Land fehlt"); rows.append(r); continue
    if faktor is None:
        r.update(angebot=None, grund="Equipment nicht im Fuhrpark (%s)" % (l.get("lkw") or "?")); rows.append(r); continue
    zn, zv = ZU.get(nl, 0), ZU.get(vl, 0)
    if zn is None or zv is None:
        r.update(angebot=None, grund="Land nicht bedienbar (%s)" % (nl if zn is None else vl)); rows.append(r); continue
    ek, quelle = ek_fuer(vl, nl, km)
    einkauf = km * ek * faktor
    if nl in NORD:
        m = NORD[nl]
        einkauf = (m["fix"] + max(0.0, km - m["ab_km"]) * m["grenz_eur_km"]) * faktor
        ek = round(einkauf / (km * faktor), 2); quelle = "Nordmodell %s" % nl
    einkauf = einkauf / DIESEL  # Rueckrechnung auf die Dieselbasis des Tenders (Einkauf UND Angebot)
    zu = (zn or 0) + (zv or 0)
    formel = auf((einkauf + zu) / (1 - ZIEL_DB))
    if SHUTTLE and km <= SH["bis_km"]:
        n = umlaeufe(km); floor = auf(SH["tagessatz"] / n); floor_art = "Shuttle %d Umlaeufe/Tag" % n
    else:
        floor = UG["bis"] if km <= UG["bis_km"] else UG["darueber"]; floor_art = "Untergrenze"
    angebot = max(formel, floor)
    r.update(ek=round(ek, 2), ek_quelle=quelle, faktor=faktor, zuschlag=zu, einkauf=round(einkauf), formel_preis=formel,
             untergrenze=floor, untergrenze_art=floor_art, auf_floor=angebot > formel, angebot=angebot, grund=None)
    rows.append(r)


def setze_db(r):
    if r.get("angebot"):
        r["db_pct"] = round((r["angebot"] - r["einkauf"] - r["zuschlag"]) / r["angebot"] * 100, 1)


# Monotonie je (Ladeland, Entladeland, Equipment) und PLZ-Angleich, bis stabil
hebung = angleich = 0
for _ in range(20):
    aend = 0
    gr = collections.defaultdict(list)
    for r in rows:
        if r.get("angebot"):
            gr[(r["vl_norm"], r["nl_norm"], r["equip_klasse"])].append(r)
    for rs in gr.values():
        hoch = 0
        for r in sorted(rs, key=lambda x: x["km"]):
            if r["angebot"] < hoch:
                r["angebot"] = hoch; r["monoton"] = True; hebung += 1; aend += 1
            else:
                hoch = r["angebot"]
    gr2 = collections.defaultdict(list)
    for r in rows:
        if r.get("angebot"):
            gr2[(r["vl_norm"], r.get("vplz"), r["nl_norm"], r.get("nplz"), r["equip_klasse"])].append(r)
    for rs in gr2.values():
        if len(rs) > 1:
            m = max(x["angebot"] for x in rs)
            for r in rs:
                if r["angebot"] < m:
                    r["angebot"] = m; r["angeglichen"] = True; angleich += 1; aend += 1
    if not aend:
        break
for r in rows:
    setze_db(r)


def kommentar(r):
    if not r.get("angebot"):
        return KOM["equipment"] if "Equipment" in (r.get("grund") or "") else KOM["unklar"]
    t = []
    if r.get("auf_floor"):
        t.append(KOM["floor"])
    if r["nl_norm"] in NICHT_EU or r["vl_norm"] in NICHT_EU:
        t.append(KOM["zoll"])
    if r.get("paletten_tausch"):
        t.append(KOM["paletten"])
    if r.get("abruf"):
        t.append(KOM["abruf"])
    if FLOATER:
        t.append(KOM["diesel"])
    return "; ".join(t)


for r in rows:
    r["kommentar"] = kommentar(r)
zu_lang = [r["ref"] for r in rows if len(r["kommentar"]) > KOM["max_zeichen"]]
if zu_lang:
    raise SystemExit("Kommentar zu lang (> %d Zeichen): %s" % (KOM["max_zeichen"], zu_lang[:5]))


def menge_jahr(r):
    for k, f in (("menge_jahr", 1), ("menge_monat", 12), ("pro_monat", 12), ("menge_woche", 52)):
        if r.get(k):
            return float(r[k]) * f
    return 0.0


json.dump(rows, open(PRAEFIX + "_preise.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
with open(PRAEFIX + "_zellen_vorlage.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["zeile", "ref", "preis", "kommentar"])
    for r in rows:
        w.writerow([r.get("zeile"), r.get("ref"), r.get("angebot") or "", r["kommentar"]])

ok = [r for r in rows if r.get("angebot")]
J = sum(r["angebot"] * menge_jahr(r) for r in ok)
Jf = sum(r["angebot"] * menge_jahr(r) for r in ok if r["auf_floor"])
print("=== Kalkulation %s ===" % PRAEFIX)
print("bepreist %d von %d | ohne Preis: %s" % (len(ok), len(rows), collections.Counter(r["grund"] for r in rows if not r.get("angebot")).most_common()))
print("EK-Quellen:", collections.Counter(r["ek_quelle"].split(" (")[0] for r in ok).most_common())
print("Monotonie-Hebungen %d | PLZ-Angleichungen %d" % (hebung, angleich))
print("Jahresvolumen %.0f EUR (nur Lanes mit Menge) | davon auf Untergrenze %.0f EUR = %.1f %%" % (J, Jf, (Jf / J * 100) if J else 0))
print("Lanes auf Untergrenze: %d von %d" % (sum(1 for r in ok if r["auf_floor"]), len(ok)))
zl = [r for r in ok if r["zuschlag"]]
if zl:
    print("Zuschlagslanen %d | echter DB min %.1f %% | Median %.1f %%" % (len(zl), min(r["db_pct"] for r in zl), sorted(r["db_pct"] for r in zl)[len(zl) // 2]))
unter = [r for r in ok if r["db_pct"] < ZIEL_DB * 100 - 0.05]
print("Lanes unter Ziel-DB: %d  <- muss 0 sein" % len(unter))
inv = 0
gr = collections.defaultdict(list)
for r in ok:
    gr[(r["vl_norm"], r["nl_norm"], r["equip_klasse"])].append(r)
for rs in gr.values():
    s = sorted(rs, key=lambda x: x["km"])
    inv += sum(1 for a, b in zip(s, s[1:]) if b["angebot"] < a["angebot"])
print("Preisinversionen: %d  <- muss 0 sein" % inv)
print("Dateien:", PRAEFIX + "_preise.json", PRAEFIX + "_zellen_vorlage.csv")
