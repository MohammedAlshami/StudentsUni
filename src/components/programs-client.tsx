"use client";

import { useState } from "react";
import { Link } from "@/i18n/navigation";
import { useSearchParams } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { Directory, FilterChips, SearchForm, usePaging } from "@/components/directory";
import { AreaCards, type DraftCard } from "@/components/programs-area-drafts";
import { wrap } from "@/components/marketing-ui";
import { editorial } from "@/lib/editorial";
import type { ProgramArea } from "@/lib/program-areas";
import type { ProgramLevelGroup } from "@/lib/program-catalog";

export type CanonicalProgramRow = {
  slug: string;
  title: string;
  area: ProgramArea;
  levels: ProgramLevelGroup[];
  universityCount: number;
};

export type AreaCard = {
  area: ProgramArea;
  count: number;
  /** The most widely offered majors, shown as a preview. */
  examples: string[];
  images: string[];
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

/**
 * Without `areas` this is the list of majors inside one subject area.
 * With `areas` it is the /programs landing page: the subject areas, until the
 * visitor searches, and then the matching majors from every area.
 */
export default function ProgramsClient({ programs, areas }: { programs: CanonicalProgramRow[]; areas?: AreaCard[] }) {
  // The home page's field list links here with ?q=
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get("q") ?? "";
  const [query, setQuery] = useState(initialQuery);
  const [level, setLevel] = useState("all");
  const rtl = useLocale() === "ar";
  const t = useTranslations("filters");
  const tAreas = useTranslations("programsPage.areas");
  const tLevels = useTranslations("levels");
  const type = editorial(useLocale());
  const levelName = (value: string) => tLevels(LEVEL_LABEL_KEYS[value] as "foundation");

  const needle = query.toLowerCase();
  const filtered = programs.filter(
    (p) =>
      (p.title.toLowerCase().includes(needle) || tAreas(p.area).toLowerCase().includes(needle) || p.levels.some((l) => l.includes(needle))) &&
      (level === "all" || p.levels.includes(level as ProgramLevelGroup))
  );
  const paging = usePaging(filtered, PAGE_SIZE);

  const search = (
    <SearchForm
      initial={initialQuery}
      placeholder={t("searchPlaceholderProgrammes")}
      onSearch={(value) => {
        setQuery(value);
        paging.reset();
      }}
    />
  );

  if (areas && !query) {
    const cards: DraftCard[] = areas.map((card) => ({
      area: card.area,
      name: tAreas(card.area),
      count: card.count,
      countLabel: t("programmeCount", { count: card.count }),
      examples: card.examples,
      href: `/programs/area/${card.area}`,
      images: card.images,
      unit: t("programmesSuffix"),
    }));
    return (
      <div>
        <div className={`${wrap} flex flex-col items-center gap-4 pb-[40px] pt-12 md:pb-[56px] md:pt-16`}>{search}</div>
        <AreaCards cards={cards} title={type.title} rtl={rtl} />
      </div>
    );
  }

  return (
    <Directory
      paging={paging}
      summary={t("showingProgrammes", paging.range)}
      empty={t("noResultsProgrammes")}
      controls={
        <>
          {search}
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
      {paging.items.map((p) => (
        <Link key={p.slug} href={`/programs/${p.slug}`} className="group flex min-h-[220px] flex-col rounded-[24px] bg-white p-8">
          {/* Inside one area the eyebrow would repeat on every card. */}
          {areas && <p className="text-[14px] font-medium text-brand">{tAreas(p.area)}</p>}
          <h2 className={`${type.title} ${areas ? "mt-3" : ""} text-[27px] leading-[1.25] group-hover:text-brand`}>{p.title}</h2>
          <div className="mb-8 mt-5 flex flex-wrap gap-2">
            {p.levels.map((value) => (
              <span key={value} className="rounded-full bg-[var(--tint)] px-3.5 py-1.5 text-[12px] font-medium">{levelName(value)}</span>
            ))}
          </div>
          <p className="mt-auto text-[15px] font-medium">{t("universityCount", { count: p.universityCount })}</p>
        </Link>
      ))}
    </Directory>
  );
}
