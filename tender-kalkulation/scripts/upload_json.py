# -*- coding: utf-8 -*-
"""Generischer Staging-Upload: python upload_json.py <staging_tabelle> <datei.json>  (Liste von Objekten -> {payload})"""
import sys, json, urllib.request
KEY = "sb_publishable_tW9qH11YulYhN4OJZnEDXA_OWU3NyOi"
tab, fn = sys.argv[1], sys.argv[2]
rows = json.load(open(fn, encoding="utf-8"))
url = "https://jgqzocybgempovnloonj.supabase.co/rest/v1/" + tab
for i in range(0, len(rows), 250):
    body = json.dumps([{"payload": r} for r in rows[i:i + 250]]).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "apikey": KEY, "Authorization": "Bearer " + KEY,
        "Content-Type": "application/json", "Prefer": "return=minimal"})
    with urllib.request.urlopen(req) as resp: pass
print(tab, "upload ok:", len(rows))
