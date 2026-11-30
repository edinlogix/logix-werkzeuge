# Bestand LogiX GmbH

Stand 20.10.2026, zusammengestellt aus dem Gedächtnis der Sitzung „LogiX GmbH“. Nachschlagewerk für andere Sitzungen (z. B. KI Labor). Keine Zugangsdaten, keine Schlüssel.

---

## 1. Firma

| | |
|---|---|
| Firma | LogiX GmbH, Unterer Stadtplatz 11, 6330 Kufstein |
| Gegründet | Mai 2025 |
| Geschäft | Spedition ohne eigene LKW. Kapazität sind Frächter. Keine Fahrer, Personal = Disponenten und Verwaltung. |
| Geschäftsleitung | Edin Salkic, Jamal Bitic, Marco Kostenzer (im Firmenbuch nur Jamal) |
| Schwesterfirma | Smart Cargo GmbH, wird in LogiX verschmolzen. Konten 21400/32053 sind Verrechnungskonten. |
| 2025 (Rumpfjahr) | Betriebsleistung 526 T€, Rohertrag 15,3 %, Jahresüberschuss 44,5 T€, EK-Quote ~9,5 % |
| 2026 bis 18.10. | 2.727 Touren, 3,66 Mio € Umsatz, 313 T€ DB (8,56 %). Hochrechnung ≈ 4,8 Mio € |
| Ziel | 2027: 10–12 Mio € bei 12,3 % DB; langfristig 100 Mio € bei ≥ 12 % mit 25 Menschen und bis zu 75 digitalen Disponenten |

**Zwei Motoren:**
1. Spot/One-Way: Kundenladung an Frächter oder Börse, jede Tour muss selbst verdienen.
2. Rundkurs: Partner-LKW wird je km bezahlt (auch leer), Marge = Füllgrad. Profitabelster Bereich (KW 41: 16,4 % DB).

**Richtwerte:** 10 % DB je Tour (Richtwert, keine feste Grenze, ENT-5). 1 Rundkurs-LKW = min. 3.500 € Umsatz/Woche. Ziel min. 30 Rundkurs-LKW, gestreut auf viele Frächter.

## 2. Team

| Person | Rolle | Seit |
|---|---|---|
| Edin Salkic | Geschäftsleitung, Digitalisierung, externer Berater; baut Cockpit und Agenten selbst | Gründung |
| Jamal Bitic | Finanzen & Controlling (Liquidität, Zahlungsfreigaben, Kundenlimits, Factoring, Monatsbericht, Entscheidungsprotokoll). Seit 19.10. nicht mehr in der Disposition. Edins Sohn, Stellvertreter. | Gründung |
| Marco Kostenzer | Leitung Sparte Kunden = Sales (einziger Vertrieb) + Führung der Disposition. Hat am 19.10. Jamals Translogica-Konto und dessen Kunden übernommen. Berichtet an Jamal und Edin. | – |
| Claudia Muigg | Buchhaltung & Abrechnung (RZL, dotiga-Freigaben, OP, Bank, A.B.S., R+V-Portal) | 05/2026 |
| Daniel Modrego | Disposition DACH, Margen-Benchmark (Jahr ~13 %) | 04/2026 |
| Björn Petersen | Transport Manager Teilzeit (vormittags), Disposition/Frächterseite, kein Sales, Login info@ | – |
| Aleksandar „Alex“ Bakic | Disposition Frankreich + Frächterakquise, 5–7 Jahre Erfahrung, telefoniert übers Handy | 01.09.2026 |
| Lukas Sedlak | Disposition, Ladungen ab Frankreich, Quereinsteiger | 01.09.2026 |
| Ana Rivero | Disposition DACH (vorher Italien), Quereinsteigerin, spricht Italienisch/Spanisch/Englisch | 07.09.2026 |

- Teams in Translogica: **Team DACH** (Ana, Björn, Daniel), **Team Frankreich** (Aleksandar, Lukas). Jamals bisherige Touren laufen jetzt unter Marco.
- Arbeitszeit: 38,5 h, vor 08:00 am Platz, Freitag bis 15:30, 3 × 1 h Telefonakquise je Woche. Zeiterfassung im Cockpit (Eigenbau).
- Jeder hat eine eigene Stellenbeschreibung („Nordstern“) im Cockpit, Prüfung alle 3 Monate.
- Cockpit sieht alles: Edin, Jamal, Marco, Claudia. Übrige nur Zeiterfassung, Aufgaben, So arbeiten wir, Mein Nordstern, CRM-Rollen.

## 3. Systeme

