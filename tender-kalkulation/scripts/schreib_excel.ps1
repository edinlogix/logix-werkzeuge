# Angebotsdatei aus dem Original schreiben (Excel-COM). KEIN NumberFormat setzen (siehe references/excel_abgabedatei.md).
# Aufruf: powershell -File schreib_excel.ps1 -Quelle "<Original.xlsx>" -Ziel "<Angebot.xlsx>" -Blatt "<Blatt>" -Daten "<zellen.json>"
# zellen.json: [{"z": 7, "s": 17, "w": 1640}, {"z": 7, "s": 18, "w": "Mindestpreis / min. charge"}, ...]
param(
  [Parameter(Mandatory=$true)][string]$Quelle,
  [Parameter(Mandatory=$true)][string]$Ziel,
  [Parameter(Mandatory=$true)][string]$Blatt,
  [Parameter(Mandatory=$true)][string]$Daten
)
$zellen = Get-Content $Daten -Raw -Encoding UTF8 | ConvertFrom-Json
if (Test-Path $Ziel) { Remove-Item $Ziel -Force }
Copy-Item $Quelle $Ziel
$xl = New-Object -ComObject Excel.Application
$xl.Visible = $false
$xl.DisplayAlerts = $false
try {
  $wb = $xl.Workbooks.Open((Resolve-Path $Ziel).Path)
  $ws = $wb.Worksheets.Item($Blatt)
  $geschuetzt = $ws.ProtectContents
  if ($geschuetzt) { $ws.Unprotect() }
  $n = 0
  foreach ($d in $zellen) {
    $c = $ws.Cells([int]$d.z, [int]$d.s)
    if ($null -eq $d.w -or "$($d.w)" -eq "") { $c.Value2 = $null }
    elseif ($d.w -is [string]) { $c.Value2 = [string]$d.w }
    else { $c.Value2 = [double]$d.w }
    $n++
  }
  if ($geschuetzt) { $ws.Protect() }
  $proben = $zellen | Where-Object { -not ($_.w -is [string]) -and $null -ne $_.w } | Select-Object -First 3
  foreach ($e in $proben) {
    $c = $ws.Cells([int]$e.z, [int]$e.s)
    "Probe Z$($e.z)/S$($e.s): Wert=$($c.Value2) Anzeige='$($c.Text)' Format='$($c.NumberFormat)'"
  }
  $wb.Save()
  $wb.Close($false)
  "geschrieben: $n Zellen | Blattschutz war aktiv: $geschuetzt | Datei: $Ziel"
  if ($geschuetzt) { "WICHTIG: jetzt  python blattschutz_zurueck.py <Original> <Angebot>  ausfuehren" }
}
finally {
  $xl.Quit()
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($xl) | Out-Null
  [GC]::Collect()
}
