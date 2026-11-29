import { Link } from "@/i18n/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { BadgeCheck, Calendar, Clock, GraduationCap, ShieldCheck, Wallet } from "lucide-react";
import { wrap, Label, Pill } from "@/components/marketing-ui";
import { notFound } from "next/navigation";
import { normalizeProgramsList, loadProgramDetail } from "@/lib/university-detail";
import { getInstitutions, getProgramme, usingApi } from "@/lib/content";
import { getUniversityGallery } from "@/lib/university-images";
import { formatUsd } from "@/lib/fees";
import { routing } from "@/i18n/routing";

const LEVEL_LABEL_KEYS: Record<string, string> = {
  foundation: "foundation",
  "pre-university": "pre-university",
  "pre-university-foundation-studies": "pre-university-foundation-studies",
  diploma: "diploma",
  "advanced-diploma": "advanced-diploma",
  bachelor: "bachelor",
  "bachelors-degree": "bachelors-degree",
  degree: "degree",
  undergraduate: "undergraduate",
  master: "master",
  "masters-degree": "masters-degree",
  masters: "masters",
  postgraduate: "postgraduate",
  phd: "phd",
  "doctoral-degree": "doctoral-degree",
  certificate: "certificate",
  language: "language",
};

function Fact({ label, value }: { label: string; value: string | null | undefined }) {
  if (!value) return null;
  return (
    <div className="flex items-center justify-between gap-[16px] border-b border-black/10 py-[12px] text-[14px]">
      <span className="text-black/50">{label}</span>
      <span className="text-end font-semibold">{value}</span>
    </div>
  );
}

export async function generateStaticParams() {
  if (usingApi) return []; // rendered on first visit, then cached
  const { listProgrammeParams } = await import("@/lib/content/files");
  const params = listProgrammeParams();
  return routing.locales.flatMap((locale) => params.map((p) => ({ locale, ...p })));
}

