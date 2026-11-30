## Zweck
Zu jeder Mail auf einen Blick sehen, wer schreibt: Kunde, Frächter oder unbekannt. Dazu Limit-Ampel, Warnungen vor Phantomfrachtführern, ein Preisrechner für Anfragen und passende Frächter zur Relation. Die Buchhaltung sieht statt des Preisrechners das Konto des Absenders mit offenen Posten und den Aufträgen zu den genannten Nummern. Alles direkt neben der Mail, ohne ins Cockpit zu wechseln.

## Wer und wann
- **Für:** alle mit Cockpit-Zugang.
- **Wann:** bei jeder Mail von außen, vor allem bei Anfragen, Frächterangeboten und Weiterleitungen.

## Einrichten (einmal)
1. Das Add-in wird zentral verteilt. Nach der Freigabe kann es bis zu 24 Stunden dauern, bis es in Outlook erscheint.
2. Eine empfangene Mail anklicken. Dann oben im Menüband **Start → Apps** (vier Quadrate) oder an der Mail **„…“ → Apps** → **LogiX Cockpit**.
3. Mit dem **Cockpit-Zugang** anmelden (gleiche E-Mail und gleiches Passwort wie im Cockpit). Die Anmeldung bleibt gespeichert.
4. Oben im Fenster auf die **Stecknadel** klicken. Dann bleibt es offen und wechselt bei jeder Mail mit.
5. Empfohlen: **Zahnrad → E-Mail → Aktionen anpassen → LogiX Cockpit** anhaken. Dann sitzt der Knopf direkt an jeder Mail.

## Was das Fenster zeigt
### Absender
- **Kunde:** Status, Limit-Ampel, Betreuer, letzte Tour, Zahlungsziel. Knöpfe für Kundenakte, Limit prüfen und Preis für die häufigste Relation.
- **Limit nicht grün:** vor der Verladung prüfen. Abgelehnt heißt: Kunde sperren, keine Vorauskasse.
- **Frächter:** gesperrt oder geprüft, Rundkurs-Partner, fehlende Dokumente, Telefonnummer laut Stamm.
- **Unbekannter Absender:** die drei Prüfschritte und der Link zu „Neuen Frächter prüfen und beauftragen“.
- **Interne Mail:** Bei Weiterleitungen steht darunter der ursprüngliche externe Absender. Mit **Prüfen** wird er wie ein direkter Absender geprüft.
- **Newsletter:** nur eine graue Zeile.
- **Beträge** (Umsatz, Offen, R+V-Limit) sehen nur Geschäftsleitung und Buchhaltung.

### Rot: sofort stoppen
- **Ähnliche Domain:** z. B. 0 statt o, i statt l oder eine andere Endung. Möglicher Phantomfrachtführer.
- **Antworten gehen an eine andere Adresse** als die des Absenders.
- **Anzeigename täuscht eine andere Adresse vor.**
- **Absender nicht bestätigt** (Prüfung durch Microsoft fehlgeschlagen).

Bei Rot: nicht antworten, nicht beauftragen. Rückruf nur über die Nummer aus dem TIMOCOM-Profil oder aus unserem Stamm, nie über eine Nummer aus der Mail. Leitung Sparte Kunden informieren.

### Gelb: erst vollständig prüfen
- Freemail-Adresse (Gmail, GMX, Outlook.com …), die nicht im Stamm steht.
- Auffälligkeiten bei der Absenderprüfung (SPF, DKIM).

### Preisrechner
- **Klappt von selbst auf, wenn die Mail Orte enthält:** mit Länderkürzel (DE-86473, A-6020), als PLZ mit Ort (86473 Ettringen), in Blöcken wie „Beladung/Entladung“ oder als Tabelle. **Immer prüfen, ob Lade- und Entladeort stimmen.**
- **KI:** Sieht die Mail nach einer Preisanfrage aus (Preis, Anfrage, Angebot, quote, rates …), liest zusätzlich die KI den Text, auch Fließtext wie „von Mailand nach Wien“. Dann steht dort „von der KI aus der Mail gelesen“. Mit **Mit KI lesen** bzw. **Neu mit KI lesen** startest du sie von Hand. Die KI bekommt den Mailtext ohne Mailadressen, Telefonnummern und Bankdaten und rechnet keine Preise.
- **Eine Relation:** steht direkt im Rechner, der Preis darunter.
- **Mehrere Relationen:** Liste mit Preis, km und DB je Strecke. **Im Rechner** übernimmt eine Zeile ins Formular. **Alle Preise kopieren** gibt einen fertigen Block für die Antwort.
- **km:** kommen aus unserem PTV-Speicher. Fehlt eine Strecke, fragt das Add-in PTV automatisch („PTV rechnet die km …“, ein paar Sekunden) und speichert sie für das nächste Mal.
- **Grauer Preis mit ≈:** Die km sind nur der Durchschnitt unserer Touren zwischen den Ländern. km prüfen und eintragen, sonst ist der Preis falsch.
- **Keine km bekannt, Ladeort fehlt oder Land unklar:** im Rechner ergänzen.
- **Teilladung:** bieten wir nicht an. Statt eines Preises steht ein Hinweis. Falls doch, von Hand rechnen.
- **Eine Ladestelle, mehrere Entladestellen:** Fährt ein LKW alle Stellen an, gilt der Preis bis zur letzten Stelle plus Stopps. Von Hand anpassen.
- **Anhänge** (Excel, PDF) liest das Add-in nicht. Große Listen im Tender-Modul rechnen.
- **Ziel-DB** 10 % oder 12,3 %, Häkchen **Kühlauflieger**.
- **Hausregeln sind eingerechnet:** nie unter der Tagespauschale (bis 150 km 1.000 €, sonst 1.250 € je Sendung), Frankreich-Inland mindestens 1,70 €/km Einkauf, Kühlauflieger Einkauf plus 25 %.
- **Preis kopieren** für die Antwort, **Im Cockpit öffnen** für die Details.
- Der Preis ist ein Vorschlag aus unseren eigenen Touren und den PTV-km. Vor dem Angebot gegenprüfen.

