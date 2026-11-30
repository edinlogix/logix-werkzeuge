import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchTenderRelationen, type TenderRelation } from "@/lib/queries";
import { calcTender } from "@/lib/tender-calc";
import { eur, int, num, dateDE } from "@/lib/format";
import { PageHeader, StatCard } from "@/components/ui-bits/StatCard";
import { StatusPill } from "@/components/ui-bits/StatusPill";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { DataTable, type DataTableColumn, type DataTableSort } from "@/components/ui-bits/DataTable";

export const Route = createFileRoute("/_app/preisrechner")({
  validateSearch: (search: Record<string, unknown>): { von?: string; nach?: string } => ({
    von: typeof search.von === "string" && search.von ? search.von.toUpperCase() : undefined,
    nach: typeof search.nach === "string" && search.nach ? search.nach.toUpperCase() : undefined,
  }),
  head: () => ({
    meta: [
      { title: "Preisrechner · LogiX Cockpit" },
      {
        name: "description",
        content:
          "Angebotspreise je Relation kalkulieren — Basis: historische €/km aus den eigenen Touren.",
      },
      { property: "og:title", content: "Preisrechner · LogiX Cockpit" },
      {
        property: "og:description",
        content: "Angebotspreise je Relation kalkulieren — Basis: historische €/km aus den eigenen Touren.",
      },
    ],
  }),
  component: PreisrechnerPage,
});

const fmtPct = (n: number | null | undefined) =>
  n == null || Number.isNaN(Number(n)) ? "–" : `${num(Number(n))} %`;

type SortKey = "touren" | "km_schnitt" | "verkauf_eur_km" | "einkauf_eur_km" | "db_quote" | "umsatz_je_tour" | "letzte_tour";

