import { Suspense } from "react";
import { getTranslations, setRequestLocale } from "next-intl/server";
import ProgramsClient, { type AreaCard, type CanonicalProgramRow } from "@/components/programs-client";
import ProgramsHero from "@/components/programs-art";
import { ClosingBlock } from "@/components/home/ui";
import { editorial } from "@/lib/editorial";
import { getCatalog } from "@/lib/content";
import { PROGRAM_AREAS, pickExamples, programArea } from "@/lib/program-areas";
import { getAreaImages } from "@/lib/program-images";
import { routing } from "@/i18n/routing";

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export default async function ProgramsPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("programsPage");
  const tCommon = await getTranslations("common");

  const type = editorial(locale);
  const catalog = await getCatalog();
  const programs: CanonicalProgramRow[] = catalog.programs.map((p) => ({
    slug: p.slug,
    title: p.title,
    area: programArea(p.title, p.field),
    levels: p.levels,
    universityCount: p.universityCount,
  }));

  // The most widely offered majors in each area preview what is inside it.
  const areas: AreaCard[] = PROGRAM_AREAS.map((area) => {
    const inArea = programs.filter((p) => p.area === area).sort((a, b) => b.universityCount - a.universityCount);
    return { area, count: inArea.length, examples: pickExamples(area, inArea.map((p) => p.title)), images: getAreaImages(area, 900) };
  }).filter((card) => card.count > 0);

  const subtitle = t("hero.subtitle", { count: programs.length.toLocaleString(), universities: catalog.universityCount });

  return (
    <div className={`${type.body} bg-white font-sans text-ink`}>
      <Suspense fallback={null}>
        <ProgramsHero
          className={type.title}
          title={type.join(t("hero.titleLine1"), t("hero.titleLine2"))}
          subtitle={subtitle}
        />
      </Suspense>
      <Suspense fallback={null}>
        <ProgramsClient programs={programs} areas={areas} />
      </Suspense>
      <ClosingBlock className={type.title} title={type.join(t("cta.titleLine1"), t("cta.titleLine2"))} body={t("cta.body")} button={tCommon("talkToUs")} />
    </div>
  );
}
