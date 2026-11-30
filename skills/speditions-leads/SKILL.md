---
name: speditions-leads
description: >
  Extrahiert potenzielle Direktkunden-Leads aus Touren-CSVs einer Spedition. Analysiert, welche Touren
  für andere Speditionen/Frachtvermittler gefahren wurden, und identifiziert deren Ladestellen als
  potenzielle Leads für das Direktkundengeschäft. Erstellt priorisierte Lead-Listen als Excel sowie
  optionale Analyse-Reports (HTML/PDF/Word). Verwende diesen Skill immer wenn der User nach Leads,
  Ladestellen-Extraktion, Speditions-Analyse, Frachtvermittler-Auswertung, Direktkunden-Potenzial,
  oder Tour-Daten-Analyse fragt — auch wenn nicht explizit "Lead" gesagt wird. Trigger-Phrasen:
  "Leads extrahieren", "Ladestellen analysieren", "für welche Speditionen fahren wir", "Direktkunden finden",
  "Frachtvermittler auswerten", "Subunternehmer-Touren analysieren", "CSV auswerten", "Tour-Daten importieren".
---

# Speditions-Leads: Direktkunden aus Tour-Daten gewinnen

## Was dieser Skill macht

Dieses Workflow wandelt Rohdaten aus Touren-CSVs (typischerweise aus Speditionssoftware-Exporten) in
verwertbare Vertriebsinformationen um. Die zentrale Idee: Wenn eine Spedition Touren für andere
Speditionen/Frachtvermittler fährt, sind die tatsächlichen Ladestellen dieser Touren potenzielle
Direktkunden. Statt über einen Vermittler zu arbeiten (und Marge abzugeben), könnte man diese
Kunden direkt ansprechen.

## Schritt-für-Schritt Workflow

### 1. CSV einlesen und verstehen

Die Tour-CSVs kommen typischerweise aus österreichischen/deutschen Speditionssystemen:

- **Trennzeichen**: Semikolon (`;`)
- **Zahlenformat**: Deutsch — Punkt als Tausendertrennzeichen, Komma als Dezimaltrennzeichen (z.B. `1.234,56`)
- **Encoding**: UTF-8 oder Latin-1 (beides probieren)
- **Header**: Oft ist Zeile 1 ein Junk-Header (Reportname/Datum), die echten Spaltennamen stehen in Zeile 2. Prüfe das immer zuerst.

Typische relevante Spalten:

| Spalte | Bedeutung |
|--------|-----------|
| `Auftrag` | Auftragsnummer |
| `Kunde` | Auftraggeber der Tour (hier suchen wir Speditionen) |
| `Unternehmer` | Subunternehmer, der die Tour fährt |
| `Disponent` | Zuständiger Disponent |
| `1. Ladedatum` | Datum der ersten Beladung |
| `Ladestellen` | Beladepunkte — das sind unsere potenziellen Leads |
| `Entladestellen` | Entladepunkte |
| `Umsatz` | Erlös in EUR |
| `Aufwand` | Kosten in EUR |
| `DB` | Deckungsbeitrag (Marge) in EUR |
| `DB%` | Deckungsbeitrag in Prozent |
| `Storniert` | Storno-Kennzeichen (diese Touren ausfiltern) |

Die Spaltennamen können leicht variieren. Lies die tatsächlichen Header und mappe sie intelligent.

### 2. Speditionen/Frachtvermittler identifizieren

Das ist der wichtigste Schritt: Welche Kunden in der `Kunde`-Spalte sind selbst Speditionen
oder Frachtvermittler (also keine Endkunden)?

**Erkennungsmerkmale:**
- Firmenname enthält Begriffe wie: Spedition, Logistics, Logistik, Transport, Cargo, Freight, Fracht, Forwarding
- Bekannte große Speditionen: DACHSER, DSV, Gebrüder Weiss, Schenker, Kühne+Nagel, Rhenus, etc.
- Unternehmen, die selbst als `Unternehmer` (Subunternehmer) in anderen Touren auftauchen
- Im Zweifel: den User fragen

