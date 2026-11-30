// Reine Kalkulationslogik für den Tender-Rechner — ohne Supabase-Import,
// damit sie in der App und im MCP-Tool gleich verwendet werden kann.
// Gleiche Regeln wie im Outlook-Add-in (logix.f_outlook_preis), Stand 30.10.2026.

import { eur, num } from "@/lib/format";

export const TENDER_FALLBACK_EINKAUF_EUR_KM = 1.76;
export const TENDER_MIN_TOUREN = 5;
export const TENDER_ZIEL_DB_PCT = 10;

// Hausregeln (Edin 03.09. und 10.09.2026): kein Angebot unter der Tagespauschale je Sendung,
// Frankreich-Inland Einkauf mindestens 1,70 €/km, Kühlauflieger Einkauf + 25 %.
export const TAGESPAUSCHALE_KURZ_BIS_KM = 150;
export const TAGESPAUSCHALE_KURZ_EUR = 1000;
export const TAGESPAUSCHALE_EUR = 1250;
export const FR_INLAND_MIN_EINKAUF_EUR_KM = 1.7;
export const KUEHL_AUFSCHLAG = 1.25;

/** Untergrenze je Sendung; ohne km (z. B. Shuttle mit Tagespreis) keine. */
export function tagespauschale(km: number): number {
  if (!(km > 0)) return 0;
  return km <= TAGESPAUSCHALE_KURZ_BIS_KM ? TAGESPAUSCHALE_KURZ_EUR : TAGESPAUSCHALE_EUR;
}

const istFrankreich = (land: string | null | undefined) =>
  ["F", "FR", "FRANCE", "FRANKREICH"].includes(String(land ?? "").trim().toUpperCase());

export function istFrInland(von: string | null | undefined, nach: string | null | undefined): boolean {
  return istFrankreich(von) && istFrankreich(nach);
}

/** Equipment-Angabe aus Tendern (Reefer, Frigo, Kühl …) */
export function istKuehl(equipment: string | null | undefined): boolean {
  return /^(reefer|frigo|kühl)/i.test(String(equipment ?? "").trim());
}

export type TenderRelationLike = {
  lade_land: string | null;
  entlade_land: string | null;
  touren: number | null;
  km_schnitt: number | null;
  verkauf_eur_km: number | null;
  einkauf_eur_km: number | null;
  verkauf_eur_km_median: number | null;
  db_quote: number | null;
  umsatz_je_tour: number | null;
  letzte_tour: string | null;
  fraechter_anzahl: number | null;
};

export type TenderInfo = {
  text: string;
  tone: "neutral" | "positive";
};

export type TenderOptionen = {
  /** Kühlauflieger: Einkauf + 25 % */
  kuehl?: boolean;
  /** Länder, falls es keine Historie gibt (sonst aus der Relation) */
  ladeLand?: string | null;
  entladeLand?: string | null;
};

export type TenderKalkulation = {
  km: number;
  ziel_db_pct: number;
  einkauf_eur_km: number;
  einkauf_geschaetzt: number;
  angebotspreis: number;
  angebotspreis_eur_km: number;
  db_eur: number;
  db_pct: number;
  duenne_datenlage: boolean;
  kuehl: boolean;
  /** Angebot ohne Tagespauschale (reine km-Rechnung) */
  preis_km_rechnung: number;
  untergrenze_eur: number;
  untergrenze_aktiv: boolean;
  warnungen: string[];
  infos: TenderInfo[];
};

