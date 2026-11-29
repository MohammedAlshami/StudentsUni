import { Suspense } from "react";
import { getTranslations, setRequestLocale } from "next-intl/server";
import ProgramsClient, { type CanonicalProgramRow } from "@/components/programs-client";
import { ClosingBlock, PageIntro } from "@/components/home/ui";
import { editorial } from "@/lib/editorial";
import { getCatalog } from "@/lib/content";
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
    field: p.field,
    levels: p.levels,
    universityCount: p.universityCount,
    feePerYearMin: p.feePerYearMin,
    feePerYearMax: p.feePerYearMax,
  }));
  const universityCount = catalog.universityCount;

  return (
    <div className={`${type.body} bg-white font-sans text-ink`}>
      <PageIntro
        className={type.title}
        title={type.join(t("hero.titleLine1"), t("hero.titleLine2"))}
        subtitle={t("hero.subtitle", { count: programs.length.toLocaleString(), universities: universityCount })}
      />
      <Suspense fallback={null}>
        <ProgramsClient programs={programs} />
      </Suspense>
      <ClosingBlock className={type.title} title={type.join(t("cta.titleLine1"), t("cta.titleLine2"))} body={t("cta.body")} button={tCommon("talkToUs")} />
    </div>
  );
}
