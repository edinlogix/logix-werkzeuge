# Datenzugriff

Alle Daten liegen in der LogiX-Datenbank (Supabase, Projekt `jgqzocybgempovnloonj`, Schema `logix`). Der Zugriff für Marco läuft über die REST-Schnittstelle (PostgREST) mit seinem eigenen Cockpit-Konto. Kein Service-Schlüssel, kein Datenbankpasswort, keine Admin-Rechte; der Skill braucht sie nicht.

## Anmelden

```powershell
# Claude startet das Skript in einem eigenen Fenster, der Nutzer tippt dort seine Zugangsdaten ein:
Start-Process powershell -ArgumentList '-NoExit','-Command','python "<Skillpfad>\scripts\db_login.py"'
```

Das Skript fragt E-Mail und Passwort des Cockpit-Kontos in diesem Fenster ab (Eingabe verdeckt, nichts wird gespeichert außer dem Sitzungs-Token in `~/.logix_cockpit_token.json` im Benutzerprofil, gültig eine Stunde, danach neu anmelden). Das Passwort gehört dem Nutzer; Claude tippt es nicht ein, fragt es nicht im Chat ab und schreibt es nirgends hin. Das Bash-/PowerShell-Werkzeug von Claude hat keine Tastatureingabe, deshalb das eigene Fenster; alternativ startet der Nutzer das Skript selbst, Claude nennt ihm dafür den vollständigen Pfad. Wer es vergessen hat, nutzt „Passwort vergessen" auf der Anmeldeseite des Cockpits.

## Lesen

```
python scripts/db_abfrage.py "v_tender_relationen?select=*&order=touren.desc"
python scripts/db_abfrage.py "touren_kapazitaet?select=tour_nr,ladedatum,km,aufwand,unternehmer,ladestellen,entladestellen&km=gte.600&km=lte.900&ladestellen=ilike.*D-*&entladestellen=ilike.*NL-*" --datei nl_600_900.json
python scripts/db_abfrage.py "tender?select=id,name,kunde,status,abgabefrist&order=id.desc"
```

Die Abfrage ist PostgREST-Syntax (Spalten mit `select=`, Filter `spalte=op.wert`, Sortierung `order=`). Ergebnisse kommen als JSON; mit `--datei` in eine Datei. Standardmäßig höchstens 1.000 Zeilen je Antwort; für mehr `--von 1000 --bis 1999` (Range-Header).

Wichtige Quellen:

| Sicht / Tabelle | Inhalt | Nutzen |
|---|---|---|
| `v_tender_relationen` | je Länderpaar: Touren, km-Schnitt, Verkauf und Einkauf €/km, DB-Quote, letzte Tour, Frächteranzahl | Ausgangspunkt für Einkaufssätze |
| `touren_kapazitaet` | jede Fremdtour mit km, Einkauf (`aufwand`), Kennzeichen, Lade- und Entladestellen | Einkaufssätze je Band, Absolutpreise, Schweden-Prüfung |
| `auftraege` | jeder Auftrag mit Kunde, Umsatz, Aufwand, DB, Lade-/Entladeland und PLZ | Verkaufshistorie je Relation, Kundenradar |
| `v_preisfindung` | je Relation: Verkauf all-in, Einkauf, Maut, Untergrenze bei 12 % | Vergleich gegen eigene Verkaufspreise |
| `relationen_km` | gecachte PTV-Ergebnisse je PLZ2-Relation | km ohne PTV-Aufruf, wenn vorhanden |
| `tender`, `tender_lanes` | angelegte Tender und ihre Lanes | Dokumentation, Cockpit-Seite Tender |
| `kunden_limits`, `v_rv_limits_aktuell` | Kreditlimit und R+V-Deckung je Kunde | Bonität des Tender-Kunden vor der Abgabe prüfen |

Beispiel Einkaufssatz je Band für ein Länderpaar (Python, nach dem Laden der Touren):

```python
# aufwand = Einkauf der Tour; Bandgrenzen wie in regeln.json
import statistics
for lo, hi in [(0,150),(150,300),(300,600),(600,900),(900,1400),(1400,99999)]:
    t = [x for x in touren if lo < (x["km"] or 0) <= hi and x["aufwand"]]
    if t:
        print(lo, hi, len(t), "Touren | EUR/km %.2f | Absolut %.0f EUR | km %.0f" % (
            sum(x["aufwand"] for x in t)/sum(x["km"] for x in t), statistics.mean(x["aufwand"] for x in t), statistics.mean(x["km"] for x in t)))
```

