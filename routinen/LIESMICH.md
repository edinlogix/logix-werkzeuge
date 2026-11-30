# LogiX-Routinen (Skripte)

Gesichert am 18.11.2026 aus dem temporären Arbeitsordner von Claude, damit die Skripte einen Neustart überstehen.
Nur Code und Vorlagen, keine Daten. Eingabedateien (OP-Listen, Bankauszüge, Exporte) liegen nie hier.

- `montagsroutine/` – Parser der Montagsroutine KW47 (OP-Liste, Bank, R+V, Management-Bericht, Aufträge, Kontoblatt, Adressstamm-Abgleich). Dateinamen tragen die KW, in der sie zuletzt liefen.
- `teamsitzung/` – HTML-Vorlage des Teamsitzungs-PDF (Stand 16.11.2026; Druck mit Chrome headless).
- `ker/` – Parser für den KER-Bericht.
- `debitoren-mahnservice/` – Befüllen der A.B.S.-Debitorenliste mit E-Mail-Adressen (18.11.2026).

Aufruf immer mit `python -I` und Pfaden als Argument; Eingabedateien in eigenem Ordner.
