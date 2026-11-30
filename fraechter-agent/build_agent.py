# -*- coding: utf-8 -*-
"""
Frächter-Agent · Build-Skript für LogiX GmbH
---------------------------------------------
Liest den Translogica-Export "Auswertung.xlsx" und erzeugt daraus eine
eigenständige Web-App (Fraechter-Agent.html), die per Doppelklick läuft.

Suche: Land -> Land (Dropdown). Optional je Seite eine Region (benannte
Postzone nach 1. PLZ-Ziffer).

Nutzung:
    python build_agent.py
    python build_agent.py "C:\\Pfad\\zur\\Auswertung.xlsx"
"""
import sys, os, re, json, datetime
import openpyxl
from collections import Counter, defaultdict

# ---------------------------------------------------------------------------
# Quelle / Ziel
# ---------------------------------------------------------------------------
DEFAULT_XLSX = os.path.join(os.path.expanduser("~"), "OneDrive - Logix GmbH", "Desktop", "Auswertung.xlsx")
SRC = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_XLSX
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Fraechter-Agent.html")
if not os.path.exists(SRC):
    sys.exit(f"FEHLER: Datei nicht gefunden: {SRC}")
print(f"Lese: {SRC}")

# ---------------------------------------------------------------------------
# Länder-Namen (Anzeige im Dropdown)
# ---------------------------------------------------------------------------
LAND_NAMEN = {
    "A": "Österreich", "D": "Deutschland", "I": "Italien", "CH": "Schweiz",
    "F": "Frankreich", "B": "Belgien", "NL": "Niederlande", "L": "Luxemburg",
    "PL": "Polen", "CZ": "Tschechien", "SK": "Slowakei", "H": "Ungarn",
    "SI": "Slowenien", "HR": "Kroatien", "RO": "Rumänien", "BG": "Bulgarien",
    "ES": "Spanien", "PT": "Portugal", "DK": "Dänemark", "SE": "Schweden",
    "NO": "Norwegen", "FI": "Finnland", "LT": "Litauen", "LV": "Lettland",
    "EE": "Estland", "GB": "Großbritannien", "IE": "Irland", "GR": "Griechenland",
    "RS": "Serbien", "BA": "Bosnien-Herz.", "TR": "Türkei", "UA": "Ukraine",
}

# ---------------------------------------------------------------------------
# Benannte Postzonen (1. PLZ-Ziffer) je Land
# ---------------------------------------------------------------------------
NAMED_ZONES = {
    "A": {"1": "Wien", "2": "NÖ Süd/Ost", "3": "NÖ Nord/Waldviertel",
          "4": "Oberösterreich", "5": "Salzburg", "6": "Tirol/Vorarlberg",
          "7": "Burgenland", "8": "Steiermark", "9": "Kärnten/Osttirol"},
    "D": {"0": "Sachsen/Thüringen (Dresden, Leipzig)", "1": "Berlin/Brandenburg",
          "2": "Hamburg/Nord (Bremen)", "3": "Niedersachsen/Nordhessen (Hannover)",
          "4": "NRW Nord (Dortmund, Münster)", "5": "Köln/Bonn/Aachen",
          "6": "Rhein-Main (Frankfurt)", "7": "Baden-Württemberg (Stuttgart)",
          "8": "Südbayern (München)", "9": "Nordbayern (Nürnberg)"},
    "I": {"0": "Rom/Latium", "1": "Piemont/Ligurien (Turin)",
          "2": "Lombardei (Mailand)", "3": "Nordost/Veneto (Verona, Venedig)",
          "4": "Emilia-Romagna (Bologna)", "5": "Toskana (Florenz)",
          "6": "Mittelitalien (Marken/Abruzzen)", "7": "Apulien (Bari)",
          "8": "Kampanien (Neapel)", "9": "Sizilien/Süditalien"},
    "CH": {"1": "Westschweiz/Genf", "2": "Neuenburg/Jura", "3": "Bern",
           "4": "Basel", "5": "Aargau", "6": "Zentralschweiz (Luzern)",
           "7": "Graubünden (Chur)", "8": "Zürich", "9": "Ostschweiz (St. Gallen)"},
    "B": {"1": "Brüssel", "2": "Antwerpen", "3": "Flämisch-Brabant/Limburg",
          "4": "Lüttich", "5": "Namur", "6": "Charleroi/Hennegau",
          "7": "Mons/Hennegau-West", "8": "Westflandern", "9": "Gent/Ostflandern"},
    "H": {"1": "Budapest"},
}