function PreisrechnerPage() {
  const q = useQuery({ queryKey: ["preisrechner-relationen"], queryFn: fetchTenderRelationen });
  const rows: TenderRelation[] = q.data ?? [];

  const [ladeLand, setLadeLand] = useState<string>("");
  const [entladeLand, setEntladeLand] = useState<string>("");
  const [km, setKm] = useState<string>("");
  const [zielDb, setZielDb] = useState<string>("10");
  const [kuehl, setKuehl] = useState(false);
  const [suche, setSuche] = useState("");
  const [sortKey, setSortKey] = useState<SortKey>("touren");
  const [sortAsc, setSortAsc] = useState(false);

  const ladeLaender = useMemo(
    () => [...new Set(rows.map((r) => r.lade_land).filter(Boolean) as string[])].sort(),
    [rows],
  );
  const entladeLaender = useMemo(
    () =>
      [
        ...new Set(
          rows
            .filter((r) => !ladeLand || r.lade_land === ladeLand)
            .map((r) => r.entlade_land)
            .filter(Boolean) as string[],
        ),
      ].sort(),
    [rows, ladeLand],
  );
  // Vorauswahl aus der URL kann Relationen ohne Historie treffen – die Werte
  // bleiben trotz fehlender Option sichtbar (statt leerem Select).
  const ladeAuswahl = useMemo(
    () => (ladeLand && !ladeLaender.includes(ladeLand) ? [...ladeLaender, ladeLand].sort() : ladeLaender),
    [ladeLaender, ladeLand],
  );
  const entladeAuswahl = useMemo(
    () => (entladeLand && !entladeLaender.includes(entladeLand) ? [...entladeLaender, entladeLand].sort() : entladeLaender),
    [entladeLaender, entladeLand],
  );

  const relation = useMemo(
    () =>
      rows.find((r) => r.lade_land === ladeLand && r.entlade_land === entladeLand) ?? null,
    [rows, ladeLand, entladeLand],
  );

  const kmNum = km.trim() === "" ? null : Number(km.replace(",", "."));
  const zielNum = zielDb.trim() === "" ? 10 : Number(zielDb.replace(",", "."));
  const k = calcTender(relation, kmNum, Number.isNaN(zielNum) ? 10 : zielNum, {
    kuehl,
    ladeLand,
    entladeLand,
  });
  const bereit = ladeLand !== "" && entladeLand !== "" && k.km > 0;

  const waehleRelation = (lade: string, entlade: string) => {
    setLadeLand(lade);
    setEntladeLand(entlade);
    const rel = rows.find((r) => r.lade_land === lade && r.entlade_land === entlade);
    setKm(rel?.km_schnitt != null ? String(Math.round(Number(rel.km_schnitt))) : "");
  };

  // Vorauswahl aus der URL (?von=D&nach=PL), z. B. aus der Marktlage
  const { von, nach } = Route.useSearch();
  const vorgewaehlt = useRef<string | null>(null);
  useEffect(() => {
    const key = `${von ?? ""}|${nach ?? ""}`;
    if ((!von && !nach) || rows.length === 0 || vorgewaehlt.current === key) return;
    vorgewaehlt.current = key;
    waehleRelation(von ?? "", nach ?? "");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [von, nach, rows.length]);

  const gefiltert = useMemo(() => {
    const s = suche.trim().toUpperCase();
    let list = rows;
    if (s) {
      list = list.filter(
        (r) =>
          (r.lade_land ?? "").toUpperCase().includes(s) ||
          (r.entlade_land ?? "").toUpperCase().includes(s),
      );
    }
    const val = (r: TenderRelation) => {
      if (sortKey === "letzte_tour") return r.letzte_tour ? new Date(r.letzte_tour).getTime() : 0;
      return Number(r[sortKey] ?? 0);
    };
    return list.slice().sort((a, b) => (sortAsc ? val(a) - val(b) : val(b) - val(a)));
  }, [rows, suche, sortKey, sortAsc]);

  const toggleSort = (key: SortKey) => {
    if (key === sortKey) setSortAsc((v) => !v);
    else {
      setSortKey(key);
      setSortAsc(false);
    }
  };

  const columns: DataTableColumn<string>[] = [{ key: "relation", label: "Relation", sticky: true }, { key: "touren", label: "Touren", align: "right", sortable: true }, { key: "km_schnitt", label: "Ø km", align: "right", sortable: true }, { key: "verkauf_eur_km", label: "Verkauf €/km", align: "right", sortable: true }, { key: "median", label: "Median €/km", align: "right" }, { key: "einkauf_eur_km", label: "Einkauf €/km", align: "right", sortable: true }, { key: "db_quote", label: "Quote", align: "right", sortable: true }, { key: "umsatz_je_tour", label: "Umsatz/Tour", align: "right", sortable: true }, { key: "fraechter", label: "Frächter", align: "right" }, { key: "letzte_tour", label: "Letzte Tour", align: "right", sortable: true }, { key: "aktion", label: "" }];

  return (
    <div>
      <PageHeader
        title="Preisrechner"
        description="Angebotspreise je Relation kalkulieren — Basis: historische €/km aus den eigenen Touren"
      />

      <div className="mb-6 grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(320px,420px)]">
        <div className="rounded-lg border bg-card p-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="text-sm">
              <span className="mb-1 block text-xs font-medium uppercase tracking-wide text-muted-foreground">
                Lade-Land
              </span>
              <Select
                value={ladeLand}
                onValueChange={(v) => waehleRelation(v, "")}
              >
                <SelectTrigger>
                  <SelectValue placeholder="wählen …" />
                </SelectTrigger>
                <SelectContent>
                  {ladeAuswahl.map((l) => (
                    <SelectItem key={l} value={l}>
                      {l}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </label>
            <label className="text-sm">
              <span className="mb-1 block text-xs font-medium uppercase tracking-wide text-muted-foreground">
                Entlade-Land
              </span>
              <Select
                value={entladeLand}
                onValueChange={(v) => waehleRelation(ladeLand, v)}
                disabled={!ladeLand}
              >
                <SelectTrigger>
                  <SelectValue placeholder="wählen …" />
                </SelectTrigger>
                <SelectContent>
                  {entladeAuswahl.map((l) => (
                    <SelectItem key={l} value={l}>
                      {l}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </label>
            <label className="text-sm">
              <span className="mb-1 block text-xs font-medium uppercase tracking-wide text-muted-foreground">
                km
              </span>
              <Input
                inputMode="decimal"
                value={km}
                onChange={(e) => setKm(e.target.value)}
                placeholder={
                  relation?.km_schnitt != null
                    ? String(Math.round(Number(relation.km_schnitt)))
                    : "z. B. 850"
                }
              />
            </label>
            <label className="text-sm">
              <span className="mb-1 block text-xs font-medium uppercase tracking-wide text-muted-foreground">
                Ziel-DB in %
              </span>
              <div className="flex gap-2">
                <Input
                  inputMode="decimal"
                  value={zielDb}
                  onChange={(e) => setZielDb(e.target.value)}
                  className="w-24"
                />
                <Button
                  type="button"
                  variant={zielDb === "10" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setZielDb("10")}
                >
                  10 %
                </Button>
                <Button
                  type="button"
                  variant={zielDb === "12.3" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setZielDb("12.3")}
                >
                  12,3 %
                </Button>
              </div>
            </label>
          </div>

          <label className="mt-3 flex w-fit cursor-pointer items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={kuehl}
              onChange={(e) => setKuehl(e.target.checked)}
              className="h-4 w-4 accent-primary"
            />
            Kühlauflieger <span className="text-xs text-muted-foreground">(Einkauf + 25 %)</span>
          </label>

          {!q.isLoading &&
            ladeLand !== "" &&
            entladeLand !== "" &&
            !relation && (
              <div className="mt-3">
                <StatusPill tone="achtung">
                  Für {ladeLand} → {entladeLand} gibt es keine eigene Tourenhistorie. Kalkulation
                  mit Fallback 1,76 €/km, bitte km eingeben.
                </StatusPill>
              </div>
            )}

          {bereit && (
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              <StatCard
                label="Einkauf geschätzt"
                value={eur(k.einkauf_geschaetzt)}
                hint={`${num(k.einkauf_eur_km)} €/km × ${int(k.km)} km`}
              />
              <StatCard label={k.untergrenze_aktiv ? "DB rechnerisch" : "DB in €"} value={eur(k.db_eur)} />
              <StatCard
                label="DB in %"
                value={fmtPct(k.db_pct)}
                tone={k.db_pct >= 10 ? "success" : "warning"}
              />
            </div>
          )}
        </div>

        <div className="rounded-lg border-2 border-primary/40 bg-card p-4">
          <div className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
            Empfohlener Angebotspreis
          </div>
          {bereit ? (
            <>
              <div className="mt-1 text-4xl font-semibold tabular-nums text-primary">
                {eur(k.angebotspreis)}
              </div>
              <div className="mt-1 text-xs text-muted-foreground">
                {num(k.angebotspreis_eur_km)} €/km ·{" "}
                {k.untergrenze_aktiv ? "Tagespauschale" : "aufgerundet auf 10 €"} · Ziel-DB{" "}
                {fmtPct(k.ziel_db_pct)}
                {k.kuehl ? " · Kühlauflieger" : ""}
              </div>

              <div className="mt-3 border-t border-border pt-3 text-xs text-muted-foreground">
                {relation ? (
                  <>
                    Historisch auf dieser Relation: {int(Number(relation.touren ?? 0))} Touren,
                    Verkauf Ø {num(Number(relation.verkauf_eur_km ?? 0))} €/km (Median{" "}
                    {num(Number(relation.verkauf_eur_km_median ?? 0))}), Quote{" "}
                    {fmtPct(relation.db_quote)}, letzte Tour am {dateDE(relation.letzte_tour)}
                  </>
                ) : (
                  "Keine Historie für diese Relation vorhanden."
                )}
              </div>

              {k.infos.length > 0 && (
                <ul className="mt-3 space-y-1 text-xs">
                  {k.infos.map((info) => (
                    <li
                      key={info.text}
                      className={
                        info.tone === "positive"
                          ? "text-success"
                          : "text-muted-foreground"
                      }
                    >
                      • {info.text}
                    </li>
                  ))}
                </ul>
              )}

              {k.warnungen.length > 0 && (
                <ul className="mt-3 space-y-1 text-xs">
                  {k.warnungen.map((w) => (
                    <li
                      key={w}
                      className={
                        w.startsWith("Dünne")
                          ? "text-warning"
                          : "text-destructive"
                      }
                    >
                      • {w}
                    </li>
                  ))}
                </ul>
              )}
            </>
          ) : (
            <p className="mt-2 text-sm text-muted-foreground">
              Relation und km wählen, um den Angebotspreis zu berechnen.
            </p>
          )}
        </div>
      </div>

      <div className="mb-3 flex flex-wrap items-center gap-2">
        <Input
          placeholder="Suche Länderkürzel, z. B. AT oder DE …"
          value={suche}
          onChange={(e) => setSuche(e.target.value)}
          className="w-[280px]"
        />
        <span className="text-xs text-muted-foreground">
          {int(gefiltert.length)} Relationen
        </span>
      </div>

      <DataTable columns={columns} rows={gefiltert} rowKey={(r, idx) => `${r.lade_land}-${r.entlade_land}-${idx}`} sort={{ key: sortKey, direction: sortAsc ? "asc" : "desc" }} onSort={(next: DataTableSort<string>) => { if (["touren", "km_schnitt", "verkauf_eur_km", "einkauf_eur_km", "db_quote", "umsatz_je_tour", "letzte_tour"].includes(next.key)) toggleSort(next.key as SortKey); }} loading={q.isLoading} error={q.error ? (q.error as Error).message : null} onRetry={() => void q.refetch()} emptyText="Keine Relationen für die aktuelle Suche." renderCell={(r, key) => { const quote = r.db_quote == null ? null : Number(r.db_quote); if (key === "relation") return <span className="font-medium">{r.lade_land ?? "–"} → {r.entlade_land ?? "–"}</span>; if (key === "touren") return int(Number(r.touren ?? 0)); if (key === "km_schnitt") return int(Number(r.km_schnitt ?? 0)); if (key === "verkauf_eur_km") return num(r.verkauf_eur_km); if (key === "median") return num(r.verkauf_eur_km_median); if (key === "einkauf_eur_km") return num(r.einkauf_eur_km); if (key === "db_quote") return <span className={quote != null && quote < 10 ? "text-destructive" : quote != null && quote >= 12.3 ? "text-success" : undefined}>{fmtPct(quote)}</span>; if (key === "umsatz_je_tour") return eur(r.umsatz_je_tour); if (key === "fraechter") return int(Number(r.fraechter_anzahl ?? 0)); if (key === "letzte_tour") return <span className="text-xs">{dateDE(r.letzte_tour)}</span>; return <Button type="button" variant="outline" size="sm" onClick={() => waehleRelation(r.lade_land ?? "", r.entlade_land ?? "")}>Kalkulieren</Button>; }} />

      <p className="mt-3 text-xs text-muted-foreground">
        Relationen mit weniger als 5 Touren werden im Rechner mit dem Gesamtdurchschnitt von
        1,76 €/km Einkauf kalkuliert. Kein Angebot unter der Tagespauschale: bis 150 km 1.000 €,
        sonst 1.250 € je Sendung. Frankreich-Inland mit mindestens 1,70 €/km Einkauf. Alle
        Prozentwerte sind Prozentzahlen. Nur Lesezugriff.
      </p>
    </div>
  );
}
