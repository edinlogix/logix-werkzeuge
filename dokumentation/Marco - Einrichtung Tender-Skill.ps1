# Einrichtung fuer Marco: einmal in PowerShell ausfuehren (Rechtsklick -> Mit PowerShell ausfuehren).
# 1) PTV-Schluessel als Umgebungsvariable (gleicher Schluessel wie Edin, Freigabe Edin 22.09.2026)
# 2) Python-Pakete fuer den Skill
# DANACH CLAUDE DESKTOP KOMPLETT BEENDEN (auch das Symbol unten rechts im Infobereich: Rechtsklick -> Beenden)
# und neu starten. Ein neues Fenster reicht NICHT: Ein laufendes Claude kennt die neue Variable nicht, und der
# Fehler taucht erst spaeter bei der Kilometerberechnung auf.

setx PTV_API_KEY "RVVfMWViNGQyNGU5ZDVhNDk2ZmIyNjQ3MzAwZTE4YzMzOWM6YTg3MmQ4YWQtNDdiZS00Zjg5LTlkMWUtZDZmZjViNWFiMGFl" | Out-Null
"PTV_API_KEY gesetzt. Gilt erst, nachdem Claude Desktop komplett beendet und neu gestartet wurde."

# Python: der Microsoft-Store-Platzhalter (...\WindowsApps\python.exe) zaehlt NICHT als Installation.
$pythonOk = $false
$py = Get-Command python -ErrorAction SilentlyContinue
if ($null -ne $py -and $py.Source -notlike "*WindowsApps*") {
  $ver = & python --version 2>&1
  if ("$ver" -like "Python 3*") { $pythonOk = $true; "Python gefunden: $ver ($($py.Source))" }
}
if (-not $pythonOk) {
  "Python fehlt (oder es ist nur der Store-Platzhalter). Bitte Python 3.12 von python.org installieren,"
  "im Installer den Haken 'Add python.exe to PATH' setzen, und dieses Skript danach erneut ausfuehren."
} else {
  python -m pip install --quiet --upgrade openpyxl pdfplumber
  if ($LASTEXITCODE -ne 0) { python -m pip install --quiet --upgrade --user openpyxl pdfplumber }
  if ($LASTEXITCODE -eq 0) { "Python-Pakete installiert: openpyxl, pdfplumber." } else { "Paketinstallation fehlgeschlagen - Meldung oben an Edin schicken." }
}

# Excel: HKCR deckt maschinen- und benutzerbezogene Office-Installationen ab.
if (Test-Path "Registry::HKEY_CLASSES_ROOT\Excel.Application") { "Excel gefunden." }
else { "Hinweis: Excel wurde nicht gefunden. Der Excel-Schreiber des Skills braucht ein installiertes Excel." }

""
"Fertig. Naechster Schritt: Claude Desktop komplett beenden (Infobereich -> Beenden), neu starten und schreiben: Melde mich fuer den Tender-Skill an der LogiX-Datenbank an. Claude oeffnet dann ein eigenes PowerShell-Fenster, in dem du E-Mail und Passwort deines Cockpit-Kontos eintippst. Zugangsdaten nie in den Chat schreiben."
Read-Host "Enter zum Schliessen"