**Vorgehen:**
1. Zeige dem User die Liste aller Kunden mit Tourenanzahl
2. Schlage vor, welche davon Speditionen/Frachtvermittler sein könnten
3. Lass den User die Liste bestätigen oder ergänzen
4. Falls der User schon eine Liste hat (z.B. aus früheren Analysen), verwende diese

Bekannte Speditionen/Frachtvermittler aus bisherigen LogiX-Analysen (als Startpunkt, nicht als
feste Liste — immer an die tatsächlichen Daten anpassen):

```
LogiX GmbH, GRUBER LOGISTICS, Logistik Service GmbH, Europfast Int Spedition GmbH,
Geis Bischoff Logistics GmbH, Transa Spedition GmbH, DACHSER SE, DSV, DSV Road GmbH,
Möhlmann & Teschner Logistik GmbH, Noerpel Baienfurt GmbH, NEUFRA SPEDIZIONI ITALIA SRL,
Gebrüder Weiss Gesellschaft mbH, LAZZARINI TRASPORTI INTERNAZIONALI SRL,
Schoeller Allibert Services BV, WiegandLogistik GmbH, Spedition Oberhammer,
RHENUS LOGISTICS SPA, Heinloth Transport GmbH, Schäflein Spedition GmbH,
TISA Speditions AG, DS Spedition GmbH, Contino AS, Aigner Speditions GmbH,
Rotom Deutschland GmbH, Tobruk International GmbH, KARKO Fulfilment GmbH & Co KG,
Leopold Schäfer GmbH, Frank GmbH
```

### 3. Ladestellen als Leads extrahieren

Für alle Touren, deren Kunde eine identifizierte Spedition ist:

1. **Ladestelle parsen**: Das Feld `Ladestellen` enthält oft mehrere Stationen, kommagetrennt.
   Der erste Eintrag (vor dem ersten Komma) ist typischerweise der Firmenname der Ladestelle.
   ```python
   lead_name = ladestellen_field.split(",")[0].strip()
   ```

2. **Aggregieren pro Lead**:
   - Anzahl Touren (wie oft wir dort schon geladen haben)
   - Gesamtumsatz der Touren
   - Gesamtaufwand
   - Durchschnittlicher DB%
   - Über welche Speditionen die Touren liefen

3. **Priorisieren** — je öfter wir bei einer Ladestelle waren, desto stärker der Lead:
   - **A-Lead** (Hot): ≥ 5 Touren — hier gibt es regelmäßiges Frachtaufkommen
   - **B-Lead** (Warm): 3–4 Touren — relevantes Potenzial
   - **C-Lead** (Interessant): 2 Touren — könnte sich lohnen
   - Ladestellen mit nur 1 Tour werden erfasst, aber nicht als priorisierter Lead gewertet

### 4. Excel-Output erstellen

Erstelle eine Excel-Datei mit **3 Tabellenblättern** via `openpyxl`:

#### Blatt 1: "Prioritäts-Leads" (nur A/B/C-Leads)
Spalten: Rang, Firma, Priorität (A/B/C), Anzahl Touren, Gesamtumsatz, Ø DB%,
Via Speditionen (kommagetrennt), Kontakt (leer — für spätere Recherche), Notizen (leer)