export function calcTender(
  rel: TenderRelationLike | null | undefined,
  kmInput: number | null | undefined,
  zielDbPct: number,
  optionen: TenderOptionen = {},
): TenderKalkulation {
  const km = Number(kmInput ?? rel?.km_schnitt ?? 0) || 0;
  const touren = Number(rel?.touren ?? 0);
  const duenn = !rel || touren < TENDER_MIN_TOUREN || rel.einkauf_eur_km == null;
  const ladeLand = optionen.ladeLand ?? rel?.lade_land ?? null;
  const entladeLand = optionen.entladeLand ?? rel?.entlade_land ?? null;
  const kuehl = optionen.kuehl === true;

  const warnungen: string[] = [];
  const infos: TenderInfo[] = [];
  if (duenn) warnungen.push("Dünne Datenlage — Gesamtdurchschnitt verwendet");

  let einkaufKm = duenn ? TENDER_FALLBACK_EINKAUF_EUR_KM : Number(rel!.einkauf_eur_km);
  if (istFrInland(ladeLand, entladeLand) && einkaufKm < FR_INLAND_MIN_EINKAUF_EUR_KM) {
    einkaufKm = FR_INLAND_MIN_EINKAUF_EUR_KM;
    infos.push({ text: "Frankreich-Inland: Einkauf mindestens 1,70 €/km", tone: "neutral" });
  }
  if (kuehl) {
    einkaufKm = Math.round(einkaufKm * KUEHL_AUFSCHLAG * 1000) / 1000;
    infos.push({ text: "Kühlauflieger: Einkauf + 25 %", tone: "neutral" });
  }

  const einkauf = km * einkaufKm;
  const ziel = Math.min(Math.max(zielDbPct, 0), 95);
  const rohpreis = einkauf / (1 - ziel / 100);
  const preisKm = Number.isFinite(rohpreis) ? Math.ceil(rohpreis / 10) * 10 : 0;
  const untergrenze = tagespauschale(km);
  const untergrenzeAktiv = preisKm < untergrenze;
  const angebotspreis = untergrenzeAktiv ? untergrenze : preisKm;
  const dbEur = angebotspreis - einkauf;
  const dbPct = angebotspreis > 0 ? (dbEur / angebotspreis) * 100 : 0;
  const angebotKm = km > 0 ? angebotspreis / km : 0;

  if (untergrenzeAktiv) {
    infos.push({
      text: `Tagespauschale: nie unter ${eur(untergrenze)} je Sendung (km-Rechnung ergäbe ${eur(preisKm)})`,
      tone: "neutral",
    });
    infos.push({
      text: "Auf Kurzstrecke kostet der Frächter meist mehr als km × Satz — DB mit dem echten Frächterpreis prüfen",
      tone: "neutral",
    });
  } else {
    // Vergleich mit dem bisherigen Ø-Verkauf nur ohne Tagespauschale (sonst irreführend)
    const histVerkauf = rel?.verkauf_eur_km != null ? Number(rel.verkauf_eur_km) : null;
    const histVerkaufGesamt = histVerkauf != null && km > 0 ? histVerkauf * km : null;
    if (histVerkaufGesamt != null && histVerkaufGesamt > 0) {
      const diff = angebotspreis - histVerkaufGesamt;
      if (diff > 0) {
        const pct = (diff / histVerkaufGesamt) * 100;
        infos.push({
          text: `Ziel liegt ${num(pct)} % (+${eur(diff)}) über dem bisherigen Ø-Verkauf dieser Relation`,
          tone: "neutral",
        });
      } else if (diff < 0) {
        infos.push({
          text: "Unter bisherigem Marktniveau — leicht durchsetzbar",
          tone: "positive",
        });
      }
    }
  }
  const histQuote = rel?.db_quote != null ? Number(rel.db_quote) : null;
  if (histQuote != null && histQuote < TENDER_ZIEL_DB_PCT) {
    warnungen.push("Historische DB-Quote dieser Relation unter 10 % — kritisch kalkulieren");
  }

  return {
    km,
    ziel_db_pct: ziel,
    einkauf_eur_km: einkaufKm,
    einkauf_geschaetzt: einkauf,
    angebotspreis,
    angebotspreis_eur_km: angebotKm,
    db_eur: dbEur,
    db_pct: dbPct,
    duenne_datenlage: duenn,
    kuehl,
    preis_km_rechnung: preisKm,
    untergrenze_eur: untergrenze,
    untergrenze_aktiv: untergrenzeAktiv,
    warnungen,
    infos,
  };
}
