import os
from datetime import datetime
from typing import Any

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

def _set_cell_shading(cell, color_hex: str):
    """Setzt die Hintergrundfarbe einer Tabellenzelle."""
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), color_hex)
    shading.set(qn("w:val"), "clear")
    cell._tc.get_or_add_tcPr().append(shading)


def _add_styled_table(doc, headers: list[str], rows: list[list[str]], header_color: str = "2E4057"):
    """Erstellt eine formatierte Tabelle."""
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    # Header
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
                run.font.size = Pt(10)
        _set_cell_shading(cell, header_color)

    # Datenzeilen
    for row_data in rows:
        row = table.add_row()
        for i, value in enumerate(row_data):
            cell = row.cells[i]
            cell.text = str(value)
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

    return table


async def generate_neukunden_checklist(args: dict[str, Any]) -> dict[str, Any]:
    """Generiert die Neukunden-Checkliste als .docx Datei."""
    try:
        doc = Document()

        # Seitenraender setzen
        for section in doc.sections:
            section.top_margin = Cm(2)
            section.bottom_margin = Cm(2)
            section.left_margin = Cm(2.5)
            section.right_margin = Cm(2.5)

        # --- Kopfbereich ---
        header_para = doc.add_paragraph()
        header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = header_para.add_run("LOGIX GmbH")
        run.bold = True
        run.font.size = Pt(20)
        run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)

        sub_header = doc.add_paragraph()
        sub_header.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = sub_header.add_run("Neukunden-Pruefung & Onboarding Checkliste")
        run.bold = True
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)

        # Datum
        date_para = doc.add_paragraph()
        date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = date_para.add_run(f"Erstellt am: {datetime.now().strftime('%d.%m.%Y')}")
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

        doc.add_paragraph()  # Abstand

        # --- 1. Kundenstammdaten ---
        h = doc.add_heading("1. Kundenstammdaten", level=2)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)

        stammdaten = [
            ["Firmenname", args.get("firmenname", "")],
            ["Rechtsform", args.get("rechtsform", "")],
            ["Strasse", args.get("strasse", "")],
            ["PLZ / Ort", f"{args.get('plz', '')} {args.get('ort', '')}"],
            ["Land", args.get("land", "")],
            ["UID-Nummer", args.get("uid_nummer", "")],
            ["Ansprechpartner", args.get("ansprechpartner", "")],
            ["E-Mail", args.get("kontakt_email", "")],
            ["Telefon", args.get("kontakt_telefon", "")],
            ["Geplantes Volumen", args.get("geplantes_volumen", "")],
            ["Zahlungsbedingungen", args.get("zahlungsbedingungen", "")],
            ["Bestehende Geschaeftsbeziehung", args.get("bestehende_geschaeftsbeziehung", "")],
        ]

        _add_styled_table(doc, ["Feld", "Angabe"], stammdaten)
        doc.add_paragraph()

        # --- 2. Risikobewertung ---
        h = doc.add_heading("2. Risikobewertung", level=2)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)

        sitzland = args.get("sitzland_kategorie", "")
        volumen = args.get("volumen_kategorie", "")
        sanktion = args.get("sanktionspruefung_ergebnis", "")

        risiko_daten = [
            ["Sitzland-Kategorie", sitzland],
            ["Volumen-Kategorie", volumen],
            ["Sanktionspruefung", sanktion],
        ]

        _add_styled_table(doc, ["Pruefpunkt", "Ergebnis"], risiko_daten, "8B4513")
        doc.add_paragraph()

        # Sitzland-Hinweis
        if "deutschland" in sitzland.lower() or "de" in sitzland.lower():
            hinweis = doc.add_paragraph()
            run = hinweis.add_run(
                "HINWEIS DE-Kunde: Nichtzahlungstatbestand fuer Inlandskunden "
                "(A Par. 3 Nr. 2.1) gilt. Protracted Default fuer Auslandskunden "
                "(A Par. 3 Nr. 2.2) findet KEINE Anwendung."
            )
            run.bold = True
            run.font.color.rgb = RGBColor(0xCC, 0x00, 0x00)
            run.font.size = Pt(10)

        # --- 3. Pruefschritte ---
        h = doc.add_heading("3. Pruefschritte", level=2)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)

        akv = args.get("akv_auskunft_status", "offen")
        limit = args.get("limit_status", "offen")

        pruefschritte = [
            ["AKV-Auskunft eingeholt (Pflicht!)", akv, "Keine Negativmerkmale erforderlich"],
            ["Limitantrag bei R+V gestellt", limit, "Portal: www.kredit.ruv.at"],
            ["Sanktionspruefung durchgefuehrt", sanktion if sanktion else "offen", "EU- und US-Sanktionen pruefen"],
            ["Kreditlimit ausreichend?", "offen", f"Geplantes Volumen: {args.get('geplantes_volumen', 'k.A.')}"],
            ["Zahlungsbedingungen festgelegt", "erledigt" if args.get("zahlungsbedingungen") else "offen", args.get("zahlungsbedingungen", "")],
            ["Erste Lieferung freigegeben?", "offen", "Erst nach Limitbestaetigung!"],
        ]

        _add_styled_table(
            doc,
            ["Pruefschritt", "Status", "Bemerkung"],
            pruefschritte,
            "2E7D32",
        )
        doc.add_paragraph()

        # --- 4. Empfehlungen ---
        h = doc.add_heading("4. Empfehlungen", level=2)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)

        empfehlungen = args.get("empfehlungen", [])
        if empfehlungen:
            for emp in empfehlungen:
                p = doc.add_paragraph(style="List Bullet")
                p.text = str(emp)
        else:
            doc.add_paragraph("Keine besonderen Empfehlungen.")

        # --- 5. Besondere Hinweise ---
        besondere = args.get("besondere_hinweise", "")
        if besondere:
            h = doc.add_heading("5. Besondere Hinweise", level=2)
            for run in h.runs:
                run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)
            doc.add_paragraph(besondere)

        # --- 6. Versicherungs-Kurzinfo ---
        h = doc.add_heading("6. Versicherungsdaten (Kurzuebersicht)", level=2)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)

        versicherung = [
            ["Polizzen-Nr.", "808 91 225122750"],
            ["Produkt", "R+V-ProfiPolizze WKV A plus"],
            ["Selbstbeteiligung Ausfall", "10 %, mind. 500 EUR"],
            ["Selbstbeteiligung Rechtsverfolgung", "20 %"],
            ["Hoechstentschaedigung Rechtsverfolgung", "50.000 EUR/Kunde/Jahr"],
            ["Bagatellgrenze", "3.000 EUR / 2 Monate"],
        ]

        _add_styled_table(doc, ["Punkt", "Details"], versicherung, "1565C0")
        doc.add_paragraph()

        # --- 7. Kontakte ---
        h = doc.add_heading("7. Kontakte fuer Rueckfragen", level=2)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)

        kontakte = [
            ["R+V Abt. Kredit", "+43 1 810 5333 258 / Kredit@ruv.at"],
            ["EFM Versicherungsmakler", "+43 316 720003"],
            ["R+V Kreditportal", "www.kredit.ruv.at"],
        ]

        _add_styled_table(doc, ["Ansprechpartner", "Kontakt"], kontakte, "555555")
        doc.add_paragraph()

        # --- 8. Laufende Pflichten ---
        h = doc.add_heading("8. Laufende Pflichten nach Onboarding", level=2)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)

        pflichten = [
            "Zahlungseingaenge ueberwachen - Offene-Posten-Liste fuehren",
            "Forderungen ueber 3.000 EUR: Zahlung innerhalb 2 Monaten nach Faelligkeit sicherstellen",
            "Limitueberwachung im R+V-Kreditportal regelmaessig pruefen",
            "Bei Zahlungsstoerung: SOFORT Schadenmeldung an R+V (+43 1 810 5333 258)",
            "Schadenmeldung unverzueglich, Massnahmen mit R+V abstimmen",
        ]

        for pflicht in pflichten:
            p = doc.add_paragraph(style="List Bullet")
            p.text = pflicht

        doc.add_paragraph()

        # --- Freigabe ---
        doc.add_paragraph()
        h = doc.add_heading("Freigabe", level=2)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x2E, 0x40, 0x57)

        freigabe_table = doc.add_table(rows=3, cols=2)
        freigabe_table.style = "Table Grid"
        freigabe_table.alignment = WD_TABLE_ALIGNMENT.CENTER

        labels = ["Geprueft von:", "Datum:", "Unterschrift:"]
        for i, label in enumerate(labels):
            freigabe_table.rows[i].cells[0].text = label
            for paragraph in freigabe_table.rows[i].cells[0].paragraphs:
                for run in paragraph.runs:
                    run.bold = True
                    run.font.size = Pt(10)
            # Leeres Feld fuer Eintrag
            freigabe_table.rows[i].cells[1].text = ""

        # Datei speichern
        safe_name = "".join(c if c.isalnum() or c in (" ", "-", "_") else "_" for c in args.get("firmenname", "Neukunde"))
        safe_name = safe_name.strip().replace(" ", "_")

        output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")
        os.makedirs(output_dir, exist_ok=True)
        filepath = os.path.join(output_dir, f"{safe_name}_Neukunden_Checkliste.docx")

        doc.save(filepath)

        return {
            "content": [
                {
                    "type": "text",
                    "text": (
                        f"Neukunden-Checkliste erfolgreich erstellt!\n"
                        f"Datei: {filepath}\n"
                        f"Kunde: {args.get('firmenname', 'k.A.')} ({args.get('rechtsform', '')})\n"
                        f"Sitzland: {args.get('land', 'k.A.')} | Volumen: {args.get('geplantes_volumen', 'k.A.')}"
                    ),
                }
            ]
        }

    except Exception as e:
        return {
            "content": [{"type": "text", "text": f"Fehler beim Erstellen der Checkliste: {str(e)}"}],
            "is_error": True,
        }
