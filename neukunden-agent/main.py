"""
Neukunden-Pruefung Agent fuer die Logix GmbH
Interaktiver CLI-Agent mit Anthropic Python SDK
"""

import asyncio
import json
import sys
import os

from dotenv import load_dotenv
import anthropic

from tools.checklist_docx import generate_neukunden_checklist
from prompts.system_prompt import SYSTEM_PROMPT

# .env laden (fuer ANTHROPIC_API_KEY)
load_dotenv()

BANNER = """
=====================================================================
          LOGIX GmbH - Neukunden-Pruefung Agent

  Dieser Agent fuehrt Sie durch den kompletten
  Neukunden-Pruef- und Onboarding-Prozess.

  Tippen Sie 'exit' oder 'quit' zum Beenden.
=====================================================================
"""

# Tool-Definition fuer die Claude API
CHECKLIST_TOOL = {
    "name": "generate_neukunden_checklist",
    "description": (
        "Erstellt eine vollstaendige Neukunden-Pruefungs-Checkliste als Word-Dokument (.docx). "
        "Rufe dieses Tool auf, nachdem alle Kundendaten erfasst und die Risikobewertung abgeschlossen ist."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "firmenname": {"type": "string", "description": "Name der Firma"},
            "rechtsform": {"type": "string", "description": "Rechtsform (z.B. GmbH, AG, e.U.)"},
            "strasse": {"type": "string", "description": "Strasse und Hausnummer"},
            "plz": {"type": "string", "description": "Postleitzahl"},
            "ort": {"type": "string", "description": "Ort/Stadt"},
            "land": {"type": "string", "description": "Land (z.B. Oesterreich, Deutschland)"},
            "uid_nummer": {"type": "string", "description": "UID-Nummer"},
            "ansprechpartner": {"type": "string", "description": "Name des Ansprechpartners"},
            "kontakt_email": {"type": "string", "description": "E-Mail-Adresse"},
            "kontakt_telefon": {"type": "string", "description": "Telefonnummer"},
            "geplantes_volumen": {"type": "string", "description": "Geplantes Auftragsvolumen"},
            "zahlungsbedingungen": {"type": "string", "description": "Gewuenschte Zahlungsbedingungen"},
            "sitzland_kategorie": {"type": "string", "description": "Sitzland-Kategorie (AT/DE/Ausland)"},
            "volumen_kategorie": {"type": "string", "description": "Volumen-Kategorie (bis 5k/10k/ueber 10k)"},
            "bestehende_geschaeftsbeziehung": {"type": "string", "description": "Bestehende Geschaeftsbeziehung (ja/nein, Details)"},
            "sanktionspruefung_ergebnis": {"type": "string", "description": "Ergebnis der Sanktionspruefung"},
            "akv_auskunft_status": {"type": "string", "description": "Status der AKV-Auskunft (erledigt/offen)"},
            "limit_status": {"type": "string", "description": "Status des Limitantrags (erledigt/offen)"},
            "empfehlungen": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Liste der Empfehlungen",
            },
            "besondere_hinweise": {"type": "string", "description": "Besondere Hinweise"},
        },
        "required": ["firmenname", "rechtsform", "land", "geplantes_volumen"],
    },
}


async def handle_tool_call(tool_name: str, tool_input: dict) -> str:
    """Fuehrt einen Tool-Aufruf aus und gibt das Ergebnis zurueck."""
    if tool_name == "generate_neukunden_checklist":
        print("\n  >> Checkliste wird erstellt...")
        result = await generate_neukunden_checklist.handler(tool_input)
        texts = [item["text"] for item in result.get("content", []) if item.get("type") == "text"]
        return "\n".join(texts)
    return f"Unbekanntes Tool: {tool_name}"


async def main():
    # API-Key pruefen
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("\nFEHLER: ANTHROPIC_API_KEY ist nicht gesetzt!")
        print("Bitte .env Datei mit gueltigem Key erstellen.")
        sys.exit(1)

    print(BANNER)
    print("Verbinde mit Claude... Bitte warten.\n")

    client = anthropic.Anthropic(api_key=api_key)
    model = "claude-sonnet-4-6"

    # Gespraechsverlauf
    messages = [
        {
            "role": "user",
            "content": "Ein neuer Kunde soll angelegt werden. Bitte starte den Neukunden-Pruefungsprozess und frage mich Schritt fuer Schritt nach den benoetigten Informationen.",
        }
    ]

    # Hauptschleife
    while True:
        try:
            # API-Aufruf
            response = client.messages.create(
                model=model,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=[CHECKLIST_TOOL],
                messages=messages,
            )
        except anthropic.AuthenticationError:
            print("\nFEHLER: Ungueltiger API-Key!")
            print("Bitte pruefen Sie den Key in der .env Datei.")
            sys.exit(1)
        except Exception as e:
            print(f"\nFEHLER: {e}")
            sys.exit(1)

        # Antwort verarbeiten
        assistant_text = ""
        tool_calls = []

        for block in response.content:
            if block.type == "text":
                assistant_text += block.text
            elif block.type == "tool_use":
                tool_calls.append(block)

        # Assistenten-Nachricht zum Verlauf hinzufuegen
        messages.append({"role": "assistant", "content": response.content})

        # Text ausgeben
        if assistant_text.strip():
            print(f"\nAssistent:\n{assistant_text.strip()}\n")

        # Tool-Aufrufe verarbeiten
        if tool_calls:
            tool_results = []
            for tool_call in tool_calls:
                result_text = await handle_tool_call(tool_call.name, tool_call.input)
                print(f"   -> {result_text}")
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_call.id,
                        "content": result_text,
                    }
                )

            # Tool-Ergebnisse zurueck an Claude
            messages.append({"role": "user", "content": tool_results})
            # Naechste Iteration: Claude verarbeitet Tool-Ergebnisse
            continue

        # Wenn stop_reason "end_turn" -> Benutzer-Input holen
        if response.stop_reason == "end_turn":
            try:
                user_input = input("Sie: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n\nAuf Wiedersehen!")
                break

            if not user_input:
                continue

            if user_input.lower() in ("exit", "quit", "beenden", "q"):
                print("\nVielen Dank! Auf Wiedersehen.")
                break

            messages.append({"role": "user", "content": user_input})


if __name__ == "__main__":
    asyncio.run(main())
