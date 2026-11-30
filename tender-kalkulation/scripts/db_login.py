# -*- coding: utf-8 -*-
"""Anmelden mit dem eigenen Cockpit-Konto, Sitzungs-Token nach %USERPROFILE%\.logix_cockpit_token.json (gueltig etwa eine Stunde).
Das Passwort wird nur abgefragt und sofort an die Anmeldeschnittstelle gesendet, nie gespeichert.
"""
import json, getpass, urllib.request, urllib.error, os

URL = "https://jgqzocybgempovnloonj.supabase.co"
KEY = "sb_publishable_tW9qH11YulYhN4OJZnEDXA_OWU3NyOi"
email = input("Cockpit-E-Mail: ").strip()
pw = getpass.getpass("Passwort (unsichtbar): ")
body = json.dumps({"email": email, "password": pw}).encode("utf-8")
pw = None
rq = urllib.request.Request(URL + "/auth/v1/token?grant_type=password", data=body, method="POST",
                            headers={"apikey": KEY, "Content-Type": "application/json"})
try:
    d = json.loads(urllib.request.urlopen(rq).read())
except urllib.error.HTTPError as e:
    raise SystemExit("Anmeldung fehlgeschlagen (%s). Passwort vergessen? Anmeldeseite des Cockpits nutzen." % e.code)
ziel = os.path.join(os.path.expanduser("~"), ".logix_cockpit_token.json")  # im Benutzerprofil, Skill-Ordner kann schreibgeschuetzt sein
json.dump({"access_token": d["access_token"], "email": email, "expires_in": d.get("expires_in")}, open(ziel, "w"))
print("angemeldet als", email, "- Token gueltig fuer", d.get("expires_in"), "Sekunden - abgelegt unter", ziel)