### Frächtervorschlag
- **Unter jedem Preis** steht die Liste **Frächter** für diese Relation: bei einer Relation aus der Mail, bei eigener Eingabe im Rechner und nach **Im Rechner** in einer Liste.
- **Reihenfolge:** zuerst unsere **Rundkurs-Partner** (grün markiert), vorne die, deren LKW zuletzt im Ladeland entladen hat. Danach die Frächter, die schon für uns gefahren sind: zuerst gleiche Lade- und Entladeregion, dann gleiche Laderegion und gleiches Zielland, dann gleiches Länderpaar. Gesperrte Frächter erscheinen nie.
- **Je Frächter:** wie gut er passt, Anzahl Touren, letzte Tour, bei Rundkurs-Partnern der letzte Entladeort des LKW. Telefon und Mail mit einem Klick kopieren. Vier stehen sofort da, **Alle zeigen** klappt den Rest auf.
- **Ø Einkauf und DB** je Frächter sehen nur Geschäftsleitung und Buchhaltung.
- **Datenstand** steht im Kopf („Daten bis …“). Touren und LKW-Standorte kommen aus dem wöchentlichen Export aus Translogica. Ob der LKW wirklich frei ist, immer beim Frächter erfragen.
- **Keine Treffer:** Wir sind die Strecke noch nicht gefahren. Frächter über TIMOCOM suchen und nach „Neuen Frächter prüfen und beauftragen“ prüfen.
- Die Liste ist ein Vorschlag. Auswahl und Prüfung (CMR-Polizze, Limit-Ampel des Kunden) bleiben beim Disponenten.

### Buchhaltung
- **Für:** Buchhaltung und Geschäftsleitung. Nur bei ihnen erscheint der Block **Buchhaltung**; die Buchhaltung sieht dafür keinen Preisrechner.
- **Konto des Absenders:** Debitor (Kunde) oder Kreditor (Frächter) mit Zahlungsziel, offenen und überfälligen Posten, nicht zugeordneten Zahlungen und der Postenliste (höchstens 25 Zeilen, der Rest über **Forderungen** bzw. **Verbindlichkeiten im Cockpit**). Bei Kreditoren sind doppelte Belege (gleiche Belegnummer, gleiches Datum, gleicher Betrag) gelb markiert: vor der Zahlung prüfen.
- **Aufträge und Rechnungen zur Mail:** Das Add-in liest Auftragsnummern (LA…, LF…, A…) sowie Rechnungs- und Belegnummern aus Betreff, Text und Anhangnamen. Dazu zeigt es den Auftrag (Kunde, Frächter, Strecke, Abrechnungsstand) oder den offenen Posten. Ein gelber Hinweis bedeutet: Die Nummer gehört nicht zum Absender. Nachfragen statt annehmen. Fremde Rechnungsnummern von Eingangsrechnungen findet es nicht, weil RZL dafür eigene Belegnummern vergibt.
- **Klick kopiert:** Jede Nummer (Auftrag, Debitor/Kreditor, Beleg, Rechnung) landet mit einem Klick in der Zwischenablage, etwa für die Suche in RZL oder Translogica. Kurz erscheint „kopiert“.
- **Absender nicht im Stamm:** Zu dieser Adresse gibt es keinen Debitor oder Kreditor. Zahlungsavise oder Rechnungen von dort erst nach Prüfung bearbeiten.
- **Rot „Bankverbindung in der Mail“:** Neue oder geänderte Bankdaten nie aus der Mail übernehmen. Rückruf über die bekannte Nummer aus Translogica oder dem Cockpit, nie über eine Nummer aus der Mail, und erst nach Bestätigung ändern.
- Die offenen Posten kommen aus dem wöchentlichen Import aus RZL, der Stand steht unten im Block. Maßgeblich bleibt RZL.

## Wichtig
- Die Daten kommen aus dem Cockpit und sind **nur intern**. Keine Screenshots an Kunden oder Frächter.
- Das Add-in ersetzt nicht den TIMOCOM-Check und nicht die Prüfung nach „Neuen Frächter prüfen und beauftragen“.
- Fehler oder Wünsche an die Geschäftsleitung.