| System | Zweck | Anmerkung |
|---|---|---|
| Translogica 11.70 (TMS) + dotiga | Aufträge, Touren, Plantafel, Abrechnung, Dokumente/CMR | Läuft auf dem alten Server, Migration durch Translogica offen (Ticket 269183, Termin bis 23.10. gefordert) |
| RZL | Buchhaltung im Haus, einzige Userin Claudia | Rückkanal RZL → Translogica für Zahlungen läuft seit 24.07.2026 |
| A.B.S. Factoring | ~95 % aller Geldeingänge | Oktober bisher 98 Zahlungen, 175 T€ |
| R+V Warenkreditversicherung | ProfiPolizze, Höchstentschädigung 270.000 €, Makler EFM Graz | Kein API. Portal nur durch Menschen. Limitliste wöchentlich ins Cockpit. 210 Limite, 4,81 Mio € |
| Supabase `jgqzocybgempovnloonj`, Schema `logix` | Datenzwilling: Aufträge, Touren, OP, Bank, Limits, R+V, Adressstamm, Telefon, Zeit, Aufgaben, Entscheidungen, Handbuch | Frankfurt, PRO. Schema `emu` gehört der EMU Live Agentur, strikt getrennt. 144 Objekte kommentiert |
| LogiX-Cockpit (Lovable, logix-cockpit-dash.lovable.app) | Dashboard, Limit-Abfrage, CRM, Challenge, Zeit, Aufgaben, Entscheidungen, So arbeiten wir, Mein Nordstern, TV-Seite | GitHub edinlogix/logix-cockpit-dash (privat). MCP-Server read-only unter /mcp |
| n8n | Mail-Ingestion (Metadaten) und künftige Agenten | Läuft noch am Arbeitsplatz-PC, Umzug auf den KI-Server geplant |
| Notion | Nur Führung: Besprechungsaufzeichnungen (Transkripte), Führungsrunde | Team wird nicht eingeladen |
| Microsoft 365 | Mail, Teams, Outlook-Connector für Claude | Telefonanlage INNOSOFT (CTI), A1-Festnetz; 3CX beschlossen, offen |
| TIMOCOM | Frachtbörse | Ab 01.01.2027 nur noch Chat, keine Mails |
| PTV Developer | km und Maut für Preiskalkulation | Nie über CH, Italien über den Brenner |
| Spedifort (go.spedifort.com) | E-Learning, Onboarding | Connector in Claude seit 19.10. live; Kurshülle „Onboarding Logix GmbH“ angelegt |
| recruiting.ki + Meta | Frächter- und Disponenten-Kampagnen | Auto-Sync nach Supabase alle 30 min |
| Claude (Desktop-App, Code-Tab) | Alle Sitzungen: LogiX GmbH, EMU Live Agentur, Claude Update, KI Labor, Spedifort Schulungen, Privat | Rechner Dell OptiPlex 3060 im Büro, Remote Control über Laptop |

Weitere Werkzeuge: PhantomBuster, Firecrawl, Clay, North Data, Higgsfield (Video), Marktdaten-API von Andreas Rinnhofer (Pilot bis 30.12.2026).

## 4. Server und Infrastruktur

- **Neuer Server:** Dell PowerEdge R6515 (16 Kerne EPYC, 128 GB RAM, 2 × 1,92 TB RAID, iDRAC9, Windows Server 2025 Standard, 5 CALs), 18-HE-Rack, ~12.000 € netto, Lieferant EDV-Technik.tirol (Manuel Pfeifer), eingebaut Ende August 2026. **Rolle: Betrieb** (Translogica-VM, dotiga-VM, RZL). Keine GPU. USV APC 750.
- **Alter Server:** Dell PowerEdge Tower, Baujahr 2019 (genaues Modell offen). Heute läuft darauf Translogica. **Rolle nach der Migration: KI-Server und Labor** für n8n, Agenten und alles mit KI (Edin 14.10.2026). Vorher: Plattenzustand prüfen, Ubuntu frisch, Backup auf den neuen Server, eigene Zugangsdaten, nur nötige Freigaben, Ausfall in der Betriebsampel. Ausweich: Ubuntu-VM auf dem R6515.
- KI selbst läuft in der Cloud (Claude), der KI-Server orchestriert nur. Lokale KI-Hardware (z. B. DGX Spark) ist Thema für später, nicht kaufen.
- Netzwerk: KufNet, bis 850/283 Mbit.
- Grundsatz: Trennung Betriebsserver ↔ KI-Server, Zwei-Faktor für Supabase, M365, GitHub, Lovable; API-Schlüssel nur als Umgebungsvariable auf dem Server.

## 5. Frächter und Rundkurs (Stand 19.10.2026)

