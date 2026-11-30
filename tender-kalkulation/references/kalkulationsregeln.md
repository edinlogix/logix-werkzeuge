# Kalkulationsregeln LogiX (Stand 22.09.2026)

Jede Regel hier hat einen Grund, und der Grund steht dabei. Wer eine Regel ändern will, ändert sie mit Edin und schreibt den neuen Grund dazu.

## 1. Die Formel

```
Einkauf   = km × EK €/km × Equipment-Faktor          (bei Schweden: Nordmodell, siehe 6)
Zuschlag  = Zuschlag Entladeland + Zuschlag Ladeland  (siehe 4)
Formel    = aufrunden_auf_10( (Einkauf + Zuschlag) ÷ (1 − Ziel-DB) )
Angebot   = max(Formel, Untergrenze)                  (siehe 3)
echter DB = (Angebot − Einkauf − Zuschlag) ÷ Angebot
```

Ziel-DB 12 % (Kärcher 12,3 % war eine Ausnahme auf Edins Wunsch). Der Zuschlag steht **innerhalb** der Division. Bis 15.09.2026 stand er außerhalb (`km × EK ÷ 0,88 + Zuschlag`); dadurch trug er null Deckungsbeitrag. Bei Schulte Trebsen lagen deshalb alle 225 Zuschlagslanen unter Ziel (GB 9,5 %, schlimmster Fall 7,8 %), bei Dunlop 22 Lanes bei 10,1 bis 11,5 %. Der Margenverlust je Ladung beträgt Zuschlag × 0,136, bei 750 € Kanalzuschlag rund 102 €.

Aufrunden auf 10 € macht die Preisliste lesbar und vermeidet Cent-Preise, die nach Rechenfehler aussehen.

## 2. Einkaufssätze

Quelle ist immer die eigene Frächterhistorie. Reihenfolge:

1. **Länderpaar-Kurve** (Ladeland, Entladeland) nach km-Band, aus `logix.touren_kapazitaet` beziehungsweise `v_tender_relationen`. Bandgrenzen 150 / 300 / 600 / 900 / 1.400 km, jeweils einschließlich (`<=`), gleich wie die Untergrenze.
2. **Fährziel-Fallback**: Fehlt das Länderpaar und ist das Entladeland GB, IE, SE, NO, FI, DK, GR oder IS, gilt die Kurve des Ziellands (bevorzugt ab DE), mindestens aber das km-Band. Fähre, Maut, Zoll und Rückladermarkt hängen am Zielland, nicht an der Entfernung. Ohne diese Regel kostete NL→SE (1.079 km) 2.140 € und DE→SE (1.082 km) 3.980 €.
3. **km-Band** als letzte Stufe: 150 km 4,20 / 300 km 2,78 / 600 km 2,06 / 900 km 1,68 / 1.400 km 1,54 / darüber 1,45 €/km (Stand 09/2026).

Für Festlandsziele **kein** Zielland-Fallback: Belgrad→Hannover mit dem deutschen Inlandssatz 2,14 wäre genauso falsch wie das Band mit 1,45. Dort das km-Band nehmen und die Lane als „dünne Datenlage" markieren.

**Nie glätten.** Die Kurven springen (DE→NL: 1,30 / 2,01 / 1,60). Das ist kein Fehler, sondern Stichprobenstreuung bei unterschiedlichen Absolutpreisen. Wer glättet, drückt Preise unter belegten Einkauf. Bei Zweifel die Touren des Bands abfragen und den Absolutpreis ansehen.

Die Kurven vom 15.09.2026 stehen in `scripts/regeln.json` unter `historie`. Vor jedem Tender aktualisieren: `select * from logix.v_tender_relationen` liefert Einkauf €/km je Länderpaar mit Tourenzahl und Datum der letzten Tour; je Band braucht es eine eigene Abfrage auf `touren_kapazitaet` (Beispiel in `datenzugriff.md`).

## 3. Untergrenzen (Regel Edin, 03.09.2026)

