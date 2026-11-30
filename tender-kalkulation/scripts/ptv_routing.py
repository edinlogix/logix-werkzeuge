# -*- coding: utf-8 -*-
"""km, Fahrzeit und Maut je Lane ueber die PTV Developer API. Cache je Lane, wieder aufsetzbar.
Aufruf: python ptv_routing.py lanes.json ptv_cache.json
Erwartet je Lane: ref, vplz, vort, vl, nplz, nort, nl (Kundenschreibweise reicht).
Der API-Schluessel kommt aus der Umgebungsvariable PTV_API_KEY, nie aus einer Datei.
"""
import json, urllib.request, urllib.parse, time, os, re, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
KEY = os.environ.get("PTV_API_KEY")
if not KEY:
    raise SystemExit('PTV_API_KEY fehlt. Schluessel bei Edin erfragen und mit  setx PTV_API_KEY "..."  setzen (danach neues Fenster).')
LANES, CACHE = sys.argv[1], sys.argv[2]
BASE = "https://api.myptv.com"


def hol(url):
    rq = urllib.request.Request(url, headers={"apiKey": KEY, "Accept": "application/json"})
    for v in range(3):
        try:
            return json.loads(urllib.request.urlopen(rq, timeout=60).read())
        except Exception:
            if v == 2:
                raise
            time.sleep(2)


GEO = {}


def geo(s):
    if s in GEO:
        return GEO[s]
    d = hol(BASE + "/geocoding/v1/locations/by-text?" + urllib.parse.urlencode({"searchText": s}))
    loc = d.get("locations") or []
    GEO[s] = (loc[0]["referencePosition"]["latitude"], loc[0]["referencePosition"]["longitude"]) if loc else None
    return GEO[s]


def route(a, b, avoid_ch):
    q = [("waypoints", "%.6f,%.6f" % a), ("waypoints", "%.6f,%.6f" % b), ("profile", "EUR_TRUCK_40T"),
         ("results", "TOLL_COSTS"), ("options[currency]", "EUR")]
    if avoid_ch:
        q.append(("options[prohibitedCountries]", "CH,LI"))
    d = hol(BASE + "/routing/v1/routes?" + urllib.parse.urlencode(q))
    k = d.get("toll", {}).get("costs", {})
    return round(d["distance"] / 1000.0), round(d["travelTime"] / 3600.0, 1), round((k.get("convertedPrice") or {}).get("price", 0.0) or 0.0, 2)


def adresse(plz, ort, land):
    return "%s %s, %s" % (re.sub(r"\s+", " ", str(plz or "")).strip(), str(ort or "").split("/")[0].strip(), land)


lanes = json.load(open(LANES, encoding="utf-8"))
out = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
for l in lanes:
    key = str(l["ref"])
    if key in out and out[key].get("km"):
        continue
    von, nach = adresse(l.get("vplz"), l.get("vort"), l.get("vl")), adresse(l.get("nplz"), l.get("nort"), l.get("nl"))
    try:
        a = geo(von) or geo("%s, %s" % (str(l.get("vort") or "").split("/")[0].strip(), l.get("vl")))
        b = geo(nach) or geo("%s, %s" % (str(l.get("nort") or "").split("/")[0].strip(), l.get("nl")))
        if not a or not b:
            out[key] = {"fehler": "geocode", "von": von, "nach": nach}
            print(key, "GEOCODE FEHLT", von, "->", nach)
            continue
        ch = str(l.get("nl")).upper() in ("CH", "CHE") or str(l.get("vl")).upper() in ("CH", "CHE")
        km, h, maut = route(a, b, avoid_ch=not ch)
        out[key] = {"km": km, "h": h, "maut": maut, "von": von, "nach": nach}
        print(key, von[:28], "->", nach[:28], km, "km", maut, "EUR Maut", h, "h")
    except Exception as e:
        out[key] = {"fehler": str(e)[:120], "von": von, "nach": nach}
        print(key, "FEHLER", e)
    json.dump(out, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    time.sleep(0.3)
ok = sum(1 for v in out.values() if v.get("km"))
print("fertig:", ok, "von", len(lanes), "| Fehler:", len(lanes) - ok)
