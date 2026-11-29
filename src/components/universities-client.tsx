"use client";

import { useState } from "react";
import { Link } from "@/i18n/navigation";
import { useSearchParams } from "next/navigation";
import { useTranslations, useLocale } from "next-intl";
import { institutionTypeLabel } from "@/components/marketing-ui";
import { Directory, FilterChips, SearchForm, usePaging } from "@/components/directory";
import { editorial } from "@/lib/editorial";
import { getUniversityImage } from "@/lib/university-images";
import { formatUsdRange } from "@/lib/fees";
import type { UniversityStats } from "@/lib/university-stats";

type Institution = {
  slug: string;
  name: string;
  name_ar?: string;
  name_zh?: string;
  abbr: string;
  type: string;
  state: string | null;
  city: string | null;
};

const TYPE_FILTER_VALUES = ["all", "public-university", "private-university", "private-university-college"] as const;
const TYPE_FILTER_KEYS: Record<string, string> = {
  all: "all",
  "public-university": "public",
  "private-university": "private",
  "private-university-college": "college",
};

const PAGE_SIZE = 15;

function formatFeeRange(stats?: UniversityStats): string | null {
  if (!stats?.feeRange) return null;
  const { min, max, currency } = stats.feeRange;
  return formatUsdRange(min, max, currency);
}

/** A campus photo fills the frame; a logo is shown whole. */
function UniversityMark({ slug, abbr }: { slug: string; abbr: string }) {
  const image = getUniversityImage(slug);
  return (
    <div className="grid aspect-[4/3] w-full place-items-center overflow-hidden rounded-[16px]">
      {image?.kind === "photo" ? (
        <img src={image.url} alt="" loading="lazy" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.04]" />
      ) : image ? (
        <img src={image.url} alt="" loading="lazy" className="max-h-[62%] max-w-[72%] object-contain" />
      ) : (
        <span className="grid h-full w-full place-items-center bg-brand text-[34px] font-semibold text-white">{abbr}</span>
      )}
    </div>
  );
}

export default function UniversitiesClient({
  institutions,
  stats,
}: {
  institutions: Institution[];
  stats: Record<string, UniversityStats>;
}) {
  const initialQuery = useSearchParams().get("q") ?? "";
  const [query, setQuery] = useState(initialQuery);
  const [typeFilter, setTypeFilter] = useState("all");
  const t = useTranslations("filters");
  const tCommon = useTranslations("common");
  const locale = useLocale();
  const type = editorial(locale);

  function getLocalizedName(inst: Institution): string {
    if (locale === "ar") return inst.name_ar || inst.name;
    if (locale === "zh") return inst.name_zh || inst.name;
    return inst.name;
  }

  const needle = query.toLowerCase();
  const filtered = institutions.filter(
    (inst) =>
      (getLocalizedName(inst).toLowerCase().includes(needle) || inst.abbr.toLowerCase().includes(needle)) &&
      (typeFilter === "all" || inst.type === typeFilter)
  );
  const paging = usePaging(filtered, PAGE_SIZE);

  return (
    <Directory
      paging={paging}
      summary={t("showingUniversities", paging.range)}
      empty={t("noResultsUniversities")}
      controls={
        <>
          <SearchForm
            initial={initialQuery}
            placeholder={t("searchPlaceholderUniversities")}
            onSearch={(value) => {
              setQuery(value);
              paging.reset();
            }}
          />
          <FilterChips
            options={TYPE_FILTER_VALUES.map((value) => ({ value, label: t(`typeFilters.${TYPE_FILTER_KEYS[value]}`) }))}
            value={typeFilter}
            onChange={(value) => {
              setTypeFilter(value);
              paging.reset();
            }}
          />
        </>
      }
    >
      {paging.items.map((inst) => {
        const s = stats[inst.slug];
        const feeRange = formatFeeRange(s);
        const facts = [s?.totalPrograms ? `${s.totalPrograms} ${t("programmesSuffix")}` : null, feeRange].filter(Boolean);
        return (
          <Link key={inst.slug} href={`/universities/${inst.slug}`} className="group flex flex-col rounded-[24px] bg-white p-3">
            <UniversityMark slug={inst.slug} abbr={inst.abbr} />
            <div className="flex flex-1 flex-col px-4 pb-4 pt-6">
              <h2 className={`${type.title} text-[24px] leading-[1.25] group-hover:text-brand`}>{getLocalizedName(inst)}</h2>
              <p className="mb-6 mt-2.5 text-[14px] text-black/55">
                {[institutionTypeLabel(tCommon, inst.type), inst.state].filter(Boolean).join(" · ")}
              </p>
              <div className="mt-auto flex flex-wrap gap-2 text-[13px] font-medium">
                {(facts.length ? facts : [tCommon("dataComingSoon")]).map((fact) => (
                  <span key={fact} className="rounded-full bg-[#f4f4f2] px-4 py-2">{fact}</span>
                ))}
              </div>
            </div>
          </Link>
        );
      })}
    </Directory>
  );
}