- bis 150 km: **1.000 €** je Sendung
- über 150 km: **1.250 €** je Sendung
- **Werksshuttle** (Pendel bis rund 50 km, mehrere Umläufe am Tag): Tagessatz **1.000 € je Lkw**, geteilt durch die Umläufe am Tag. Umläufe = 9 Stunden ÷ (2 × km ÷ 45 km/h + 1,25 h Be- und Entladen), mindestens 1. Bei Nyrstar ergab das 250 bis 500 € je Bewegung für Balen→Pelt mit 19 Ladungen am Tag; 1.000 € je Bewegung wäre ein Nicht-Gebot gewesen.

Die Shuttle-Regel ist im Skript ein Schalter (`--shuttle`) und gilt nur, wenn Edin sie für den Tender freigibt. Ohne Schalter bekommt auch eine 9-km-Lane die 1.000 €; bei Schulte Trebsen war das so gewollt (19 Kurzstrecken, alle auf 1.000 €), bei Nyrstar nicht (Balen→Pelt mit 19 Ladungen am Tag).

Die Untergrenze ist eine Geschäftsentscheidung, keine Kostenrechnung. Sie erzeugt bei Kurzstrecken faktische Nicht-Gebote (Polch 13 km zu 1.000 € = 77 €/km). Das ist gewollt, solange Edin es nicht für den konkreten Tender aussetzt. Lanes auf der Untergrenze in der Kalkulationsdatei kennzeichnen und ihren Umsatzanteil melden; bei Schulte Trebsen waren es 50 % des Volumens, das gehört in die Entscheidung.

## 4. Zuschläge je Land (in €, je Sendung, in die Marge)

| Land | Code(s) beim Kunden | Zuschlag | Grund |
|---|---|---|---|
| Großbritannien | GB, UK | 750 | Kanal, Zoll, Rückladermarkt |
| Irland | IE, IRL | 900 | Fähre + GB-Transit |
| Schweden | SE, S | 250 | Öresund |
| Norwegen | NO, N | 400 | Fähre, Zoll |
| Finnland | FI, FIN | 700 | Fähre |
| Dänemark | DK | 150 | Brücken |
| Schweiz | CH | 150 | Zoll |
| Rumänien, Bulgarien | RO, BG | 150 | Grenzwartezeit |
| Griechenland | GR | 550 | Fähre |
| Türkei | TR | 550 | Zoll, Wartezeit |
| Serbien | RS | 250 | Zoll T1 |
| Bosnien | BA, BIH | 250 | Zoll |
| San Marino | SM | 150 | Zoll |
| Island | IS | kein Angebot | Seefracht |
| Irak | IQ | 1.500 | einmalig bei Reckitt, Sonderfall |

Ohne Zuschlag: DE, AT, NL, BE, FR, IT, ES, PT, PL, CZ, SK, HU, SI, HR, LT, LV, EE, LU. **Jeder andere Code muss das Skript stoppen.** Die Tabelle in `regeln.json` ist die maßgebliche; diese Übersicht dient dem Lesen.

Zuschläge für Lade- und Entladeland addieren sich (GB→SE zahlt beides).

## 5. Equipment-Faktoren auf den Einkauf

| Equipment | Faktor | Bemerkung |
|---|---|---|
| Tautliner / Standard 25 t | 1,00 | Basis |
| Mega-Trailer 25 t | 1,08 | knapper Markt |
| Tautliner 28,5 t (Int.) | 1,12 | Sondergenehmigung, wenige Frächter |
| Mega 28,5 t (Int.) | 1,20 | |
| Kühler (Reefer) | 1,25 | Lactalis-Regel Edin 03.09. |
| ADR | 1,10 oder +75 € je Sendung | Reckitt 1,10; Nyrstar +75 € auf Kurzstrecke |
| Doppelstock | +10 % auf den Preis | Lactalis |
| Joloda, Paperliner, Tank, Silo, Kipper, Koffer | kein Angebot | nicht im Fuhrpark, nur mit Partner |

