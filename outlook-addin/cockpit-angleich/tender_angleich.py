# Tender-Modul an den Preisrechner angleichen (Edin 30.10.2026): ersetzt nur exakt gefundene Stellen,
# bricht ab, wenn eine Stelle nicht genau einmal vorkommt.
import sys

def ersetzen(pfad, paare):
    with open(pfad, encoding="utf-8", newline="") as f:
        text = f.read()
    for alt, neu in paare:
        n = text.count(alt)
        if n != 1:
            sys.exit(f"ABBRUCH {pfad}: Stelle {n}x gefunden: {alt[:60]!r}")
        text = text.replace(alt, neu)
    with open(pfad, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"ok {pfad}: {len(paare)} Stellen")

STORE = "src/lib/tender-store.ts"
NEU = "src/routes/_app/tender.neu.tsx"

store_alt_import = 'import { TENDER_FALLBACK_EINKAUF_EUR_KM } from "@/lib/tender-calc";\n'
store_neu_import = '''import {
  TENDER_FALLBACK_EINKAUF_EUR_KM,
  FR_INLAND_MIN_EINKAUF_EUR_KM,
  KUEHL_AUFSCHLAG,
  istFrInland,
  istKuehl,
  tagespauschale,
} from "@/lib/tender-calc";
'''

store_alt_calc = '''export function kalkuliereLane(
  lane: { von_land: string | null; nach_land: string | null; km: number | null },
  relationen: TenderRelation[],
  zielDbPct: number,
) {
  const rel = relationFor(relationen, lane.von_land, lane.nach_land);
  const datenbasis = datenbasisOf(rel);
  const satz =
    datenbasis === "fallback"
      ? TENDER_FALLBACK_EINKAUF_EUR_KM
      : Number(rel!.einkauf_eur_km);
  const km = Number(lane.km ?? 0) || 0;
  const einkauf = km * satz;
  const ziel = Math.min(Math.max(zielDbPct, 0), 95);
  const roh = einkauf / (1 - ziel / 100);
  const angebot = Number.isFinite(roh) ? Math.ceil(roh / 10) * 10 : 0;
'''
store_neu_calc = '''export function kalkuliereLane(
  lane: { von_land: string | null; nach_land: string | null; km: number | null; equipment?: string | null },
  relationen: TenderRelation[],
  zielDbPct: number,
) {
  const rel = relationFor(relationen, lane.von_land, lane.nach_land);
  const datenbasis = datenbasisOf(rel);
  let satz =
    datenbasis === "fallback"
      ? TENDER_FALLBACK_EINKAUF_EUR_KM
      : Number(rel!.einkauf_eur_km);
  // Hausregeln wie im Preisrechner (tender-calc.ts): Frankreich-Inland, Kühlauflieger, Tagespauschale
  if (istFrInland(lane.von_land, lane.nach_land)) satz = Math.max(satz, FR_INLAND_MIN_EINKAUF_EUR_KM);
  if (istKuehl(lane.equipment)) satz *= KUEHL_AUFSCHLAG;
  const km = Number(lane.km ?? 0) || 0;
  const einkauf = km * satz;
  const ziel = Math.min(Math.max(zielDbPct, 0), 95);
  const roh = einkauf / (1 - ziel / 100);
  const preisKm = Number.isFinite(roh) ? Math.ceil(roh / 10) * 10 : 0;
  const angebot = Math.max(preisKm, tagespauschale(km));
'''

neu_alt_import = 'import { useBreadcrumb } from "@/lib/breadcrumb";\n'
neu_neu_import = 'import { useBreadcrumb } from "@/lib/breadcrumb";\nimport { tagespauschale } from "@/lib/tender-calc";\n'

neu_alt_zelle = '{kmFehlt || landFehlt ? "–" : eur(k.angebot_eur)}\n'
neu_neu_zelle = '''{kmFehlt || landFehlt ? "–" : eur(k.angebot_eur)}
                        {!kmFehlt && !landFehlt && k.angebot_eur === tagespauschale(Number(l.km)) && (
                          <span
                            className="ml-1 text-xs text-muted-foreground"
                            title="Tagespauschale: bis 150 km 1.000 €, sonst 1.250 € je Sendung"
                          >
                            Pauschale
                          </span>
                        )}
'''

neu_alt_fuss = "Ziel-DB), aufgerundet auf 10 €.\n"
neu_neu_fuss = ("Ziel-DB), aufgerundet auf 10 €. Nie unter der Tagespauschale (bis 150 km 1.000 €,\n"
                "            sonst 1.250 € je Sendung); Frankreich-Inland mindestens 1,70 €/km Einkauf.\n")

ersetzen(STORE, [(store_alt_import, store_neu_import), (store_alt_calc, store_neu_calc)])
ersetzen(NEU, [(neu_alt_import, neu_neu_import), (neu_alt_zelle, neu_neu_zelle), (neu_alt_fuss, neu_neu_fuss)])
