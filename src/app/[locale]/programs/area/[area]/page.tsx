import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { getTranslations, setRequestLocale } from "next-intl/server";
import AreaPage from "@/components/programs-area-pages";
import { ClosingBlock } from "@/components/home/ui";
import { loadAreaData } from "@/lib/area-data";
import { getCatalog } from "@/lib/content";
import { editorial } from "@/lib/editorial";
import { isProgramArea, programArea } from "@/lib/program-areas";
import { getAreaImages } from "@/lib/program-images";

export function generateStaticParams() {
  return []; // rendered on first visit, then cached
}

export async function generateMetadata({ params }: { params: Promise<{ locale: string; area: string }> }): Promise<Metadata> {
  const { locale, area } = await params;
  if (!isProgramArea(area)) return {};
  const t = await getTranslations({ locale, namespace: "programsPage" });
  const name = t(`areas.${area}`);
  return { title: t("areaPage.metaTitle", { area: name }), description: t("areaPage.metaDescription", { area: name }) };
}

export default async function ProgramAreaPage({ params }: { params: Promise<{ locale: string; area: string }> }) {
  const { locale, area } = await params;
  setRequestLocale(locale);
  if (!isProgramArea(area)) notFound();

  const t = await getTranslations("programsPage");
  const tCommon = await getTranslations("common");
  const type = editorial(locale);

  const catalog = await getCatalog();
  const summaries = catalog.programs
    .filter((p) => programArea(p.title, p.field) === area)
    .sort((a, b) => b.universityCount - a.universityCount || a.title.localeCompare(b.title));
  if (summaries.length === 0) notFound();
  const { programs, universities } = await loadAreaData(summaries, locale);

  return (
    <div className={`${type.body} bg-white font-sans text-ink`}>
      <Suspense fallback={null}>
        <AreaPage name={t(`areas.${area}`)} programs={programs} universities={universities} images={getAreaImages(area, 1400)} titleClass={type.title} />
      </Suspense>
      <ClosingBlock className={type.title} title={type.join(t("cta.titleLine1"), t("cta.titleLine2"))} body={t("cta.body")} button={tCommon("talkToUs")} />
    </div>
  );
}