- Sortiert nach Tourenanzahl absteigend
- Farbcodierung: A-Leads grün, B-Leads gelb, C-Leads orange (Hintergrund der Priorität-Zelle)
- Header-Zeile: Dunkles Blau (#1B3A5C) mit weißer Schrift, fett
- Auto-Filter aktivieren
- Erste Zeile einfrieren (freeze_panes)
- Spaltenbreiten automatisch anpassen

#### Blatt 2: "Alle Ladestellen"
Alle extrahierten Ladestellen inkl. derer mit nur 1 Tour. Gleiche Spalten wie Blatt 1.

#### Blatt 3: "Speditionen-Übersicht"
Spalten: Spedition, Anzahl Touren, Gesamtumsatz, Gesamtaufwand, DB, DB%,
Anzahl unterschiedliche Ladestellen, Top-3-Ladestellen

- Sortiert nach Tourenanzahl absteigend
- Zeigt, von welchen Vermittlern das meiste Potenzial kommt

**Formatierung durchgehend:**
- Zahlen im deutschen Format: `#,##0` für ganze Zahlen, `#,##0.00 €` für Beträge
- Prozente: `0.0%`
- Font: Arial, 10pt
- Dünne Rahmenlinien
- Zebra-Striping (jede zweite Zeile leicht grau hinterlegt)

### 5. Optionale Erweiterungen

Falls der User es wünscht, zusätzlich:

**Analyse-Report (HTML)**:
- Interaktives Dashboard mit Chart.js
- Kreisdiagramm: Anteil Speditions-Touren vs. Direktkunden
- Balkendiagramm: Top-20 Ladestellen nach Häufigkeit
- Tabelle mit Filterfunktion
- LogiX-Farbschema: Primär #1B3A5C, Akzent #2E86AB

**PDF-Report** (via ReportLab):
- A4, professionelles Layout
- Zusammenfassung der Key-Findings
- Top-Leads-Tabelle
- Wichtig: bei ReportLab `Spacer(1, 1)` statt `Spacer(1, HEIGHT)` verwenden (vermeidet LayoutError)

**Word-Report** (via docx/Node.js):
- Professionelles Dokument für Meetings
- Executive Summary + Detailtabellen

**Kontaktdaten-Recherche**:
- Falls Browser-Tools verfügbar (Claude in Chrome), Web-Recherche für die Top-Leads
- Firmenwebsite, Telefon, E-Mail, Ansprechpartner
- Ergebnisse direkt in die Excel-Spalte "Kontakt" eintragen

**CRM-Integration**:
- Falls HubSpot-MCP verfügbar, Leads direkt als Kontakte/Unternehmen anlegen

## Technische Hinweise

### CSV-Parsing

Das bundled Script `scripts/create_lead_excel.py` enthält die komplette Implementation.
Wichtige Details:

- **Encoding**: Versuche `utf-8-sig` (für BOM), `utf-8`, `latin-1`, `cp1252`
- **Header-Erkennung**: Die Zeile mit den meisten nicht-leeren Feldern ist der echte Header
  (Junk-Zeilen haben zwar viele Semikolons aber wenige Werte)
- **Storniert-Filter**: Beachte deutsche Werte ("FALSCH" = nicht storniert, "WAHR" = storniert)
- **Kundennamen**: Enthalten oft Ort nach Komma (z.B. "LogiX GmbH, 6330 Kufstein") —
  Speditions-Matching muss den Teil vor dem Komma prüfen
- **Zahlenformat**: `1 500,00` — Leerzeichen als Tausendertrennzeichen, Komma als Dezimal

### Excel-Erstellung mit openpyxl

Verwende das Script `scripts/create_lead_excel.py` direkt oder als Vorlage.
Es kann standalone ausgeführt werden:
```bash
python scripts/create_lead_excel.py <csv_path> <output.xlsx> [--speditionen list.txt]
```

### Zahlenformatierung

Alle Geldbeträge im deutschen Format mit Euro-Zeichen. In openpyxl:
```python
cell.number_format = '#,##0.00 €'
```

Für die Darstellung im Terminal oder in Reports:
```python
def format_eur(val):
    return f"€{val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
```

## Zusammenfassung

Der Kern dieses Skills ist einfach: **Finde heraus, wohin wir schon fahren (Ladestellen),
wenn wir für andere Speditionen arbeiten — und mach diese Orte zu unseren eigenen Kunden.**

Je öfter wir bei einer Ladestelle waren, desto stärker ist das Signal, dass dort regelmäßig
Fracht anfällt. Das macht den Vertrieb effizienter, weil wir nicht kalt akquirieren, sondern
auf bestehende Beziehungen und bekannte Routen aufbauen können.