export default async function ProgramDetailPage({
  params,
}: {
  params: Promise<{ locale: string; slug: string; level: string; program: string }>;
}) {
  const { locale, slug, level, program } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("programDetail");
  const tLevels = await getTranslations("levels");

  const [found, institutionsList] = await Promise.all([getProgramme(slug, level, program), getInstitutions()]);
  if (!found) notFound();
  const { university, canonical } = found;
  const [{ index, details }] = university.levels;
  const [rawEntry] = normalizeProgramsList(index);
  const info = university.info as { name?: string; university?: string } | null;

  const canonicalName = institutionsList.find((i) => i.slug === slug);
  const universityName = locale === "ar" ? (canonicalName?.name_ar || canonicalName?.name || info?.name || info?.university || slug)
    : locale === "zh" ? (canonicalName?.name_zh || canonicalName?.name || info?.name || info?.university || slug)
    : (canonicalName?.name || info?.name || info?.university || slug);

  const prog = loadProgramDetail(universityName, slug, level, rawEntry, details);
  const displayName = locale === "ar" ? (prog.program_name_ar || prog.program_name)
    : locale === "zh" ? (prog.program_name_zh || prog.program_name)
    : prog.program_name;
  const displayField = locale === "ar" ? (prog.field_ar || prog.field)
    : locale === "zh" ? (prog.field_zh || prog.field)
    : prog.field;
  const fee = prog.fees;
  const hasFees = fee.total || fee.per_year;
  const reqs = prog.requirements;
  const hasReqs = Object.values(reqs).some(Boolean);
  const levelLabel = LEVEL_LABEL_KEYS[prog.level] ? tLevels(LEVEL_LABEL_KEYS[prog.level] as "foundation") : prog.level;
  const headerImage = getUniversityGallery(slug)[0];

  return (
    <div className="bg-white font-sans text-[#242927]">
      {/* Header */}
      <div
        className="bg-[#285b50] bg-cover bg-center text-white"
        style={
          headerImage
            ? { backgroundImage: `linear-gradient(rgba(0,0,0,.78),rgba(0,0,0,.55)),url(${headerImage})` }
            : undefined
        }
      >
        <div className={`${wrap} py-[42px]`}>
          <div className="flex flex-wrap items-center gap-[6px] text-[12px] text-white/60">
            <Link href="/universities" className="hover:underline">
              {t("backToUniversities")}
            </Link>
            <span>/</span>
            <Link href={`/universities/${slug}`} className="hover:underline">
              {universityName}
            </Link>
            <span>/</span>
            <span className="text-white/85">{displayName}</span>
          </div>

          <Label>
            {levelLabel}
            {displayField ? ` · ${displayField}` : ""}
          </Label>
          <h1 className="max-w-[750px] text-[29px] font-bold leading-[1.05] tracking-[-.03em] md:text-[36px]">
            {displayName}
          </h1>

          <div className="mt-[21px] flex flex-wrap gap-[21px] text-[14px] text-white/75">
            {prog.duration && (
              <span className="flex items-center gap-[6px]">
                <Clock size={14} /> {prog.duration}
              </span>
            )}
            {prog.mode && (
              <span className="flex items-center gap-[6px]">
                <GraduationCap size={14} /> {prog.mode}
              </span>
            )}
            {prog.intakes.length > 0 && (
              <span className="flex items-center gap-[6px]">
                <Calendar size={14} /> {t("intakes")}: {prog.intakes.join(", ")}
              </span>
            )}
          </div>

          <div className="mt-[26px] flex flex-wrap items-center gap-[16px]">
            <Pill white>{t("applyThroughUs")}</Pill>
            {canonical && (
              <Link
                href={`/programs/${canonical.slug}`}
                className="text-[13px] font-semibold text-white/80 underline underline-offset-4 hover:text-white"
              >
                {t("compareAll", { count: canonical.universityCount, title: canonical.title })}
              </Link>
            )}
          </div>
        </div>
      </div>

      {/* Content */}
      <div className={`${wrap} grid grid-cols-1 gap-[42px] py-[42px] lg:grid-cols-3`}>
        {/* Main */}
        <div className="space-y-[34px] lg:col-span-2">
          {/* Fees */}
          <section>
            <h2 className="flex items-center gap-[8px] border-b border-black/10 pb-[10px] text-[19px] font-bold">
              <Wallet size={18} className="text-[#285b50]" /> {t("fees")}
            </h2>
            <div className="mt-[10px]">
              <Fact
                label={t("totalFee")}
                value={formatUsd(fee.total, fee.currency)}
              />
              <Fact
                label={t("perYear")}
                value={formatUsd(fee.per_year, fee.currency)}
              />
              {fee.notes && <p className="mt-[10px] text-[12px] italic text-black/50">{fee.notes}</p>}
              {!hasFees && (
                <p className="py-[12px] text-[13px] text-black/40">{t("feeComingSoon")}</p>
              )}
            </div>
          </section>

          {/* Requirements */}
          <section>
            <h2 className="flex items-center gap-[8px] border-b border-black/10 pb-[10px] text-[19px] font-bold">
              <BadgeCheck size={18} className="text-[#285b50]" /> {t("entryRequirements")}
            </h2>
            {reqs.general ? (
              <p className="mt-[16px] text-[15px] leading-relaxed text-black/75">{reqs.general}</p>
            ) : (
              <div className="mt-[16px] space-y-0">
                <Fact label={t("englishRequirement")} value={reqs.english_requirement} />
                <Fact label={t("aLevels")} value={reqs.a_level} />
                <Fact label={t("ib")} value={reqs.ib} />
                <Fact label={t("otherQualifications")} value={reqs.other_qualifications} />
                <Fact label={t("previousEducation")} value={reqs.previous_education} />
                <Fact label={t("foundation")} value={reqs.foundation} />
                <Fact label={t("diplomaPathway")} value={reqs.diploma_pathway} />
                {!hasReqs && <p className="py-[12px] text-[13px] text-black/40">{t("notYetAvailable")}</p>}
              </div>
            )}
          </section>
        </div>

        {/* Sidebar */}
        <div className="space-y-[16px]">
          <div className="border border-black/10 bg-[#f5efeb] p-[21px]">
            <p className="flex items-center gap-[6px] text-[12px] font-bold uppercase tracking-[.08em] text-black/50">
              <ShieldCheck size={14} /> {t("accreditation")}
            </p>
            <p className="mt-[8px] text-[15px] font-semibold">{prog.accreditation.mqa_status ?? t("unknown")}</p>
          </div>

          <div className="border border-black/10 bg-[#f5efeb] p-[21px]">
            <p className="text-[12px] font-bold uppercase tracking-[.08em] text-black/50">{t("dataConfidence")}</p>
            <p className="mt-[8px] text-[15px] font-semibold capitalize">{prog.confidence}</p>
          </div>

          <div className="border border-black/10 bg-[#285b50] p-[21px] text-white">
            <p className="text-[12px] font-bold uppercase tracking-[.08em] text-white/60">{t("needHelpApplying")}</p>
            <p className="mt-[8px] text-[13px] leading-relaxed text-white/80">
              {t("needHelpBody")}
            </p>
            <div className="mt-[16px]">
              <Pill white>{t("contactUs")}</Pill>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