def zone_label(land, digit):
    z = NAMED_ZONES.get(land, {}).get(digit)
    return z if z else f"PLZ {digit}x"

# ---------------------------------------------------------------------------
# Adress-Parsing
# ---------------------------------------------------------------------------
RE_GEO = re.compile(r"\b([A-Z]{1,3})-(\d{2,6})\s*([^,;]*)")

def parse_stops(text):
    if not text:
        return []
    return [(m.group(1), m.group(2), m.group(3).strip(" ,;-"))
            for m in RE_GEO.finditer(text)]

# ---------------------------------------------------------------------------
# Excel einlesen
# ---------------------------------------------------------------------------
wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
ws = wb["Tabelle1"] if "Tabelle1" in wb.sheetnames else wb.worksheets[0]

records = []
for r in ws.iter_rows(min_row=4, values_only=True):
    if not r[0]:
        continue
    unternehmer = r[4]
    if not unternehmer:
        continue
    stops_l = parse_stops(r[7])
    stops_e = parse_stops(r[9])
    lade = stops_l[0] if stops_l else (None, None, None)
    ent  = stops_e[-1] if stops_e else (None, None, None)

    def num(x):
        return float(x) if isinstance(x, (int, float)) else None
    def dstr(x):
        return x.date().isoformat() if isinstance(x, datetime.datetime) else None

    records.append({
        "auftrag": r[0], "kunde": r[2] or "", "fraechter": str(unternehmer).strip(),
        "datum": dstr(r[6]),
        "von_land": lade[0], "von_plz": lade[1], "von_ort": lade[2] or "",
        "nach_land": ent[0], "nach_plz": ent[1], "nach_ort": ent[2] or "",
        "umsatz": num(r[10]), "aufwand": num(r[11]), "db": num(r[12]), "dbp": num(r[13]),
    })
print(f"Aufträge eingelesen: {len(records)}")

# ---------------------------------------------------------------------------
# Länder + Zonen, die in den Daten tatsächlich vorkommen
# ---------------------------------------------------------------------------
land_count = Counter()
zone_digits = defaultdict(set)        # land -> {erste PLZ-Ziffern}
for rec in records:
    for land, plz in [(rec["von_land"], rec["von_plz"]), (rec["nach_land"], rec["nach_plz"])]:
        if land:
            land_count[land] += 1
            if plz:
                zone_digits[land].add(str(plz)[0])

laender = []
for land in sorted(land_count, key=lambda l: (-land_count[l], l)):
    laender.append({"code": land, "name": LAND_NAMEN.get(land, land)})

zones_by_land = {}
for land, digits in zone_digits.items():
    zones_by_land[land] = [{"d": d, "label": zone_label(land, d)}
                           for d in sorted(digits)]

print(f"Länder: {len(laender)} · Zonen-Definitionen: {sum(len(v) for v in zones_by_land.values())}")

data_json   = json.dumps(records, ensure_ascii=False)
laender_json= json.dumps(laender, ensure_ascii=False)
zones_json  = json.dumps(zones_by_land, ensure_ascii=False)
stamp = os.path.basename(SRC)

# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------
HTML = r"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Frächter-Agent · LogiX</title>
<style>
  :root{--bg:#0f172a;--panel:#1e293b;--panel2:#273449;--line:#334155;--txt:#e2e8f0;
    --muted:#94a3b8;--accent:#38bdf8;--accent2:#0ea5e9;--good:#22c55e;--warn:#f59e0b;--bad:#ef4444;}
  *{box-sizing:border-box}
  body{margin:0;font-family:Segoe UI,system-ui,sans-serif;background:var(--bg);color:var(--txt)}
  header{background:linear-gradient(90deg,#0ea5e9,#1e293b);padding:18px 24px;display:flex;align-items:center;gap:14px;border-bottom:1px solid var(--line)}
  header .logo{font-size:26px}
  header h1{font-size:19px;margin:0;font-weight:700;letter-spacing:.3px}
  header .sub{color:#cbd5e1;font-size:12px;margin-left:auto;text-align:right}
  .wrap{max-width:1100px;margin:0 auto;padding:24px}
  .search{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px}
  .grid{display:grid;grid-template-columns:1fr 1fr auto 1fr 1fr;gap:12px;align-items:end}
  .field label{display:block;font-size:11px;color:var(--muted);margin-bottom:6px;text-transform:uppercase;letter-spacing:.5px}
  select{width:100%;padding:11px 12px;border-radius:9px;border:1px solid var(--line);background:var(--panel2);color:var(--txt);font-size:15px;cursor:pointer}
  select:focus{outline:none;border-color:var(--accent)}
  select:disabled{opacity:.45;cursor:not-allowed}
  .arrow{font-size:24px;color:var(--accent);padding-bottom:8px;text-align:center}
  .row2{display:flex;gap:12px;margin-top:14px;align-items:center}
  button{padding:12px 22px;border:none;border-radius:9px;background:var(--accent2);color:#001018;font-weight:700;font-size:15px;cursor:pointer;white-space:nowrap}
  button:hover{background:var(--accent)}
  button.ghost{background:var(--panel2);color:var(--muted)}
  button.ghost:hover{background:var(--line);color:var(--txt)}
  .route{font-size:15px;font-weight:600;color:#bae6fd;margin-left:auto}
  .results{margin-top:26px}
  .block-title{font-size:14px;font-weight:700;color:var(--accent);margin:26px 0 10px;display:flex;align-items:center;gap:8px}
  .block-title .badge{background:var(--panel2);color:var(--muted);font-size:11px;padding:2px 9px;border-radius:20px;font-weight:600}
  table{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line);border-radius:12px;overflow:hidden}
  th,td{padding:11px 12px;text-align:left;font-size:14px;border-bottom:1px solid var(--line)}
  th{background:var(--panel2);color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.5px;font-weight:600}
  tr:last-child td{border-bottom:none}
  tr:hover td{background:#243144}
  td.num{text-align:right;font-variant-numeric:tabular-nums}
  .frq{font-weight:700;color:var(--accent)}
  .name{font-weight:600}
  .pos{color:var(--good)} .neg{color:var(--bad)} .mid{color:var(--warn)}
  .empty{color:var(--muted);padding:16px;background:var(--panel);border:1px dashed var(--line);border-radius:12px}
  th.sortable{cursor:pointer;user-select:none;white-space:nowrap}
  th.sortable:hover{color:var(--accent)}
  th .arr{color:var(--accent)}
  .toolbar{display:none;margin-top:22px;align-items:center;gap:12px}
  .toolbar input{flex:1;max-width:340px;padding:10px 12px;border-radius:9px;border:1px solid var(--line);background:var(--panel2);color:var(--txt);font-size:14px}
  .toolbar input:focus{outline:none;border-color:var(--accent)}
  .toolbar .info{color:var(--muted);font-size:12px}
  .pill{display:inline-block;font-size:10px;padding:2px 7px;border-radius:20px;margin-left:6px;font-weight:700}
  .pill.top{background:rgba(34,197,94,.15);color:var(--good)}
  .pill.loss{background:rgba(239,68,68,.15);color:var(--bad)}
  footer{color:var(--muted);font-size:11px;text-align:center;padding:20px}
</style>
</head>
<body>
<header>
  <span class="logo">🚚</span>
  <h1>Frächter-Agent &nbsp;<span style="color:#bae6fd;font-weight:400">· LogiX GmbH</span></h1>
  <div class="sub">__COUNT__ Aufträge<br>Quelle: __STAMP__</div>
</header>

<div class="wrap">
  <div class="search">
    <div class="grid">
      <div class="field">
        <label>Von · Land</label>
        <select id="vonLand"></select>
      </div>
      <div class="field">
        <label>Von · Region</label>
        <select id="vonReg" disabled></select>
      </div>
      <div class="arrow">→</div>
      <div class="field">
        <label>Nach · Land</label>
        <select id="nachLand"></select>
      </div>
      <div class="field">
        <label>Nach · Region</label>
        <select id="nachReg" disabled></select>
      </div>
    </div>
    <div class="row2">
      <button onclick="suche()">Frächter finden</button>
      <button class="ghost" onclick="reset()">Zurücksetzen</button>
      <span class="route" id="route"></span>
    </div>
  </div>
  <div class="toolbar" id="toolbar">
    <input id="filter" placeholder="🔍 Frächter nach Name filtern …" oninput="renderResults()">
    <span class="info">Spaltenüberschrift anklicken zum Sortieren</span>
  </div>
  <div class="results" id="results"></div>
</div>

<footer>Frächter-Agent · erzeugt aus Translogica-Auswertung · interne Nutzung LogiX GmbH</footer>

<script>
const DATA   = __DATA__;
const LAENDER= __LAENDER__;
const ZONES  = __ZONES__;
const LANDNAME = {}; LAENDER.forEach(l=>LANDNAME[l.code]=l.name);

// ---- Dropdowns aufbauen -------------------------------------------------
function fillLand(sel){
  sel.innerHTML='<option value="">— beliebig —</option>';
  LAENDER.forEach(l=>{
    const o=document.createElement('option');
    o.value=l.code; o.textContent=`${l.name} (${l.code})`;
    sel.appendChild(o);
  });
}
function fillReg(regSel, land){
  regSel.innerHTML='<option value="">— alle Regionen —</option>';
  const zs=ZONES[land]||[];
  if(!land || zs.length===0){ regSel.disabled=true; return; }
  zs.forEach(z=>{
    const o=document.createElement('option');
    o.value=z.d; o.textContent=`${z.d} · ${z.label}`;
    regSel.appendChild(o);
  });
  regSel.disabled=false;
}
const vonLand=document.getElementById('vonLand'), vonReg=document.getElementById('vonReg');
const nachLand=document.getElementById('nachLand'), nachReg=document.getElementById('nachReg');
fillLand(vonLand); fillLand(nachLand);
vonLand.addEventListener('change',()=>{fillReg(vonReg,vonLand.value);});
nachLand.addEventListener('change',()=>{fillReg(nachReg,nachLand.value);});

// ---- Helfer -------------------------------------------------------------
function fmt(n){ return (n===null||n===undefined)?'–':Math.round(n).toLocaleString('de-AT'); }
function d1(plz){ return plz? String(plz)[0]:''; }

function seiteOk(rec, side, land, reg){
  const rl = side==='von'? rec.von_land : rec.nach_land;
  const rp = side==='von'? rec.von_plz  : rec.nach_plz;
  const landOk = !land || rl===land;
  const regOk  = !reg  || (rp && d1(rp)===reg);
  return {landOk, regOk};
}

function aggregate(rows){
  const map={};
  rows.forEach(r=>{
    const k=r.fraechter;
    if(!map[k]) map[k]={fraechter:k,n:0,aufwand:[],db:[],dbp:[],last:null};
    const g=map[k]; g.n++;
    if(r.aufwand!==null) g.aufwand.push(r.aufwand);
    if(r.db!==null) g.db.push(r.db);
    if(r.dbp!==null) g.dbp.push(r.dbp);
    if(r.datum && (!g.last||r.datum>g.last)) g.last=r.datum;
  });
  const avg=a=>a.length? a.reduce((x,y)=>x+y,0)/a.length : null;
  return Object.values(map).map(g=>({
    fraechter:g.fraechter,n:g.n,aufwand:avg(g.aufwand),db:avg(g.db),dbp:avg(g.dbp),last:g.last
  })).sort((a,b)=> b.n-a.n || (b.db||-1e9)-(a.db||-1e9));
}

// ---- Sortierung + Filter -----------------------------------------------
let SORT={key:'n', dir:-1};   // dir: -1 absteigend, 1 aufsteigend
function setSort(key){
  if(SORT.key===key) SORT.dir*=-1;
  else { SORT.key=key; SORT.dir=(key==='fraechter')?1:-1; }
  renderResults();
}
function sortList(list){
  const {key,dir}=SORT;
  return [...list].sort((a,b)=>{
    let x=a[key], y=b[key];
    if(key==='fraechter'||key==='last'){ x=x||''; y=y||''; return (x<y?-1:x>y?1:0)*dir; }
    if(x===null||x===undefined) return 1;      // leere Werte immer ans Ende
    if(y===null||y===undefined) return -1;
    return (x-y)*dir;
  });
}
function filterList(list){
  const q=(document.getElementById('filter').value||'').toLowerCase().trim();
  return q? list.filter(g=>g.fraechter.toLowerCase().includes(q)) : list;
}
function th(label,key,cls){
  const active=SORT.key===key;
  const arr=active? `<span class="arr">${SORT.dir<0?'▼':'▲'}</span>` : '';
  return `<th class="${cls||''} sortable" onclick="setSort('${key}')">${label} ${arr}</th>`;
}

function renderTable(raw){
  if(!raw.length) return '<div class="empty">Keine passenden Frächter in der Historie gefunden.</div>';
  const maxN=Math.max(...raw.map(x=>x.n));      // für "erfahren" über den ganzen Block
  const list=sortList(filterList(raw));
  if(!list.length) return '<div class="empty">Kein Frächter passt zum Filter.</div>';
  let h='<table><thead><tr>'
    +th('Frächter','fraechter')
    +th('Fahrten','n','num')
    +th('Ø Kosten','aufwand','num')
    +th('Ø Marge (DB)','db','num')
    +th('Ø DB %','dbp','num')
    +th('Letzter Einsatz','last','num')
    +'</tr></thead><tbody>';
  list.forEach(g=>{
    let pills='';
    if(g.n===maxN && g.n>=3) pills+='<span class="pill top">erfahren</span>';
    if(g.db!==null && g.db>=150) pills+='<span class="pill top">Top-Marge</span>';
    if(g.db!==null && g.db<0)  pills+='<span class="pill loss">Verlust</span>';
    const c=g.db===null?'':(g.db<0?'neg':(g.db>=100?'pos':'mid'));
    h+=`<tr><td><span class="name">${g.fraechter}</span>${pills}</td>
      <td class="num frq">${g.n}×</td>
      <td class="num">${fmt(g.aufwand)} €</td>
      <td class="num ${c}">${fmt(g.db)} €</td>
      <td class="num ${c}">${g.dbp===null?'–':g.dbp.toFixed(1)+' %'}</td>
      <td class="num">${g.last? g.last.split('-').reverse().join('.'):'–'}</td></tr>`;
  });
  return h+'</tbody></table>';
}

function routeText(){
  const vl=vonLand.value, nl=nachLand.value;
  const vr=vonReg.value, nr=nachReg.value;
  const part=(land,reg,sel)=>{
    if(!land) return 'beliebig';
    let t=LANDNAME[land]||land;
    if(reg){ const z=(ZONES[land]||[]).find(x=>x.d===reg); if(z) t+=' · '+z.label; }
    return t;
  };
  return part(vl,vr)+'  →  '+part(nl,nr);
}

let BLOCKS=[];
function suche(){
  const vl=vonLand.value, nl=nachLand.value, vr=vonReg.value, nr=nachReg.value;
  document.getElementById('route').textContent = routeText();

  const exact=[], broader=[];
  DATA.forEach(r=>{
    const v=seiteOk(r,'von',vl,vr), n=seiteOk(r,'nach',nl,nr);
    if(!(v.landOk && n.landOk)) return;
    if(v.regOk && n.regOk) exact.push(r); else broader.push(r);
  });

  const badge=(rows,agg,extra)=>`<span class="badge">${agg.length} Frächter · ${rows.length} ${extra||'Fahrten'}</span>`;
  BLOCKS=[];
  if(vr||nr){
    const aEx=aggregate(exact), aBr=aggregate(broader);
    BLOCKS.push({title:`🎯 Exakte Region-Treffer ${badge(exact,aEx)}`, rows:aEx});
    BLOCKS.push({title:`🌍 Ergänzung — gleiches Land (andere Region) ${badge(broader,aBr,'weitere Fahrten')}`, rows:aBr});
  }else{
    const all=exact.concat(broader), aAll=aggregate(all);
    const titel=(vl||nl)?'Land → Land':'Alle Frächter (gesamte Historie)';
    BLOCKS.push({title:`🌍 ${titel} ${badge(all,aAll)}`, rows:aAll});
  }
  renderResults();
}

function renderResults(){
  let html='';
  BLOCKS.forEach(b=>{ html+=`<div class="block-title">${b.title}</div>`+renderTable(b.rows); });
  document.getElementById('results').innerHTML=html;
  document.getElementById('toolbar').style.display = BLOCKS.length? 'flex':'none';
}

function reset(){
  vonLand.value=''; nachLand.value='';
  fillReg(vonReg,''); fillReg(nachReg,'');
  document.getElementById('filter').value='';
  SORT={key:'n', dir:-1};
  suche();
}

suche();
</script>
</body>
</html>
"""

HTML = (HTML
    .replace("__DATA__", data_json)
    .replace("__LAENDER__", laender_json)
    .replace("__ZONES__", zones_json)
    .replace("__COUNT__", str(len(records)))
    .replace("__STAMP__", stamp))

with open(OUT, "w", encoding="utf-8") as f:
    f.write(HTML)
print(f"Fertig! Web-App erstellt: {OUT}")
print("-> Datei per Doppelklick im Browser öffnen.")
