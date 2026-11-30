#!/usr/bin/env python3
"""
Speditions-Leads: Extrahiert Ladestellen-Leads aus Tour-CSV-Daten.

Dieses Script parst eine Touren-CSV (Semikolon-getrennt, deutsches Zahlenformat),
identifiziert Touren die für Speditionen/Frachtvermittler gefahren wurden,
extrahiert deren Ladestellen als potenzielle Direktkunden-Leads und erstellt
eine priorisierte Excel-Lead-Liste mit 3 Tabellenblättern.

Usage:
    python create_lead_excel.py <csv_path> <output_xlsx> [--speditionen speditionen.txt]

Wenn keine Speditionen-Liste angegeben wird, werden die bekannten LogiX-Speditionen verwendet.
"""

import csv
import sys
import os
from collections import defaultdict

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
    from openpyxl.utils import get_column_letter
except ImportError:
    print("openpyxl nicht installiert. Installiere mit: pip install openpyxl --break-system-packages")
    sys.exit(1)


# ── Defaults ──────────────────────────────────────────────────────────────────

DEFAULT_SPEDITIONEN = {
    "LogiX GmbH",
    "GRUBER LOGISTICS SPA  SOCIETA CON SOCIO UNICO",
    "Logistik Service GmbH",
    "Europfast Int Spedition GmbH",
    "Geis Bischoff Logistics GmbH Naila",
    "Transa Spedition GmbH",
    "DACHSER SE",
    "DSV",
    "DSV Road GmbH",
    "Möhlmann & Teschner Logistik GmbH",
    "Noerpel Baienfurt GmbH",
    "NEUFRA SPEDIZIONI ITALIA SRL",
    "Gebrüder Weiss Gesellschaft mbH",
    "LAZZARINI TRASPORTI INTERNAZIONALI SRL",
    "Schoeller Allibert Services BV",
    "WiegandLogistik GmbH",
    "Spedition Oberhammer",
    "RHENUS LOGISTICS SPA",
    "Heinloth Transport GmbH",
    "Schäflein Spedition GmbH",
    "TISA Speditions AG",
    "DS Spedition GmbH",
    "Contino AS",
    "Aigner Speditions GmbH",
    "Rotom Deutschland Gmbh",
    "Tobruk International GmbH",
    "KARKO Fulfilment GmbH & Co KG",
    "Leopold Schäfer GmbH",
    "Frank GmbH",
}


# ── Helpers ───────────────────────────────────────────────────────────────────

def parse_german_number(val):
    """Wandelt '1.234,56' in float 1234.56 um."""
    if not val or val.strip() == '':
        return 0.0
    val = val.strip().replace(' ', '').replace('.', '').replace(',', '.')
    try:
        return float(val)
    except ValueError:
        return 0.0


def read_csv(csv_path):
    """Liest Tour-CSV mit automatischer Header-Erkennung."""
    encodings = ['utf-8-sig', 'utf-8', 'latin-1', 'cp1252']
    lines = None
    for enc in encodings:
        try:
            with open(csv_path, 'r', encoding=enc) as f:
                lines = f.readlines()
            break
        except UnicodeDecodeError:
            continue

    if not lines:
        raise ValueError(f"Konnte {csv_path} mit keinem Encoding lesen")

    # Junk-Header erkennen: die echte Header-Zeile hat die meisten nicht-leeren Felder.
    # Junk-Zeilen haben oft viele Semikolons aber wenige tatsächliche Werte.
    best_score = 0
    header_idx = 0
    for i, line in enumerate(lines[:5]):  # Nur erste 5 Zeilen prüfen
        fields = [f.strip() for f in line.split(';')]
        non_empty = sum(1 for f in fields if f)
        if non_empty > best_score:
            best_score = non_empty
            header_idx = i

    reader = csv.DictReader(lines[header_idx:], delimiter=';')
    tours = []
    for row in reader:
        # Stornierte Touren überspringen
        storniert = row.get('Storniert', '').strip()
        if storniert and storniert.lower() not in ('', 'nein', 'no', '0', 'false', 'falsch'):
            continue
        tours.append(row)

    return tours


def find_column(row, candidates):
    """Findet die passende Spalte aus einer Liste von Kandidaten-Namen."""
    for c in candidates:
        if c in row:
            return c
        # Case-insensitive Suche
        for key in row.keys():
            if key.strip().lower() == c.lower():
                return key
    return None


