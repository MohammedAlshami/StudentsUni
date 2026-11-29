import { getTranslations, setRequestLocale } from "next-intl/server";
import { MapPin } from "lucide-react";
import { getUniversityImage, getUniversityGallery, UNIVERSITY_PHOTOS } from "@/lib/university-images";
import { formatUsdRange } from "@/lib/fees";
import { getUniversityStats } from "@/lib/university-stats";
import { detectLevels, getProgramsByLevel } from "@/lib/university-detail";
import { UniversityProgramsExplorer } from "@/components/university-programs-explorer";
import { InstitutionDetail } from "@/components/institution-detail";
import { institutionTypeLabel } from "@/components/marketing-ui";
import { notFound } from "next/navigation";
import { getInstitutions, getUniversity } from "@/lib/content";
import { editorial } from "@/lib/editorial";

type Info = {
  slug: string;
  name?: string;
  university?: string; // some info.json files use this key instead of `name`
  abbr?: string;
  abbreviation?: string;
  type: string;
  state: string | null;
  city?: string | null;
  website: string | null;
  sources?: Array<{ url: string; publisher: string; fetched_at: string }>;
};

export function generateStaticParams() {
  return []; // rendered on first visit, then cached
}

export default async function UniversityDetailPage({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("universityDetail");
  const tCommon = await getTranslations("common");
  const tLevels = await getTranslations("levels");
  const tProgram = await getTranslations("programDetail");

  const source = await getUniversity(slug);
  if (!source?.info) notFound();
  const info = source.info as Info;

  // institutions.json is built programmatically and is guaranteed to have a
  // real name/abbr for all 96 universities, unlike the scraped info.json
  // files (which drifted across passes: some use `name`, others `university`,
  // and a few omit it entirely). Prefer it as the source of truth for identity.
  const institutionsList = await getInstitutions();
  const canonical = institutionsList.find((i) => i.slug === slug);

  const displayName = locale === "ar" ? (canonical?.name_ar || canonical?.name || info.name || info.university || slug)
    : locale === "zh" ? (canonical?.name_zh || canonical?.name || info.name || info.university || slug)
    : (canonical?.name || info.name || info.university || slug);
  const displayAbbr = canonical?.abbr || info.abbreviation || info.abbr || "";
  const image = getUniversityImage(slug);
  const coverPhoto = UNIVERSITY_PHOTOS[slug] ?? null;
  const gallery = getUniversityGallery(slug);

  const levels = detectLevels(source);
  const levelPrograms = getProgramsByLevel(displayName, source);
  const stats = getUniversityStats(source);
  const sourceCount = info.sources?.length ?? 0;
  const typeLabel = institutionTypeLabel(tCommon, info.type);

  const feeRangeText = stats.feeRange
    ? formatUsdRange(stats.feeRange.min, stats.feeRange.max, stats.feeRange.currency)
    : null;

  // Level folder names like "masters" or "pre-university" need readable labels.
  const levelName = (level: string) =>
    tLevels.has(level as "foundation") ? tLevels(level as "foundation") : level.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  const levelList = levels.length > 0 ? ` (${levels.map(levelName).join(", ")})` : "";
  const programmesClause =
    stats.totalPrograms > 0
      ? t("aboutProgrammesCount", { count: stats.totalPrograms })
      : t("aboutProgrammesFallback");
  const stateClause = info.state ? t("aboutBasedIn", { state: info.state }) : t("aboutInMalaysia");

  return (
    <InstitutionDetail
      type={editorial(locale)}
      backHref="/universities"
      backLabel={tProgram("backToUniversities")}
      coverPhoto={coverPhoto}
      avatarUrl={image?.url ?? null}
      avatarAlt={displayName}
      avatarFallback={displayAbbr}
      badgeLabel={typeLabel}
      title={displayName}
      abbr={displayAbbr || undefined}
      meta={[
        ...(info.state ? [{ icon: MapPin, text: info.state }] : []),
        ...(info.website
          ? [{ text: info.website.replace(/^https?:\/\//, ""), href: info.website }]
          : []),
      ]}
      applyLabel={tProgram("applyThroughUs")}
      stats={[
        { value: stats.totalPrograms || "—", label: t("programmes") },
        { value: levels.length || "—", label: t("studyLevels") },
        { value: feeRangeText ?? "—", label: t("feeRangeSample") },
        { value: typeLabel, label: t("institutionType") },
      ]}
      aboutLabel={t("about")}
      aboutText={
        <>
          {t("aboutText", {
            name: displayName,
            type: typeLabel.toLowerCase(),
            stateClause,
            programmesClause,
            levelCount: levels.length,
            levelList,
          })}{" "}
          {info.website && (
            <>
              {t("visitWebsite")}{" "}
              <a href={info.website} target="_blank" rel="noopener noreferrer" className="underline">
                {info.website.replace(/^https?:\/\//, "")}
              </a>{" "}
              {t("visitWebsiteSuffix")}
            </>
          )}
        </>
      }
      sourcesNote={sourceCount > 0 ? t("sourcesNote", { count: sourceCount }) : undefined}
      gallery={gallery}
      galleryLabel={t("gallery")}
      galleryCaption={t("galleryCaptionSpecific")}
      contentLabel={t("programmes")}
      ctaTitle={`${t("readyToApplyTo")} ${displayName}?`}
      ctaPillLabel={tCommon("talkToUs")}
    >
      <UniversityProgramsExplorer slug={slug} levels={levelPrograms} />
    </InstitutionDetail>
  );
}
