---
name: logix-tender-kalkulation
description: Kalkuliert Frachttender (RFQ, Rate Cards, Ausschreibungen, Preisanfragen mit vielen Relationen) für die LogiX GmbH nach den verbindlichen Hausregeln und schreibt die Preise zurück in die Angebotsdatei des Kunden. Immer verwenden, wenn ein Tender, RFQ, eine Rate Card, ein Transporeon- oder Portal-Export, eine Lane-Liste oder eine Preisanfrage mit mehr als ein paar Relationen zu bepreisen ist, auch wenn der Nutzer nur sagt „rechne das mal" oder „mach mir Preise dafür". Ebenso verwenden für Nachrechnungen vor einer zweiten Verhandlungsrunde und für die Prüfung einer bereits kalkulierten Tenderdatei vor der Abgabe.
---

# LogiX Tender-Kalkulation

Dieser Skill macht aus einer Kundendatei mit Relationen ein abgabefertiges Angebot: Preise, Vorbehalte, Kalkulationsnachweis und Prüfprotokoll. Er ist das Ergebnis von acht Tendern im September 2026 (Lactalis, Reckitt, Knorr-Bremse, Plastipak, WEIG, Dunlop, Schulte Trebsen, Nyrstar) und enthält jede Regel, die dort teuer gelernt wurde. Die Reihenfolge der Schritte ist nicht Bürokratie, sondern der Grund, warum die letzten Angebote sauber rausgingen.

Arbeitssprache mit dem Nutzer ist Deutsch. Zahlen im Chat, Dateien nur dort, wo sie gebraucht werden: die Angebotsdatei für den Kunden, die Kalkulationsdatei als Nachweis.

## Was am Ende vorliegen muss

1. **Angebotsdatei** = eine frische Kopie der Kundendatei, in der ausschließlich die Preis- und Kommentarspalten befüllt sind. Blattschutz, Datenprüfungen, Formate und alle anderen Zellen bleiben byteidentisch. Ablage: `Desktop\LogiX GmbH\<Kunde> <Tender> - LogiX Angebot.xlsx`.
2. **Kalkulationsdatei** `<Kunde> - Kalkulation <Datum>.xlsx` mit je Lane: km, Einkaufssatz und dessen Quelle, Equipment-Faktor, Zuschlag, Einkauf, Formelpreis, Untergrenze, Angebot, echter Deckungsbeitrag, Kommentar. Plus Blatt „Prüfbefunde".
3. **Eintrag im Cockpit** (Tabelle `logix.tender`, Notizfeld): Umfang, Ergebniszahlen, offene Punkte, Fassungsnummer. Jede Fassung wird angehängt, nichts überschrieben.
4. **Kurzmeldung im Chat**: bepreiste Lanes, Jahresvolumen, Anteil auf der Untergrenze, Lanes unter Ziel-DB (muss null sein), offene Entscheidungen für Edin, offene Fragen an den Kunden.

## Ablauf

### Schritt 1: Aufnahme, bevor gerechnet wird

Lies die komplette Kundendatei und alle Begleitdokumente (Anschreiben, Bedingungen, Fragenkatalog). Halte fest, was das Angebot bindet: Laufzeit, Preisgarantie, Dieselregel (all-in oder Floater, welche Referenz), Maut inklusive oder separat, Zoll, Palettentausch, Standgeld, Kapazitätszusagen, Strafen bei Ablehnung, Fristen. **Die Frist steht selten in der Datei.** Wenn sie fehlt, im Portal oder beim Kunden klären, nicht erfinden. Zwei Tender ohne Frist in der Datei wurden in Eile gerechnet, die es nicht gab.

Lege den Tender in `logix.tender` an (Name, Kunde, Plattform, Frist, Quelle) und schreibe die Aufnahme ins Notizfeld. Wenn der Tender schon existiert, hänge an.

Entscheide mit Edin den **Umfang**, bevor die erste Zahl fällt: alle Lanes oder Teilangebot, welches Equipment wir stellen können (kein Tank, Silo, Kipper, Kühler ohne Partner), ob Nicht-EU-Verkehre gewollt sind. Bei Nyrstar waren 335 von 359 Lanes Tank und Kipper, rechnen wäre Zeitverschwendung gewesen.

