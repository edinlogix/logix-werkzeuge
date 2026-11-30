export function kalkuliereLane(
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
  return {
    satz_eur_km: Math.round(satz * 1000) / 1000,
    datenbasis,
    einkauf_eur: Math.round(einkauf * 100) / 100,
    angebot_eur: angebot,
  };
}
