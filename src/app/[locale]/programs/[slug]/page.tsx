import { ArrowLeft } from "lucide-react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { afterHeading, ClosingBlock, h2, section, surface } from "@/components/home/ui";
import { wrap } from "@/components/marketing-ui";
import { ProgramOfferingsTable } from "@/components/program-offerings-table";
import { Link } from "@/i18n/navigation";
import { getCatalogProgram } from "@/lib/content";
import { editorial } from "@/lib/editorial";
import { formatUsdRange } from "@/lib/fees";
import { programArea } from "@/lib/program-areas";
import { sortOfferings } from "@/lib/program-catalog";

export function generateStaticParams() {
  return []; // rendered on first visit, then cached
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}): Promise<Metadata> {
  const { locale, slug } = await params;
  const program = await getCatalogProgram(slug);
  if (!program) return {};
  const t = await getTranslations({ locale, namespace: "programPage" });
  const title = `${program.title} in Malaysia — Universities, Fees & Requirements`;
  return {
    title,
    description: t("metaDescription", { title: program.title, count: program.universityCount }),
  };
}

export default async function CanonicalProgramPage({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  const program = await getCatalogProgram(slug);
  if (!program) notFound();

  const t = await getTranslations("programPage");
  const tLevels = await getTranslations("levels");
  const tCommon = await getTranslations("common");
  const tAreas = await getTranslations("programsPage.areas");
  const type = editorial(locale);

  const area = programArea(program.title, program.field);
  const offerings = sortOfferings(program.offerings);
  const levelNames = program.levels.map((level) => tLevels(level as "foundation"));
  const description = t.has(`descriptions.${program.slug}`)
    ? t(`descriptions.${program.slug}`)
    : t("descriptionTemplate", { title: program.title, count: program.universityCount, levels: levelNames.join(", ") });

  const feeCurrency = offerings.find((o) => o.feeTotal || o.feePerYear)?.currency ?? "MYR";
  const perYearRange = formatUsdRange(program.feePerYearMin, program.feePerYearMax, feeCurrency);
  const totalRange = formatUsdRange(program.feeTotalMin, program.feeTotalMax, feeCurrency);
  const stats = [
    { value: String(program.universityCount), label: t("stats.universities") },
    ...(perYearRange ? [{ value: perYearRange, label: t("stats.feePerYearRange") }] : []),
    ...(totalRange ? [{ value: totalRange, label: t("stats.feeTotalRange") }] : []),
  ];

  return (
    <div className={`${type.body} bg-white font-sans text-ink`}>
      <div className={`${wrap} pt-[112px] md:pt-[128px]`}>
        <Link href={`/programs/area/${area}`} className="inline-flex items-center gap-2 rounded-full bg-[#f4f4f2] px-5 py-3 text-[14px] font-medium transition-colors hover:bg-[#e8e8e5]">
          <ArrowLeft size={16} className="rtl:rotate-180" /> {t("backToArea", { area: tAreas(area) })}
        </Link>
      </div>

      <header className={`${wrap} pt-10 text-center md:pt-12`}>
        <h1 className={`${type.title} mx-auto max-w-[900px] text-balance text-[44px] leading-[1.1] md:text-[76px]`}>{program.title}</h1>
        <p className="mt-8 text-[17px] text-black/60">{t("offeredBy", { count: program.universityCount })}</p>
        <ul className="mx-auto mt-8 flex max-w-[760px] flex-wrap justify-center gap-2.5">
          {levelNames.map((name) => (
            <li key={name} className="rounded-full bg-[#f4f4f2] px-5 py-2.5 text-[14px] font-medium">{name}</li>
          ))}
        </ul>
      </header>

      <div className={`${wrap} py-[72px] md:py-[104px]`}>
        <dl className="mx-auto flex max-w-[1080px] flex-col gap-3 md:flex-row md:justify-center md:gap-6">
          {stats.map((stat) => (
            <div key={stat.label} className="flex flex-1 flex-col-reverse justify-end gap-3 rounded-[24px] bg-[#f4f4f2] p-8 text-center">
              <dt className="text-[14px] text-black/55">{stat.label}</dt>
              <dd className={`${type.title} text-[28px] leading-tight md:text-[30px]`}>{stat.value}</dd>
            </div>
          ))}
        </dl>
        {(perYearRange || totalRange) && <p className="mt-5 text-center text-[13px] text-black/50">{t("stats.feeRangeNote")}</p>}

        <div className="mx-auto mt-[72px] max-w-[760px] text-center md:mt-[104px]">
          <h2 className={`${type.title} ${h2}`}>{t("aboutTitle")}</h2>
          <p className="mt-8 text-[18px] leading-[1.85] text-black/70">{description}</p>
        </div>
      </div>

      <section className={`${section} ${surface}`}>
        <div className={wrap}>
          <h2 className={`${type.title} ${h2} text-center`}>{t("compareTitle")}</h2>
          <div className={afterHeading}>
            <ProgramOfferingsTable offerings={offerings} />
          </div>
          <p className="mx-auto mt-8 max-w-[820px] text-center text-[13px] leading-relaxed text-black/50">{t("feeNote")}</p>
        </div>
      </section>

      <ClosingBlock className={type.title} title={t("needHelp")} body={t("needHelpBody")} button={tCommon("talkToUs")} />
    </div>
  );
}