Immer Tourenzahl, €/km **und** Absolutpreis ansehen. Ein Band mit drei Touren ist ein Hinweis, kein Gesetz; ein flacher Absolutpreis über die Bänder ist das Nordmodell-Signal.

## Schreiben

Tender anlegen oder fortschreiben:

```
python scripts/db_abfrage.py tender --post '{"name":"...","kunde":"...","plattform":"Transporeon","abgabefrist":"2026-10-14","ziel_db_pct":12,"status":"aufgenommen","notiz":"...","angelegt_von":"Marco"}'
python scripts/db_abfrage.py "tender?id=eq.12" --patch '{"status":"abgabefertig","notiz":"<alte Notiz>\n\n| 22.09.2026 FASSUNG 1 ..."}'
```

Das Notizfeld ist ein Journal: Datum, Fassung, was sich geändert hat, Endzahlen, offene Punkte. Vorher lesen, dann anhängen, nie kürzen. Lanes mit Preisen können in `tender_lanes` gespeichert werden (`tender_id`, Lane-Referenz, von/nach, km, Einkauf, Angebot, Begründung); das Cockpit zeigt sie auf der Seite Tender.

Rollen: Wer im Cockpit die Rolle `sales`, `dispo`, `buchhaltung` oder `admin` hat, darf `tender` und `tender_lanes` lesen und schreiben und die Historie lesen. Die Rolle `crm` sieht nur CRM und Zeit und kann diesen Skill nicht nutzen. Rollen pflegt Edin.

## Lanes parsen (Schritt 2)

Muster für Excel-Vorlagen mit einer Zeile je Lane:

```python
import openpyxl, json, re
ws = openpyxl.load_workbook(DATEI, data_only=True)[BLATT]
def s(x): return re.sub(r"\s+", " ", str(x)).strip() if x is not None else None
def n(x):
    try: return float(str(x).replace(",", ".")) if x not in (None, "") else None
    except ValueError: return None
lanes = []
for r in range(ERSTE_ZEILE, ws.max_row + 1):
    ref = s(ws.cell(r, SPALTE_REF).value)
    if not ref: continue
    lanes.append(dict(zeile=r, ref=ref,
        vl=s(ws.cell(r, SP_VL).value), vplz=s(ws.cell(r, SP_VPLZ).value), vort=s(ws.cell(r, SP_VORT).value),
        nl=s(ws.cell(r, SP_NL).value), nplz=s(ws.cell(r, SP_NPLZ).value), nort=s(ws.cell(r, SP_NORT).value),
        lkw=s(ws.cell(r, SP_EQUIP).value), menge_monat=n(ws.cell(r, SP_MENGE).value),
        km=n(ws.cell(r, SP_KM).value) if SP_KM else None))
json.dump(lanes, open("lanes.json", "w", encoding="utf-8"), ensure_ascii=False)
```

Danach Kontrollzahlen gegen die Datei drucken: Anzahl Lanes, Summe Mengen, Verteilung Equipment, Lanes ohne km, alle vorkommenden Ländercodes. Ländercodes in `regeln.json` unter `laender_alias` auf den Standardcode mappen (`UK`→`GB`, `BIH`→`BA`, `D`→`DE`, `A`→`AT`, `I`→`IT`, `S`→`SE`, `N`→`NO`, `SLO`→`SI`, `H`→`HU`, `E`→`ES`, `F`→`FR`, `B`→`BE`, `L`→`LU`, `IRL`→`IE`, `FIN`→`FI`).

## Staging-Upload (ohne Anmeldung)

`scripts/upload_json.py <staging_tabelle> <datei.json>` schreibt Zeilen als JSON-Payload in eine Staging-Tabelle (`import_staging_tender`) mit dem öffentlichen Schlüssel. Von dort holt Edin oder Claude die Daten per SQL in die Zieltabellen. Nutzen, wenn viele Lanes gespeichert werden sollen und der Token-Weg zu umständlich ist.

## PTV

`scripts/ptv_routing.py lanes.json ptv_cache.json` braucht `PTV_API_KEY` als Umgebungsvariable (`setx PTV_API_KEY "<schlüssel>"` einmalig in PowerShell, danach neues Fenster). Den Schlüssel gibt Edin aus; er steht in keiner Datei dieses Skills. Profil `EUR_TRUCK_40T`, Schweiz und Liechtenstein gemieden außer bei Schweizer Zielen, Mautkosten in EUR. Ergebnis je Lane: km, Fahrzeit h, Maut €. Erst `relationen_km` in der Datenbank prüfen, dort liegen 157 gecachte PLZ2-Relationen.
