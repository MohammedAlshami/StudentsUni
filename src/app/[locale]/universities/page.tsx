import { Suspense } from "react";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { ClosingBlock, PageIntro } from "@/components/home/ui";
import UniversitiesClient from "@/components/universities-client";
import { routing } from "@/i18n/routing";
import { getDerived, getInstitutions } from "@/lib/content";
import { editorial } from "@/lib/editorial";

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export default async function UniversitiesPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const [institutions, { universityStats: stats }] = await Promise.all([getInstitutions(), getDerived()]);
  const t = await getTranslations("universitiesPage");
  const tCommon = await getTranslations("common");
  const type = editorial(locale);

  return (
    <div className={`${type.body} bg-white font-sans text-ink`}>
      <PageIntro className={type.title} title={type.join(t("hero.titleLine1"), t("hero.titleLine2"))} subtitle={t("hero.subtitle", { count: institutions.length })} />

      <Suspense fallback={null}>
        <UniversitiesClient institutions={institutions} stats={stats} />
      </Suspense>

      <ClosingBlock className={type.title} title={type.join(t("cta.titleLine1"), t("cta.titleLine2"))} body={t("cta.body")} button={tCommon("talkToUs")} />
    </div>
  );
}
