"""
Neukunden-Pruefung Web-App fuer die Logix GmbH
Flask-Server mit Claude API Integration
"""

import os
import json
from datetime import datetime

from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, send_file
import anthropic

from tools.checklist_docx import generate_neukunden_checklist
from prompts.system_prompt import SYSTEM_PROMPT

load_dotenv()

app = Flask(__name__)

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
            "land": {"type": "string", "description": "Land"},
            "uid_nummer": {"type": "string", "description": "UID-Nummer"},
            "ansprechpartner": {"type": "string", "description": "Name des Ansprechpartners"},
            "kontakt_email": {"type": "string", "description": "E-Mail-Adresse"},
            "kontakt_telefon": {"type": "string", "description": "Telefonnummer"},
            "geplantes_volumen": {"type": "string", "description": "Geplantes Auftragsvolumen"},
            "zahlungsbedingungen": {"type": "string", "description": "Zahlungsbedingungen"},
            "sitzland_kategorie": {"type": "string", "description": "Sitzland-Kategorie"},
            "volumen_kategorie": {"type": "string", "description": "Volumen-Kategorie"},
            "bestehende_geschaeftsbeziehung": {"type": "string", "description": "Bestehende Geschaeftsbeziehung"},
            "sanktionspruefung_ergebnis": {"type": "string", "description": "Sanktionspruefung Ergebnis"},
            "akv_auskunft_status": {"type": "string", "description": "AKV-Auskunft Status"},
            "limit_status": {"type": "string", "description": "Limitantrag Status"},
            "empfehlungen": {"type": "array", "items": {"type": "string"}, "description": "Empfehlungen"},
            "besondere_hinweise": {"type": "string", "description": "Besondere Hinweise"},
        },
        "required": ["firmenname", "rechtsform", "land", "geplantes_volumen"],
    },
}

conversations = {}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message", "")
    session_id = data.get("session_id", "default")

    if session_id not in conversations:
        conversations[session_id] = []

    conversations[session_id].append({"role": "user", "content": user_message})

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return jsonify({"error": "API-Key nicht konfiguriert"}), 500

    client = anthropic.Anthropic(api_key=api_key)

    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=[CHECKLIST_TOOL],
            messages=conversations[session_id],
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    conversations[session_id].append({"role": "assistant", "content": response.content})

    assistant_text = ""
    tool_results = []
    generated_file = None

    for block in response.content:
        if block.type == "text":
            assistant_text += block.text
        elif block.type == "tool_use":
            import asyncio
            result_text = asyncio.run(handle_tool(block.name, block.input))
            if "erfolgreich" in result_text:
                generated_file = extract_filepath(result_text)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result_text,
            })

    if tool_results:
        conversations[session_id].append({"role": "user", "content": tool_results})
        try:
            follow_up = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=[CHECKLIST_TOOL],
                messages=conversations[session_id],
            )
            conversations[session_id].append({"role": "assistant", "content": follow_up.content})
            for block in follow_up.content:
                if block.type == "text":
                    assistant_text += "\n\n" + block.text
        except Exception:
            pass

    return jsonify({
        "response": assistant_text,
        "generated_file": generated_file,
        "stop_reason": response.stop_reason,
    })


@app.route("/api/start", methods=["POST"])
def start_session():
    data = request.json
    session_id = data.get("session_id", "default")
    conversations[session_id] = []

    initial_message = (
        "Ein neuer Kunde soll angelegt werden. "
        "Bitte starte den Neukunden-Pruefungsprozess und frage mich "
        "Schritt fuer Schritt nach den benoetigten Informationen."
    )
    conversations[session_id].append({"role": "user", "content": initial_message})

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    client = anthropic.Anthropic(api_key=api_key)

    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=[CHECKLIST_TOOL],
            messages=conversations[session_id],
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    conversations[session_id].append({"role": "assistant", "content": response.content})

    text = ""
    for block in response.content:
        if block.type == "text":
            text += block.text

    return jsonify({"response": text})


@app.route("/api/download/<path:filename>")
def download_file(filename):
    filepath = os.path.join(os.path.dirname(__file__), "output", filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)
    return jsonify({"error": "Datei nicht gefunden"}), 404


async def handle_tool(tool_name, tool_input):
    if tool_name == "generate_neukunden_checklist":
        result = await generate_neukunden_checklist(tool_input)
        texts = [item["text"] for item in result.get("content", []) if item.get("type") == "text"]
        return "\n".join(texts)
    return f"Unbekanntes Tool: {tool_name}"


def extract_filepath(text):
    for line in text.split("\n"):
        if "Datei:" in line:
            path = line.split("Datei:")[1].strip()
            return os.path.basename(path)
    return None


if __name__ == "__main__":
    print("\n  Logix GmbH - Neukunden-Pruefung Agent")
    print("  Web-App laeuft auf: http://localhost:5000\n")
    app.run(debug=False, port=5000)