- **14 Züge** auf der Plantafel, Ziel 20 bis 31.10. (Challenge Oktober: 5 neue, 39 Kandidaten in der Pipeline).
- Aktive Rundkurs-Partner: Inter Transped (4 Züge), SIRION (3), Binar Speed (2), ADMJ Screen/Artur (2), Marcin Kwiatkowski (1), VIGIDAS (1), LAUDO (1). Pausiert: LogConcept, Elistorcar.
- Rundkurs-Partner bekommen bessere Zahlungsziele (7–14 Tage).
- Frächter-Leads kommen aus Meta-Kampagnen in Polen und Litauen (recruiting.ki), Google Maps (PhantomBuster) und North Data. Polen liefert bessere Leads als Litauen.
- Neuer Frächter: Prüfung nach dem Ablauf „Neuen Frächter prüfen und beauftragen“ (Spedifort-Kurs in Arbeit). Ladeauftrag nur aus Translogica an hinterlegte Adresse. Phantomfrachtführer sind das Hauptrisiko.

## 6. Kunden und Vertrieb

- Nur Direktverlader als Kunden (9,1 % DB gegenüber 6,5 % bei Speditionen).
- Kundenverteilung: seit 19.10. wählt jeder seine Kunden selbst aus einer gemeinsamen Liste (ENT-6), Schwerpunkt Bestandskunden ausbauen und verlorene Kunden zurückholen.
- CRM läuft im Cockpit, nicht in HubSpot. Akquiselisten gehören ins Cockpit, nicht in Excel.
- Tender werden mit der Tender-Kalkulation (Skill „logix-tender-kalkulation“) gerechnet: Zuschlag innerhalb der Marge, 4 Pflichtprüfungen, Tagespauschale Kurzstrecke min. 1.250 €.
- Limit-Abfrage im Cockpit vor jedem größeren Auftrag: prüft internes Limit, R+V-Limit, offene Posten und Frachtbörsen-Ausschluss.
- Größte neue Kunden Oktober: Procter & Gamble (R+V-Limit 300.000 €, Rechnungen über Tungsten in Klärung), Agrarservice Terra.

## 7. Finanzen (Stand 19.10.2026)

| | |
|---|---|
| Offene Posten Debitoren | 669.381 € |
| Offene Posten Kreditoren | 458.103 € |
| Bank | 30.113,67 € (Volksbank Tirol, 16.10.) |
| A.B.S. Oktober | 98 Zahlungen, 175.333 €, Abzüge 6.530 € |
| R+V | 210 Limite, 4.809.500 € |
| Rote Liste | MULTIAIR 8.520 € bei 1.000 € Limit (dritte Woche) |
| Fixkosten | ~26,8 T€/Monat |

- Liquidität ist dünn: Tiefststände 15–20 T€, engste Phase 11.–20. des Monats.
- Mahnlauf bleibt in Translogica, nur auf frischem FIBU-Stand. Factoring-Forderungen per Mahnsperre ausnehmen.
- Limit-Regel: jeder Kunde startet intern mit 2.000 €, R+V automatisch 5.000 € für neue Kunden, bis 10.000 € bei guter Zahlungserfahrung, darüber Antrag.

## 8. Routinen

| Routine | Wann | Inhalt |
|---|---|---|
| Morgencheck | Täglich, wenn Edin die Uhrzeit nennt | Supabase, Betriebsampel, Zeiterfassung, Aufgaben, R+V, Notion, Tagesplan |
| Montagsroutine | Montag | 10 Importe in den Datenzwilling, Kontrollsummen, Ampeln, Gedächtnis-Check |
| Teamsitzung | Montag 13:45 | PDF-Unterlage vorher, Notion-Aufzeichnung nachher, Aufgaben ins Cockpit |
| Führungsrunde | Nach Bedarf (Edin, Jamal, Marco) | Beschlüsse als Entscheidungen ENT-n im Cockpit, Prüfung nach 3 Monaten |
| R+V-Portalprüfung | Werktags 12:00 und 17:00 (AVB 9.2) | Durch Claudia im Portal, Bestätigung im Cockpit. Seit 13.10. nie bestätigt, Konzept wird bis 22.10. neu entschieden |
| R+V-Nachtlauf | Täglich 03:00 (pg_cron) | Fristen, Anträge, ungenutzte Limite |
| CRM-Nachtlauf | Nächtlich | Kunden, Frächter, Beziehungen aus dem Adressstamm |
| Betriebsampel | Bei jedem Morgencheck | `logix.betrieb_systeme`, jedes System hat Prüf-SQL, Intervall und Verantwortlichen |

## 9. Entscheidungen im Cockpit (ENT)