### Schritt 2: Lanes extrahieren

Schreibe ein kleines Parse-Skript nach dem Muster in `references/datenzugriff.md` (Abschnitt Lanes), das aus der Kundendatei eine Liste `lanes.json` macht. Jede Lane braucht: eindeutige Referenz und Zeilennummer in der Kundendatei, Ladeland, Lade-PLZ, Ladeort, Entladeland, Entlade-PLZ, Entladeort, Equipment, Menge (je Woche, Monat oder Jahr, wie der Kunde es angibt), km falls der Kunde sie vorgibt. Prüfe die Summen gegen die Datei: Anzahl Lanes, Summe der Mengen, Anzahl je Equipment.

**Ländercodes sind Kundenschreibweise, nicht ISO.** Dunlop schrieb `UK`, Schulte Trebsen `BIH`, Knorr `D`/`A`/`I`. Sammle die Codes aus den Daten und mappe sie ausdrücklich. Das Kalkulationsskript bricht bei unbekanntem Code ab, und das ist gewollt: ein unbekannter Code bedeutete bei Dunlop vier Lanes ohne Kanalzuschlag, 1.030 bis 2.580 € je Sendung zu billig.

### Schritt 3: Kilometer

Wenn der Kunde km vorgibt, nutze sie, denn er rechnet damit auch die Angebote der Mitbewerber. Sonst `scripts/ptv_routing.py` (PTV Developer API, Profil 40-t-Lkw, Schweiz gemieden außer bei Schweizer Zielen, Mautkosten als Nebenprodukt). Das Skript cacht je Lane und lässt sich wieder aufsetzen. Geokodierung mit PLZ + Ort + Land; scheitert sie, mit Ort + Land nachfassen und die Lane markieren.

### Schritt 4: Einkaufssätze aus der eigenen Historie

Die Grundlage jedes Preises ist, was LogiX für vergleichbare Touren tatsächlich an Frächter bezahlt hat. Quelle ist `logix.touren_kapazitaet` (Einkauf je Tour mit km) beziehungsweise die Sicht `logix.v_tender_relationen` (Einkauf €/km je Länderpaar). Zugriff siehe `references/datenzugriff.md`.

Regeln, die aus Fehlern stammen:
- **Beobachtete Werte niemals glätten.** Wenn DE→NL im Band 600–900 km 2,01 €/km kostet und im Band 900–1400 km 1,60, dann ist das so. Die Bandwerte stammen aus Stichproben unterschiedlicher Streckenlänge; entscheidend ist der absolute Einkaufspreis, nicht die Kurvenform. Eine Glättung auf 1,60 hätte die zweitgrößte Lane eines Tenders 24 Monate lang 135 € je Ladung unter den belegten Einkauf gedrückt.
- **Bei Zweifel die Touren abfragen**, nicht annehmen. Neun Schweden-Touren zeigten einen flachen Absolutpreis von 1.150 bis 1.950 € über 315 bis 741 km; der €/km-Satz war dort schlicht das falsche Modell (siehe Nordmodell in `references/kalkulationsregeln.md`).
- **Fährziele über das Zielland auflösen.** Fehlt das Länderpaar, gilt für GB, IE, SE, NO, FI, DK, GR, IS der Satz des Ziellands, mindestens aber das km-Band. Für Festlandsziele gilt das nicht, dort dominiert die Degression.
- **Fremde Annahmen nur zur sicheren Seite.** Das Angebot bindet ein bis zwei Jahre.

Die Kurven vom Stand September 2026 stehen als Ausgangspunkt in `scripts/regeln.json`. Vor jedem Tender gegen die aktuelle Historie prüfen und aktualisieren; die Datei ist ein Startwert, keine Wahrheit.

### Schritt 5: Kalkulation

`scripts/kalkulation.py lanes.json scripts/regeln.json <praefix>` rechnet jede Lane nach der verbindlichen Formel:

```
Angebot = (km × EK €/km × Equipment-Faktor + Zuschläge) ÷ (1 − Ziel-DB)
          aufgerundet auf 10 €, danach Untergrenze
```

