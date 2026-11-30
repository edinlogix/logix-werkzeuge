# Neukunden-Pruefung Agent

Interaktiver CLI-Agent fuer die Logix GmbH, der durch den kompletten Neukunden-Pruef- und Onboarding-Prozess fuehrt (R+V Warenkreditversicherung).

## Setup

1. Python 3.12+ erforderlich

2. Dependencies installieren:
   ```
   cd neukunden-agent
   python -m pip install -r requirements.txt
   ```

3. API-Key konfigurieren:
   ```
   copy .env.example .env
   ```
   Dann `.env` oeffnen und den Anthropic API-Key eintragen.

## Starten

```
python main.py
```

## Was der Agent macht

1. Fragt Schritt fuer Schritt nach Kundendaten
2. Fuehrt eine Risikobewertung durch (Sitzland, Sanktionen, Volumen)
3. Empfiehlt R+V Versicherungsschritte (Limitantrag, AKV-Auskunft)
4. Erstellt eine ausgefuellte Checkliste als Word-Dokument
5. Erinnert an laufende Pflichten

Die generierten Checklisten werden im Ordner `output/` gespeichert.

## Beenden

Tippen Sie `exit`, `quit` oder `beenden`.