def extract_leads(tours, speditionen):
    """Extrahiert Ladestellen-Leads aus Speditions-Touren."""
    # Spalten-Mapping (flexibel)
    sample = tours[0] if tours else {}
    col_kunde = find_column(sample, ['Kunde', 'Customer', 'Auftraggeber'])
    col_lade = find_column(sample, ['Ladestellen', 'Ladestelle', 'Loading'])
    col_umsatz = find_column(sample, ['Umsatz', 'Revenue', 'Erlös'])
    col_aufwand = find_column(sample, ['Aufwand', 'Cost', 'Kosten'])
    col_db = find_column(sample, ['DB', 'Margin', 'Deckungsbeitrag'])
    col_dbp = find_column(sample, ['DB%', 'DB %', 'Margin%'])

    if not col_kunde or not col_lade:
        raise ValueError(f"Konnte Spalten nicht finden. Verfügbar: {list(sample.keys())}")

    # Leads sammeln
    leads = defaultdict(lambda: {
        'count': 0, 'umsatz': 0.0, 'aufwand': 0.0, 'db': 0.0,
        'speditionen': set()
    })

    # Speditionen-Statistik
    sped_stats = defaultdict(lambda: {
        'count': 0, 'umsatz': 0.0, 'aufwand': 0.0, 'db': 0.0,
        'ladestellen': set()
    })

    # Speditionen-Matching: Kundenname enthält oft ", Stadt" — prüfe ob der Name
    # VOR dem Komma zu einer bekannten Spedition passt
    sped_lower = {s.strip().lower(): s.strip() for s in speditionen}
    speditions_tours = 0

    def match_spedition(kunde_raw):
        """Prüft ob ein Kundenname eine bekannte Spedition ist."""
        kunde = kunde_raw.strip().lower()
        # Exakter Match
        if kunde in sped_lower:
            return sped_lower[kunde]
        # Match auf den Teil vor dem Komma (z.B. "LogiX GmbH, 6330 Kufstein" → "LogiX GmbH")
        if ',' in kunde:
            kunde_short = kunde.split(',')[0].strip()
            if kunde_short in sped_lower:
                return sped_lower[kunde_short]
            # Auch umgekehrt: Speditionsname könnte Teilstring des Kunden sein
            for sped_key, sped_val in sped_lower.items():
                if sped_key in kunde_short or kunde_short in sped_key:
                    return sped_val
        else:
            for sped_key, sped_val in sped_lower.items():
                if sped_key in kunde or kunde in sped_key:
                    return sped_val
        return None

    for tour in tours:
        kunde_raw = (tour.get(col_kunde, '') or '').strip()
        sped_name = match_spedition(kunde_raw)

        if not sped_name:
            continue

        speditions_tours += 1

        umsatz = parse_german_number(tour.get(col_umsatz, ''))
        aufwand = parse_german_number(tour.get(col_aufwand, ''))
        db = parse_german_number(tour.get(col_db, ''))

        # Ladestelle extrahieren (erster Eintrag vor Komma)
        ladestellen_raw = (tour.get(col_lade, '') or '').strip()
        if not ladestellen_raw:
            continue
        lead_name = ladestellen_raw.split(',')[0].strip()
        if not lead_name:
            continue

        leads[lead_name]['count'] += 1
        leads[lead_name]['umsatz'] += umsatz
        leads[lead_name]['aufwand'] += aufwand
        leads[lead_name]['db'] += db
        leads[lead_name]['speditionen'].add(sped_name)

        sped_stats[sped_name]['count'] += 1
        sped_stats[sped_name]['umsatz'] += umsatz
        sped_stats[sped_name]['aufwand'] += aufwand
        sped_stats[sped_name]['db'] += db
        sped_stats[sped_name]['ladestellen'].add(lead_name)

    # Priorität zuweisen
    for name, data in leads.items():
        if data['count'] >= 5:
            data['priority'] = 'A'
        elif data['count'] >= 3:
            data['priority'] = 'B'
        elif data['count'] >= 2:
            data['priority'] = 'C'
        else:
            data['priority'] = '-'

        data['db_pct'] = (data['db'] / data['umsatz'] * 100) if data['umsatz'] else 0

    # Speditionen DB%
    for name, data in sped_stats.items():
        data['db_pct'] = (data['db'] / data['umsatz'] * 100) if data['umsatz'] else 0

    return leads, sped_stats, speditions_tours