| Nr. | Datum | Inhalt |
|---|---|---|
| ENT-1 | 12.10. | Wer entscheidet, steht dafür gerade. Gemeinsame Entscheidungen werden protokolliert und nach 3 Monaten geprüft. |
| ENT-2 | 14.10. | Stellenbeschreibung je Person, Prüfung alle 3 Monate. |
| ENT-3 | 14.10. | Marco leitet Sparte Kunden (Vertrieb + Disposition), Jamal übernimmt Finanzen & Controlling. |
| ENT-4 | 15.10. | Aufgaben, Entscheidungen und Handbuch laufen im Cockpit; Notion nur für Aufzeichnungen und Führungsrunde. |
| ENT-5 | 15.10. | Befugnisse: 10 % DB Richtwert; Zahlungsziele Marco; Gutschriften Finanzen; Rahmenverträge und Investitionen gemeinsam; Rückladungen ohne Untergrenze. |
| ENT-6 | 19.10. | Jamal disponiert nicht mehr, Marco übernimmt seine Disposition; Kunden wählt jeder aus einer gemeinsamen Liste. |

## 10. Laufende Projekte und offene Punkte

- **Translogica-Servermigration:** Angebot seit 03.09. angenommen, zweimal nicht eingeteilt. Termin bis Fr 23.10. gefordert, sonst Eskalation an die Leitung von Translogica.
- **R+V-Konzept neu:** Edin will Limitanfragen aus dem Cockpit heraus stellen und automatisieren. Offen: Weg zu R+V (Mail an EFM mit 4 Fragen nicht gesendet), Schwellen, Stufe A/B. Entscheidung bis 22.10. (AUF-23).
- **KI-Disponent (Nordstern):** Treppe Datenzwilling (läuft) → Vergabe-Assistent → Wächter → Co-Pilot → Teilautonomie. „Türschwellen-Regel“: Agenten arbeiten bis zur Türschwelle, durch die Tür geht der Mensch (Kundenkontakt, Verhandlung, Zahlungsfreigabe).
- **Methode:** Routinen erst von Hand aneignen, dann festigen, dann automatisieren, dann an Agenten übergeben.
- **n8n-Umzug** auf den KI-Server mit Manuel; vorher Mail-Variante (Volltext oder nur Metadaten) entscheiden, Prompt-Injection-Schutz, DSGVO-Unterlagen.
- **Onboarding:** Alle bis 23.10. im Cockpit (Pflichtseiten bestätigen, Nordstern lesen, Spedifort-Kurs „Phantomfrachtführer“ mit Zertifikat).
- **Offene Aufgaben:** AUF-6 verpasste R+V-Prüfungen, AUF-9 ungenutzte Limite, AUF-22 Notion-Einladung Jamal/Marco, AUF-25 P&G/Tungsten/Factoring, AUF-26 Nordstern-Sätze, AUF-27 Ladestellen-Regel, AUF-28 Spedifort-Kurs, AUF-29 Zahlungserinnerungen, AUF-30 Phishing-Schulung, AUF-31 Besetzung 26.10., AUF-33 Kundenliste, AUF-34 Kundensegment.
- **Nationalfeiertag 26.10.** nur in Österreich, Besetzung offen; Teamsitzung vermutlich Di 27.10.

## 11. Externe Ansprechpartner

| Wer | Wofür |
|---|---|
| Manuel Pfeifer, EDV-Technik.tirol | Server, Netzwerk, IT |
| René Kolb, Translogica (Consulting) · Frederik Kluge / Artur Schönfeld (Support) | TMS, Migration |
| Stefan Entleitner, EA Steuerberatung Kufstein | Steuern, RZL-Einsicht |
| Michael Hochmuth, EFM Versicherungsmakler AG Graz | R+V-Polizze |
| Frau Geisler, A.B.S. Factoring | Zahlungslisten |
| Andreas Rinnhofer, AdviseR / SpediPilot | Masterclass, Marktdaten-API; keine LogiX-Daten ohne Freigabe |
| Gerhard, Spedifort | E-Learning, Connector |
| Jan Hofmann, recruiting.ki | Kampagnen |
| Tungsten | Rechnungsportal für P&G |

## 12. Regeln, die oft übersehen werden

- Edin, Jamal, Marco heißen „Geschäftsleitung“, nicht „Geschäftsführer“.
- Froneri nie in automatischen Mahnungen oder Meldungen; keine Kundennamen als Beispiele in Teamtexten.
- Björn hat nichts mit Sales zu tun.
- Martin Fellner (Bailos) hat mit LogiX nichts zu tun.
- Rundkurs-Partner mit Kundennummer sind Gegenverrechnung, keine Neukunden.
- Kunden-Leads nur Verlader.
- Leistungszahlen je Mitarbeiter offen ans ganze Team.
- Eine Kennzahl, ein Standard: DB wie die Translogica-Nachkalkulation.
- Dokumente nur auf Zuruf; Ausnahme: das Sitzungs-PDF jeden Montag.
- Nach außen geht nichts ohne Edin: Mails werden nur entworfen.
- Keine Passwörter, keine Schlüssel in Chats, Dateien oder Gedächtnis.
