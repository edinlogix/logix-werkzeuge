# Die Angebotsdatei schreiben, ohne sie zu beschädigen

Die Kundendatei ist oft ein Formular mit Blattschutz, Datenprüfungen (Dropdowns), Formeln und Validierungsblättern. Portale importieren sie zurück und lehnen beschädigte Dateien ab oder, schlimmer, lesen falsche Werte. Deshalb:

## Regel 1: Immer eine frische Kopie des Originals

Original bleibt unverändert im Download. Kopie unter `Desktop\LogiX GmbH\<Kunde> <Tender> - LogiX Angebot.xlsx`. Bei jeder neuen Fassung die Kopie löschen und neu aus dem Original erzeugen; nie in eine alte Fassung hineinschreiben.

## Regel 2: Excel selbst schreiben lassen, nicht openpyxl

openpyxl entfernt beim Speichern Datenprüfungen, sharedStrings-Optimierungen und Blattschutz-Details. `scripts/schreib_excel.ps1` öffnet die Kopie per COM in Excel und schreibt ein Array in den Zielbereich. Aufruf:

```powershell
powershell -File scripts\schreib_excel.ps1 -Quelle "<Original.xlsx>" -Ziel "<Angebot.xlsx>" -Blatt "<Blattname>" -Daten "<zellen.json>"
```

`zellen.json` ist eine Liste `[{"z": 7, "s": 17, "w": 1640}, {"z": 7, "s": 18, "w": "Mindestpreis / min. charge"}, ...]` mit Zeile, Spalte, Wert. Zahlen als Zahl übergeben, Texte als Text. Das Skript entsperrt das Blatt, schreibt, sperrt wieder und gibt `Cell.Text` der ersten geschriebenen Zelle aus.

## Regel 3: Kein Zahlenformat setzen

Unter deutscher Excel-Oberfläche (de-AT, de-DE) übersetzt Excel Formatcodes: `#,##0 "€"` wird als `#.##0,"€"` gespeichert. Das angehängte Komma ist in OOXML eine Skalierung durch 1.000. Ergebnis bei Dunlop: alle 232 Preise erschienen als Tausendstel („1,640€"), der Wert war korrekt, die Anzeige nicht, die Datei war fast beim Kunden. `NumberFormat = "General"` wirft auf deutscher Oberfläche eine COM-Ausnahme. Die Kopie trägt ohnehin das Format des Originals. Also: nichts setzen.

## Regel 4: Blattschutz zurückschreiben

`$ws.Protect()` ohne Argumente setzt Standardwerte und verliert die Freigabeflags des Templates (zum Beispiel „Zellen formatieren erlaubt"). `scripts/blattschutz_zurueck.py <Original> <Angebot>` ersetzt das `sheetProtection`-Element im XML des Angebots durch das des Originals und lässt alles andere byteidentisch. Es meldet „identisch zum Original: True".

## Regel 5: Gegenmessen

Nach dem Schreiben:
- `Cell.Text` mehrerer Preiszellen lesen (Anzeige), nicht nur `Value2`.
- Original und Angebot mit openpyxl im Lesemodus zellweise vergleichen: außer den Zielspalten keine Abweichung.
- Anzahl Zip-Teile, sharedStrings und Datenprüfungen des Angebots gegen das Original.

## Bekannte Eigenheiten einzelner Vorlagen

- **Transporeon-Exporte**: Preisspalten oft als Text formatiert; Zahl als Zahl schreiben, Excel übernimmt. Leere Zelle = kein Gebot, teils auch 0 oder 999999 (Knorr). Vorlage lesen.
- **Rate Cards mit Validierungsblatt** (Schulte Trebsen): Dropdown-Werte auf einem versteckten Blatt; nie anfassen.
- **Zwei Blöcke nebeneinander** (Dunlop): Off-Take und Umfuhren auf demselben Blatt, zweites Blatt Dublette des ersten; alle Preisspalten füllen, die der Kunde ausfüllt.
- **Kommentarspalte** ist meist die einzige Textspalte; sie trägt die Vorbehalte (siehe Kalkulationsregeln, Abschnitt 9). Höchstens 200 Zeichen.

## Kalkulationsdatei

Die Kalkulationsdatei ist unsere eigene und darf mit openpyxl geschrieben werden. Ein Blatt „Kalkulation" (eine Zeile je Lane mit allen Zwischenwerten), ein Blatt „Prüfbefunde", ein Blatt „Annahmen" (Kurven, Zuschläge, Untergrenzen, Diesel, Fassung, Datum). Sie ist der Nachweis für die zweite Verhandlungsrunde und für die Nachkalkulation nach Zuschlag.
