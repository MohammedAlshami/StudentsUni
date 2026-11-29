"use client";

import { useState } from "react";
import { Link } from "@/i18n/navigation";
import { useSearchParams } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { Directory, FilterChips, SearchForm, usePaging } from "@/components/directory";
import { editorial } from "@/lib/editorial";
import { formatUsdRange } from "@/lib/fees";
import type { ProgramLevelGroup } from "@/lib/program-catalog";

export type CanonicalProgramRow = {
  slug: string;
  title: string;
  field: string;
  levels: ProgramLevelGroup[];
  universityCount: number;
  feePerYearMin: number | null;
  feePerYearMax: number | null;
};

const LEVEL_FILTER_VALUES = ["all", "foundation", "diploma", "bachelor", "master", "phd"] as const;

const LEVEL_LABEL_KEYS: Record<string, string> = {
  foundation: "foundation",
  diploma: "diploma",
  bachelor: "bachelor",
  master: "master",
  phd: "phd",
  certificate: "certificate",
  language: "language",
  other: "other",
};

const PAGE_SIZE = 15;

export default function ProgramsClient({ programs }: { programs: CanonicalProgramRow[] }) {
  // The home page's field list links here with ?q=
  const initialQuery = useSearchParams().get("q") ?? "";
  const [query, setQuery] = useState(initialQuery);
  const [level, setLevel] = useState("all");
  const t = useTranslations("filters");
  const tLevels = useTranslations("levels");
  const type = editorial(useLocale());
  const levelName = (value: string) => tLevels(LEVEL_LABEL_KEYS[value] as "foundation");

  const needle = query.toLowerCase();
  const filtered = programs.filter(
    (p) =>
      (p.title.toLowerCase().includes(needle) || p.field.toLowerCase().includes(needle) || p.levels.some((l) => l.includes(needle))) &&
      (level === "all" || p.levels.includes(level as ProgramLevelGroup))
  );
  const paging = usePaging(filtered, PAGE_SIZE);

  return (
    <Directory
      paging={paging}
      summary={t("showingProgrammes", paging.range)}
      empty={t("noResultsProgrammes")}
      controls={
        <>
          <SearchForm
            initial={initialQuery}
            placeholder={t("searchPlaceholderProgrammes")}
            onSearch={(value) => {
              setQuery(value);
              paging.reset();
            }}
          />
          <FilterChips
            options={LEVEL_FILTER_VALUES.map((value) => ({ value, label: t(`levelFilters.${value}`) }))}
            value={level}
            onChange={(value) => {
              setLevel(value);
              paging.reset();
            }}
          />
        </>
      }
    >
      {paging.items.map((p) => {
        const feeRange = formatUsdRange(p.feePerYearMin, p.feePerYearMax, "MYR");
        return (
          <Link key={p.slug} href={`/programs/${p.slug}`} className="group flex min-h-[280px] flex-col rounded-[24px] bg-white p-8">
            <p className="text-[14px] font-medium capitalize text-brand">{p.field || levelName(p.levels[0])}</p>
            <h2 className={`${type.title} mt-3 text-[27px] leading-[1.25] group-hover:text-brand`}>{p.title}</h2>
            <div className="mb-8 mt-5 flex flex-wrap gap-2">
              {p.levels.map((value) => (
                <span key={value} className="rounded-full bg-[#f4f4f2] px-3.5 py-1.5 text-[12px] font-medium">{levelName(value)}</span>
              ))}
            </div>
            <div className="mt-auto">
              <p className="text-[15px] font-medium">{t("universityCount", { count: p.universityCount })}</p>
              {/* Yearly fees, converted to USD by formatUsdRange. */}
              {feeRange && <p className="mt-1.5 text-[14px] text-black/55">{t("perYear", { range: feeRange })}</p>}
            </div>
          </Link>
        );
      })}
    </Directory>
  );
}