Bei Equipment, das wir nicht stellen, die Lane leer lassen und im Kommentar „Angebot auf Anfrage" schreiben. Die meisten Vorlagen erlauben leere Zellen ausdrücklich.

## 6. Nordmodell Schweden

Schweden hat eine Fixkostenstruktur (Öresund oder Fähre, ein zusätzlicher Tag, schlechter Rückladermarkt). Neun eigene Touren 2026 kosteten flach 1.150 bis 1.950 € über 315 bis 741 km; der €/km-Wert fiel dabei von 5,56 auf 2,63. Ein km-Satz von 3,00 ergab auf 1.100 km 3.260 € Einkauf, 67 % über der teuersten je bezahlten Tour.

```
Einkauf SE = (1.950 € + max(0, km − 741) × 1,40 €/km) × Equipment-Faktor
```

Gilt nur für Schweden. Dänemark, Norwegen, Finnland haben zu wenige und zu streuende Touren (Dänemark 868 € bei 584 km bis 2.320 € bei 731 km) und laufen auf Kurve beziehungsweise Band. Vor einer zweiten Runde dort je zwei Frächterangebote einholen.

## 7. Monotonie und Gleichbehandlung

Je (Ladeland, Entladeland, Equipment) sortiert nach km darf der Preis nicht fallen. Identische PLZ-Relationen bekommen denselben Preis, den höheren. Beides läuft in einer Schleife bis zur Stabilität, weil sich die Regeln gegenseitig auslösen. Korrekturen heben, senken nie. Bei Schulte Trebsen waren es 114 Inversionen auf 62 Lanes, entstanden allein aus Bandgrenzen und Untergrenze.

## 8. Diesel

Drei Varianten, die der Tender vorgibt:
- **All-in mit Referenzpreis** (WEIG: 1,60 €/l brutto): Preis auf die Referenz zurückrechnen, Faktor = aktueller Diesel ÷ Referenz auf den Dieselanteil. Bei WEIG wurde durch 1,0774 geteilt. Einkauf **und** Angebot zurückrechnen, sonst zeigt die DB-Spalte 5,5 statt 12 %.
- **Linehaul ohne Diesel, Floater separat** (Nyrstar, Schulte Trebsen): Kommentar „Basispreis ohne Diesel". Floater-Referenz beim Kunden erfragen, wenn sie fehlt.
- **Dieselanteil-Matrix** (Lactalis 22,5 bis 42,5 %): 27,5 % für Fernverkehr.

Referenz für den Marktpreis: EU Weekly Oil Bulletin, Diesel Deutschland mit Steuern (07.09.2026: 2,328 €/l, +24 % seit Ende Juni).

## 9. Kommentarbausteine (zweisprachig, kurz)

- `Mindestpreis / min. charge` bei Lanes auf der Untergrenze
- `zzgl. Zoll u. Grenzstandzeit / plus customs a. border waiting` bei Nicht-EU (GB, CH, NO, RS, BA, SM, TR)
- `ohne Palettentausch / excl. pallet exchange` wenn die Datei Tausch nennt
- `auf Abruf / on call-off` bei Selbstabholung oder sporadischen Lanes
- `Basispreis ohne Diesel / base rate excl. diesel` bei Floater-Tendern
- `Equipment nicht im Fuhrpark, Angebot auf Anfrage / equipment not available, quote on request`
- `2. Ladestelle +50 € / 2nd stop +50 €` wo der Tender Zusatzstopps regelt

Höchstens 200 Zeichen je Zelle.

## 10. Kapazitätszusagen

Kapazität nach Fahrzeugen, nicht nach Bedarf. LogiX hat acht feste Rundkurs-Lkw in Europa. Faustregel bei Wochenzusagen: garantiert 10 % des Wochenbedarfs, aufgerundet; Tag = 30 % davon. Bei Shuttle-Blöcken: garantiert zwei Lkw, erwartet drei, maximal der volle Bedarf. Zusagen bei Tendern mit Strafen (Reckitt: 300 € je abgelehnter Auftrag) besonders konservativ.
