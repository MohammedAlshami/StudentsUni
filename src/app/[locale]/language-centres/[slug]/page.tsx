import { getTranslations, setRequestLocale } from "next-intl/server";
import { MapPin } from "lucide-react";
import { getLanguageCentreImage } from "@/lib/language-centre-images";
import { notFound } from "next/navigation";
import { formatCentreFee as money } from "@/lib/language-centres";
import { getLanguageCentre, getLanguageCentreIndex } from "@/lib/content";
import { editorial } from "@/lib/editorial";
import { afterHeading, h2 } from "@/components/home/ui";
import { wrap } from "@/components/marketing-ui";
import { InstitutionDetail } from "@/components/institution-detail";

export function generateStaticParams() {
  return []; // rendered on first visit, then cached
}

export default async function LanguageCentrePage({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  const centre = await getLanguageCentre(slug);

  const t = await getTranslations("languageCentrePage");
  const tHome = await getTranslations("home.englishInstitutes");
  const tCommon = await getTranslations("common");

  if (!centre) notFound();

  const image = getLanguageCentreImage(slug);
  const courses = centre.courses ?? [];
  const offers = (centre.offers ?? []).filter((o) => o?.label || o?.price != null);
  const name = locale === "ar" ? centre.name_ar || centre.name : centre.name;
  const category = tHome("category");

  const fees = courses
    .map((c) => c.fee_myr)
    .filter((v): v is number => typeof v === "number" && Number.isFinite(v) && v > 0);
  const feeRangeText =
    fees.length > 0 ? `${money(Math.min(...fees), "MYR")} – ${money(Math.max(...fees), "MYR")}` : null;

  return (
    <InstitutionDetail
      type={editorial(locale)}
      backHref="/language-centres"
      backLabel={t("backToList")}
      coverPhoto={image}
      avatarUrl={image}
      avatarAlt={name}
      avatarFallback={name.slice(0, 2).toUpperCase()}
      badgeLabel={category}
      title={name}
      meta={[
        ...(centre.city ? [{ icon: MapPin, text: centre.city }] : []),
        ...(centre.website
          ? [{ text: centre.website.replace(/^https?:\/\//, ""), href: centre.website }]
          : []),
      ]}
      applyLabel={t("applyLabel")}
      stats={[
        { value: centre.course_count ?? (courses.length || "—"), label: t("courses") },
        { value: centre.student_count ?? "—", label: t("students") },
        { value: feeRangeText ?? "—", label: t("feeRange") },
        { value: category, label: t("categoryLabel") },
      ]}
      aboutLabel={t("about")}
      aboutText={
        <>
          {centre.description}
          {centre.website && (
            <>
              {" "}
              {t("visitWebsite")}{" "}
              <a href={centre.website} target="_blank" rel="noopener noreferrer" className="underline">
                {centre.website.replace(/^https?:\/\//, "")}
              </a>
            </>
          )}
        </>
      }
      sourcesNote={
        centre.sources?.length ? t("sourcesNote", { count: centre.sources.length }) : undefined
      }
      gallery={[]}
      galleryLabel={t("gallery")}
      galleryCaption={t("galleryCaption")}
      contentLabel={t("coursesTitle")}
      ctaTitle={`${t("readyToApply")} ${name}?`}
      ctaPillLabel={tCommon("talkToUs")}
    >
      <div className={`${wrap} ${afterHeading} pb-4`}>
        {courses.length > 0 && (
          <div className="overflow-x-auto rounded-[24px] bg-[#f4f4f2] p-2">
            <table className="w-full min-w-[560px] border-separate border-spacing-0 text-[15px]">
              <thead>
                <tr>
                  {[t("course"), t("duration"), t("feeMyr"), t("feeUsd")].map((label) => (
                    <th key={label} className="bg-brand px-5 py-4 text-start font-medium text-white first:rounded-s-[16px] last:rounded-e-[16px]">{label}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {courses.map((c, i) => (
                  <tr className="even:bg-white" key={`${c.name ?? i}-${i}`}>
                    <td className="px-5 py-4 first:rounded-s-[16px]">
                      <span className="font-medium">{locale === "ar" ? c.name_ar || c.name : c.name}</span>
                      {c.type && <span className="mt-1 block text-[13px] text-black/50">{c.type}</span>}
                    </td>
                    <td className="whitespace-nowrap px-5 py-4">{c.duration ?? "—"}</td>
                    <td className="whitespace-nowrap px-5 py-4 font-medium">{money(c.fee_myr, "MYR")}</td>
                    <td className="whitespace-nowrap px-5 py-4 text-black/60 last:rounded-e-[16px]">{money(c.fee_usd, "USD")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {offers.length > 0 && (
          <div className="mt-16">
            <h3 className={`${editorial(locale).title} ${h2} text-center`}>{t("offersTitle")}</h3>
            <ul className="mt-10 grid gap-3 sm:grid-cols-2">
              {offers.map((o, i) => (
                <li className="flex items-center justify-between gap-4 rounded-[20px] bg-[#f4f4f2] px-6 py-5" key={`${o.label ?? i}-${i}`}>
                  <span className="text-[15px] font-medium">{o.label}</span>
                  <span className="whitespace-nowrap text-[15px] font-semibold text-brand">{money(o.price_myr ?? o.price, o.price_myr != null ? "MYR" : o.currency)}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {centre.inclusions?.length || centre.exclusions?.length ? (
          <div className="mt-10 grid gap-5 sm:grid-cols-2">
            {[
              { title: t("included"), items: centre.inclusions },
              { title: t("notIncluded"), items: centre.exclusions },
            ].map((list) =>
              list.items?.length ? (
                <div key={list.title} className="rounded-[24px] bg-[#f4f4f2] p-8">
                  <h3 className={`${editorial(locale).title} text-[24px]`}>{list.title}</h3>
                  <ul className="mt-5 space-y-3 text-[15px] leading-relaxed text-black/65">
                    {list.items.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
              ) : null
            )}
          </div>
        ) : null}
      </div>
    </InstitutionDetail>
  );
}