Ziel-DB 12 %. Untergrenze 1.000 € bis 150 km, 1.250 € darüber. Werksshuttles (Pendel bis rund 50 km mit mehreren Umläufen am Tag) über den Tagessatz von 1.000 € je Lkw geteilt durch die Umläufe, nicht je Bewegung; das ist der Schalter `--shuttle` und eine Entscheidung von Edin je Tender (Nyrstar ja, Schulte Trebsen nein), ohne den Schalter gilt die Untergrenze auch auf 9 km. Zuschläge je Land (Kanal, Fähre, Zoll) stehen in `regeln.json` und gehören **in** die Marge: Ein Zuschlag außerhalb der Division trug null Deckungsbeitrag, und genau so stand es bis zum 15.09.2026 in drei Skripten. Alle Regeln mit Begründung: `references/kalkulationsregeln.md`.

Das Skript erzwingt danach **Monotonie** je Ladeland, Entladeland und Equipment (die längere Strecke ist nie billiger als die kürzere; Bandgrenzen und Untergrenze erzeugen sonst Dutzende Inversionen) und gibt identischen PLZ-Relationen denselben, höheren Preis. Korrekturen heben Preise, senken keine.

Der **ausgewiesene Deckungsbeitrag** ist `(Angebot − Einkauf − Zuschlag) ÷ Angebot`. Wer den Zuschlag als Gewinn zählt, sieht 31 % statt 9,5 % und sortiert vor der Abgabe nach der falschen Spalte.

### Schritt 6: Prüfrunde 1, Kalkulationsfreigabe

Bevor Edin die Zahlen sieht, prüfe die Kalkulation aus vier Perspektiven (Wettbewerb, Operatives, Tender-Bedingungen, Rechenlogik) nach `references/pruefprotokoll.md`. Wo Subagenten verfügbar sind, eine unabhängige Gegenprüfung anstoßen, die die Zahlen nicht kennt und versucht, sie zu widerlegen. Die Gegenprüfung fand beide Formelfehler, die eigene Rechnung hätte sie nie gefunden. 49 Befunde in Runde 1 sind normal, nicht peinlich.

Danach die Kurzmeldung an Edin mit den Entscheidungen, die nur er treffen kann: Untergrenze auf Mengenlanes aussetzen, Kurzstreckenshuttles, Anlaufaufschläge, Kapazitätszusagen, Nicht-EU-Verkehre. Erst nach seiner Freigabe weiter.

### Schritt 7: Angebotsdatei schreiben

Nie mit openpyxl in die Kundendatei schreiben, das entfernt Datenprüfungen und sharedStrings. `scripts/schreib_excel.ps1` kopiert das Original, öffnet die Kopie in Excel und schreibt nur die Preis- und Kommentarzellen. **Kein Zahlenformat setzen**: Unter deutscher Oberfläche speichert Excel `#,##0 "€"` als `#.##0,"€"`, und das angehängte Komma ist in OOXML eine Division durch 1.000. Eine Angebotsdatei zeigte deshalb alle 232 Preise als Tausendstel und war fast beim Kunden. Danach `scripts/blattschutz_zurueck.py`, weil Excel beim erneuten Schützen die Freigabeflags des Templates verliert. Details in `references/excel_abgabedatei.md`.

Kommentarspalte immer befüllen, nie auf „none" lassen. Sie ist meist das einzige Textfeld und damit der einzige Ort für Mindestpreis-, Zoll-, Palettentausch-, Abruf- und Dieselvorbehalt. Höchstens 200 Zeichen je Zelle, Portale schneiden bei 255 ab.

### Schritt 8: Prüfrunde 2, Abgabefreigabe

Prüfe die Datei, die tatsächlich rausgeht, nicht die Kalkulation: Anzeige der Preise über `Cell.Text` (nicht nur der Wert), Blattschutz identisch, keine Zelle außerhalb der Zielspalten verändert, Zeilenzuordnung stichprobenartig, Kommentarlängen, Ländercodes gegen die Zuschlagstabelle, Fährziele, Lanes unter Ziel-DB gleich null, Inversionen gleich null. Runde 2 fand den Faktor-1000-Fehler und die Fährziel-Lücke. Sie ist die wichtigere Runde.

### Schritt 9: Abgabe und Dokumentation

