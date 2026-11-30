# Prüfprotokoll

Zwei Prüfrunden, nicht eine. Runde 1 prüft die Kalkulation vor der Freigabe durch Edin. Runde 2 prüft die Datei, die tatsächlich an den Kunden geht. Bei Schulte Trebsen und Dunlop fand Runde 1 49 Befunde inklusive beider Formelfehler; Runde 2 fand den Faktor-1000-Anzeigefehler und die Fährziel-Lücke. Beide Runden haben Fehler gefunden, die die eigene Rechnung für richtig hielt.

## Die fünf Pflichtprüfungen (gelten für jede Kalkulation)

1. **Zuschlag in der Marge.** `Angebot = (Einkauf + Zuschlag) ÷ 0,88`, nicht `Einkauf ÷ 0,88 + Zuschlag`. Ausgewiesener DB = `(Angebot − Einkauf − Zuschlag) ÷ Angebot`. Kontrolle: Median-DB der Zuschlagslanes muss bei 12 % liegen, nicht bei 9 % und nicht bei 30 %.
2. **Ländercodes gegen die Daten.** Alle Codes aus Lade- und Entladeland sammeln und gegen die Zuschlagstabelle halten. Unbekannter Code = Abbruch, nie stillschweigend 0. Kontrolle: Liste der Codes ausgeben, jeden einzeln bestätigen.
3. **Keine Glättung beobachteter Sätze.** Jede Abweichung von der Historie muss belegt sein (Touren abgefragt, Absolutpreis verglichen). Kontrolle: Spalte „EK-Quelle" je Lane; „geglättet" darf nicht vorkommen.
4. **Fährziele über das Zielland.** GB, IE, SE, NO, FI, DK, GR, IS ohne eigenes Länderpaar bekommen den Zielland-Satz, mindestens das Band. Festlandsziele nicht. Kontrolle: zwei Lanes mit gleicher km-Zahl und gleichem Fährziel ab verschiedenen Ländern dürfen nicht um Tausende auseinanderliegen.
5. **Monotonie.** Je Länderpaar und Equipment keine Inversion; identische PLZ-Relationen gleicher Preis. Kontrolle: Skript meldet 0 Inversionen.

## Prüfrunde 1: Kalkulationsfreigabe

Vier Perspektiven, jede als eigene Liste von Befunden. Wo Subagenten verfügbar sind, je Perspektive einen Prüfer, der die Kalkulationsdatei bekommt und den Auftrag, Fehler zu **finden**, nicht zu bestätigen.

**Wettbewerb**
- Liegt das Gesamtvolumen plausibel zur Kundenerwartung? (WEIG: unsere 31,6 Mio gegen erwartete 21 Mio, das gehört in die Entscheidung, nicht in die Datei.)
- Welche Lanes sind durch Untergrenze faktische Nicht-Gebote? Umsatzanteil nennen.
- Wo liegen wir gegen die eigene Verkaufshistorie auf derselben Relation (`v_tender_relationen.verkauf_eur_km`)?

**Operatives**
- Equipment, das wir nicht stellen, wirklich leer gelassen?
- Kapazitätszusagen gegen die acht Rundkurs-Lkw geprüft?
- Nicht-EU-Verkehre, Zolltragung, Slot- und Standgeldregeln, Palettentausch geklärt oder als Vorbehalt im Kommentar?
- Werksshuttles als Tagessatz gerechnet?

**Tender-Bedingungen**
- Frist bestätigt (Portal, Anschreiben, Kunde)?
- Dieselregel richtig umgesetzt (all-in, Floater, Matrix)? Einkauf und Angebot auf derselben Basis?
- Laufzeit und Preisgarantie in der Entscheidung genannt?
- Pflichtanlagen (Versicherungspolizze vom Versicherer, EU-Lizenz, Code of Conduct, Formulare) gelistet?
- Runde-2-Termine notiert?

**Rechenlogik**
- Die fünf Pflichtprüfungen.
- Stichprobe: fünf Lanes von Hand nachrechnen (km, EK, Faktor, Zuschlag, Formel, Untergrenze).
- Summen: Anzahl bepreist + ohne Preis = Anzahl Lanes; Jahresvolumen = Summe Angebot × Menge.
- Lanes unter 11,95 % echtem DB = 0.

Ergebnis an Edin: Kurzmeldung mit Zahlen und den Entscheidungen, die nur er treffen kann. Nicht weiter, bevor er freigibt.

## Prüfrunde 2: Abgabefreigabe

Prüft die Angebotsdatei, nie die Kalkulationsdatei.

1. **Anzeige der Preise.** Per Excel-COM `Cell.Text` von mindestens fünf Zellen lesen. `1.640` muss als `1640` oder `1.640` erscheinen, nicht als `1,640`. Der Wert (`Value2`) war beim Faktor-1000-Fehler korrekt, nur die Anzeige nicht.
2. **Byteidentität außerhalb der Zielspalten.** Original und Angebot mit openpyxl (nur lesen) zellweise vergleichen; jede Abweichung außerhalb der Preis- und Kommentarspalten ist ein Fehler.
3. **Blattschutz.** `sheetProtection`-Element im XML identisch zum Original (`scripts/blattschutz_zurueck.py` meldet es).
4. **Paketstruktur.** Gleiche Anzahl Teile im xlsx-Zip, sharedStrings und Datenprüfungen vorhanden.
5. **Zeilenzuordnung.** Fünf Lanes: Referenz in der Kundendatei gegen Preis in der Kalkulation.
6. **Kommentare.** Keine Zelle über 200 Zeichen, keine Zelle „none" oder leer bei bepreisten Lanes.
7. **Pflichtprüfungen 1 bis 5** noch einmal gegen die finale Preisliste.
8. **Dateiname und Ablage** nach Konvention, Original unverändert im Download.

Erst nach bestandener Runde 2 Status „abgabefertig" setzen. Die Abgabe bestätigt ein Mensch; erst dann „abgegeben".

## Befundformat

Jeder Befund mit: Nummer, Perspektive, Schwere (kritisch / wichtig / Hinweis), betroffene Lanes oder Zeilen, Wirkung in € je Ladung und je Jahr, Vorschlag. Kritisch ist alles, was Preise unter Einkauf, unter Ziel-DB oder außerhalb der Bindung erzeugt. In die Kalkulationsdatei kommt das Blatt „Prüfbefunde" mit allen Befunden und ihrem Status (behoben / offen / Entscheidung Edin).