def create_excel(leads, sped_stats, output_path, speditions_tours, total_tours):
    """Erstellt die 3-Sheet Excel-Datei."""
    wb = Workbook()

    # ── Styles ────────────────────────────────────────────────────────────
    header_font = Font(name='Arial', bold=True, color='FFFFFF', size=10)
    header_fill = PatternFill(start_color='1B3A5C', end_color='1B3A5C', fill_type='solid')
    normal_font = Font(name='Arial', size=10)
    thin_border = Border(
        left=Side(style='thin', color='D0D0D0'),
        right=Side(style='thin', color='D0D0D0'),
        top=Side(style='thin', color='D0D0D0'),
        bottom=Side(style='thin', color='D0D0D0')
    )
    zebra_fill = PatternFill(start_color='F5F5F5', end_color='F5F5F5', fill_type='solid')
    prio_fills = {
        'A': PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid'),  # Grün
        'B': PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid'),  # Gelb
        'C': PatternFill(start_color='FCD5B4', end_color='FCD5B4', fill_type='solid'),  # Orange
    }

    eur_format = '#,##0.00 €'
    pct_format = '0.0%'

    def style_header(ws, headers):
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.border = thin_border

    def style_row(ws, row_num, num_cols, is_zebra=False):
        for col in range(1, num_cols + 1):
            cell = ws.cell(row=row_num, column=col)
            cell.font = normal_font
            cell.border = thin_border
            if is_zebra:
                cell.fill = zebra_fill

    def auto_width(ws, headers):
        for col, h in enumerate(headers, 1):
            max_len = len(str(h))
            for row in range(2, ws.max_row + 1):
                val = ws.cell(row=row, column=col).value
                if val:
                    max_len = max(max_len, len(str(val)))
            ws.column_dimensions[get_column_letter(col)].width = min(max_len + 3, 45)

    # ── Blatt 1: Prioritäts-Leads ─────────────────────────────────────────
    ws1 = wb.active
    ws1.title = "Prioritäts-Leads"
    headers1 = ['Rang', 'Firma', 'Priorität', 'Anzahl Touren', 'Gesamtumsatz',
                 'Ø DB%', 'Via Speditionen', 'Kontakt', 'Notizen']
    style_header(ws1, headers1)

    priority_leads = [(name, data) for name, data in leads.items() if data['priority'] in ('A', 'B', 'C')]
    priority_leads.sort(key=lambda x: x[1]['count'], reverse=True)

    for i, (name, data) in enumerate(priority_leads, 1):
        row = i + 1
        ws1.cell(row=row, column=1, value=i)
        ws1.cell(row=row, column=2, value=name)
        prio_cell = ws1.cell(row=row, column=3, value=data['priority'])
        if data['priority'] in prio_fills:
            prio_cell.fill = prio_fills[data['priority']]
        ws1.cell(row=row, column=4, value=data['count'])
        umsatz_cell = ws1.cell(row=row, column=5, value=data['umsatz'])
        umsatz_cell.number_format = eur_format
        dbp_cell = ws1.cell(row=row, column=6, value=data['db_pct'] / 100)
        dbp_cell.number_format = pct_format
        ws1.cell(row=row, column=7, value=', '.join(sorted(data['speditionen'])))
        ws1.cell(row=row, column=8, value='')
        ws1.cell(row=row, column=9, value='')
        style_row(ws1, row, len(headers1), is_zebra=(i % 2 == 0))

    ws1.freeze_panes = 'A2'
    ws1.auto_filter.ref = ws1.dimensions
    auto_width(ws1, headers1)

    # ── Blatt 2: Alle Ladestellen ─────────────────────────────────────────
    ws2 = wb.create_sheet("Alle Ladestellen")
    headers2 = ['Rang', 'Firma', 'Priorität', 'Anzahl Touren', 'Gesamtumsatz',
                 'Ø DB%', 'Via Speditionen', 'Kontakt', 'Notizen']
    style_header(ws2, headers2)

    all_leads = sorted(leads.items(), key=lambda x: x[1]['count'], reverse=True)

    for i, (name, data) in enumerate(all_leads, 1):
        row = i + 1
        ws2.cell(row=row, column=1, value=i)
        ws2.cell(row=row, column=2, value=name)
        prio_cell = ws2.cell(row=row, column=3, value=data['priority'])
        if data['priority'] in prio_fills:
            prio_cell.fill = prio_fills[data['priority']]
        ws2.cell(row=row, column=4, value=data['count'])
        umsatz_cell = ws2.cell(row=row, column=5, value=data['umsatz'])
        umsatz_cell.number_format = eur_format
        dbp_cell = ws2.cell(row=row, column=6, value=data['db_pct'] / 100)
        dbp_cell.number_format = pct_format
        ws2.cell(row=row, column=7, value=', '.join(sorted(data['speditionen'])))
        ws2.cell(row=row, column=8, value='')
        ws2.cell(row=row, column=9, value='')
        style_row(ws2, row, len(headers2), is_zebra=(i % 2 == 0))

    ws2.freeze_panes = 'A2'
    ws2.auto_filter.ref = ws2.dimensions
    auto_width(ws2, headers2)

    # ── Blatt 3: Speditionen-Übersicht ────────────────────────────────────
    ws3 = wb.create_sheet("Speditionen-Übersicht")
    headers3 = ['Spedition', 'Anzahl Touren', 'Gesamtumsatz', 'Gesamtaufwand',
                 'DB', 'DB%', 'Anz. Ladestellen', 'Top-3 Ladestellen']
    style_header(ws3, headers3)

    sorted_sped = sorted(sped_stats.items(), key=lambda x: x[1]['count'], reverse=True)

    for i, (name, data) in enumerate(sorted_sped, 1):
        row = i + 1
        ws3.cell(row=row, column=1, value=name)
        ws3.cell(row=row, column=2, value=data['count'])
        ws3.cell(row=row, column=3, value=data['umsatz']).number_format = eur_format
        ws3.cell(row=row, column=4, value=data['aufwand']).number_format = eur_format
        ws3.cell(row=row, column=5, value=data['db']).number_format = eur_format
        ws3.cell(row=row, column=6, value=data['db_pct'] / 100).number_format = pct_format
        ws3.cell(row=row, column=7, value=len(data['ladestellen']))
        # Top-3 Ladestellen nach Häufigkeit
        top3 = sorted(
            [(ls, leads[ls]['count']) for ls in data['ladestellen'] if ls in leads],
            key=lambda x: x[1], reverse=True
        )[:3]
        ws3.cell(row=row, column=8, value=', '.join(f"{ls} ({c}x)" for ls, c in top3))
        style_row(ws3, row, len(headers3), is_zebra=(i % 2 == 0))

    ws3.freeze_panes = 'A2'
    ws3.auto_filter.ref = ws3.dimensions
    auto_width(ws3, headers3)

    wb.save(output_path)

    # Zusammenfassung
    a_count = sum(1 for _, d in leads.items() if d['priority'] == 'A')
    b_count = sum(1 for _, d in leads.items() if d['priority'] == 'B')
    c_count = sum(1 for _, d in leads.items() if d['priority'] == 'C')
    print(f"\n{'='*60}")
    print(f"  SPEDITIONS-LEADS ZUSAMMENFASSUNG")
    print(f"{'='*60}")
    print(f"  Touren gesamt:           {total_tours}")
    print(f"  Speditions-Touren:       {speditions_tours} ({speditions_tours/total_tours*100:.1f}%)")
    print(f"  Speditionen erkannt:     {len(sped_stats)}")
    print(f"  Ladestellen extrahiert:  {len(leads)}")
    print(f"  Prioritäts-Leads:        {len(priority_leads)}")
    print(f"    A-Leads (≥5 Touren):   {a_count}")
    print(f"    B-Leads (3-4 Touren):  {b_count}")
    print(f"    C-Leads (2 Touren):    {c_count}")
    print(f"{'='*60}")
    print(f"  Datei gespeichert: {output_path}")
    print(f"{'='*60}\n")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 3:
        print(f"Usage: {sys.argv[0]} <csv_path> <output.xlsx> [--speditionen list.txt]")
        sys.exit(1)

    csv_path = sys.argv[1]
    output_path = sys.argv[2]

    speditionen = DEFAULT_SPEDITIONEN.copy()

    # Optionale Speditionen-Liste aus Datei
    if '--speditionen' in sys.argv:
        idx = sys.argv.index('--speditionen') + 1
        if idx < len(sys.argv):
            with open(sys.argv[idx], 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        speditionen.add(line)

    print(f"Lese CSV: {csv_path}")
    tours = read_csv(csv_path)
    print(f"  {len(tours)} aktive Touren geladen")

    print(f"Suche Touren für {len(speditionen)} bekannte Speditionen...")
    leads, sped_stats, speditions_tours = extract_leads(tours, speditionen)

    create_excel(leads, sped_stats, output_path, speditions_tours, len(tours))


if __name__ == '__main__':
    main()
