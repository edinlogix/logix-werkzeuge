# -*- coding: utf-8 -*-
"""Lesen und Schreiben ueber PostgREST mit dem eigenen Sitzungs-Token (zuerst db_login.py).
Aufruf:
  python db_abfrage.py "v_tender_relationen?select=*&order=touren.desc"          Lesen, Ausgabe JSON
  python db_abfrage.py "touren_kapazitaet?select=*&km=gte.600" --datei out.json    Lesen in Datei
  python db_abfrage.py "touren_kapazitaet?select=*" --von 1000 --bis 1999          Bereich (Standard 0-999)
  python db_abfrage.py tender --post "{...json...}"                                 Einfuegen
  python db_abfrage.py "tender?id=eq.12" --patch "{...json...}"                     Aendern
Schema ist immer logix.
"""
import json, sys, os, urllib.request, urllib.error, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
URL = "https://jgqzocybgempovnloonj.supabase.co/rest/v1/"
KEY = "sb_publishable_tW9qH11YulYhN4OJZnEDXA_OWU3NyOi"
tok_datei = os.path.join(os.path.expanduser("~"), ".logix_cockpit_token.json")
if not os.path.exists(tok_datei):
    raise SystemExit("Kein Sitzungs-Token - zuerst  python db_login.py  (im scripts-Ordner des Skills)")
TOK = json.load(open(tok_datei))["access_token"]
args = sys.argv[1:]
if not args:
    raise SystemExit(__doc__)
pfad = args[0]


def opt(name, default=None):
    return args[args.index(name) + 1] if name in args else default


hdr = {"apikey": KEY, "Authorization": "Bearer " + TOK, "Accept-Profile": "logix", "Content-Profile": "logix",
       "Content-Type": "application/json", "Accept": "application/json"}
if "--post" in args or "--patch" in args:
    body = (opt("--post") or opt("--patch")).encode("utf-8")
    hdr["Prefer"] = "return=representation"
    rq = urllib.request.Request(URL + pfad, data=body, method="POST" if "--post" in args else "PATCH", headers=hdr)
else:
    hdr["Range-Unit"] = "items"
    hdr["Range"] = "%s-%s" % (opt("--von", "0"), opt("--bis", "999"))
    rq = urllib.request.Request(URL + pfad, headers=hdr)
try:
    with urllib.request.urlopen(rq) as resp:
        daten = json.loads(resp.read() or b"[]")
        bereich = resp.headers.get("Content-Range")
except urllib.error.HTTPError as e:
    raise SystemExit("Fehler %s: %s" % (e.code, e.read().decode("utf-8", "replace")[:400]))
if "--datei" in args:
    json.dump(daten, open(opt("--datei"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("gespeichert:", opt("--datei"), "|", len(daten), "Zeilen | Content-Range:", bereich)
else:
    print(json.dumps(daten, ensure_ascii=False, indent=1)[:20000])
    print("Zeilen:", len(daten), "| Content-Range:", bereich)