Die Abgabe im Portal macht Marco oder Edin selbst. Setze den Status in `logix.tender` erst auf „abgegeben", wenn jemand die Abgabe bestätigt hat, vorher „abgabefertig". Notiere im Notizfeld die Endzahlen und alles, was in Runde 2 offen bleibt (Fragen an den Kunden, Frächterangebote vor Runde 2 einholen).

## Wenn der Nutzer nur prüfen will

Bei einer bereits kalkulierten Datei oder vor einer zweiten Verhandlungsrunde direkt mit `references/pruefprotokoll.md` einsteigen. Zuerst die fünf Pflichtprüfungen (Zuschlag in der Marge, Ländercodes, keine Glättung, Fährziele, Monotonie), dann die Dateiprüfung. Tender, die vor dem 15.09.2026 abgegeben wurden, tragen den Zuschlagsfehler mit hoher Wahrscheinlichkeit noch.

## Berechtigungen und Umgebung

Der Nutzer arbeitet mit seinem eigenen Cockpit-Konto (Rolle sales oder dispo). Damit darf er `logix.tender` und `logix.tender_lanes` lesen und schreiben und die Historie (`touren_kapazitaet`, `auftraege`, `v_tender_relationen`) lesen. Der Zugriff läuft über die REST-Schnittstelle mit einem Anmelde-Token, das `scripts/db_login.py` mit den eigenen Zugangsdaten des Nutzers holt; das Passwort wird nirgends gespeichert und nie in Skripte geschrieben. Das Token liegt im Benutzerprofil (`~/.logix_cockpit_token.json`), nicht im Skill-Ordner, weil der schreibgeschützt sein kann. **Frage E-Mail und Passwort nie im Chat ab**, sie stünden sonst im Sitzungsverlauf. Starte die Anmeldung stattdessen in einem eigenen Fenster auf dem Rechner des Nutzers (`Start-Process powershell -ArgumentList '-NoExit','-Command','python "<Skillpfad>\scripts\db_login.py"'`), sag ihm, dass er dort seine Cockpit-Zugangsdaten eintippt, und warte auf seine Bestätigung, bevor du `db_abfrage.py` aufrufst. Dein eigenes Terminal hat keine Tastatureingabe, das Skript würde dort mit EOF abbrechen.

Alle Skriptpfade in diesem Skill sind relativ zum Skill-Verzeichnis, in dem diese SKILL.md liegt. Rufe die Skripte mit ihrem vollständigen Pfad auf; der Nutzer muss dafür nichts installieren oder ablegen, nur der PTV-Schlüssel und die Python-Pakete kommen aus seiner Umgebung. PTV braucht einen API-Schlüssel in der Umgebungsvariable `PTV_API_KEY`. Meldet `ptv_routing.py`, dass der Schlüssel fehlt, obwohl der Nutzer ihn gesetzt hat, läuft Claude Desktop noch mit der alten Umgebung: Der Nutzer muss Claude komplett beenden (auch im Infobereich) und neu starten, ein neues Fenster reicht nicht. Excel muss auf dem Rechner installiert sein. Details und Grenzen: `references/datenzugriff.md`.

## Dateien in diesem Skill

- `references/kalkulationsregeln.md`: Formel, Untergrenzen, Zuschläge, Fährziele, Nordmodell, Equipment-Faktoren, Kommentarbausteine, mit Begründung.
- `references/pruefprotokoll.md`: die fünf Pflichtprüfungen, Prüfrunde 1 und 2 als Checkliste, Befundformat.
- `references/excel_abgabedatei.md`: Angebotsdatei schreiben ohne sie zu beschädigen.
- `references/datenzugriff.md`: Datenbank, Sichten, Lanes parsen, Cockpit-Eintrag, Staging.
- `scripts/kalkulation.py`, `scripts/regeln.json`: Kalkulation mit allen Regeln.
- `scripts/ptv_routing.py`: km, Fahrzeit, Maut je Lane.
- `scripts/schreib_excel.ps1`, `scripts/blattschutz_zurueck.py`: Angebotsdatei.
- `scripts/db_login.py`, `scripts/db_abfrage.py`, `scripts/upload_json.py`: Datenzugriff.
