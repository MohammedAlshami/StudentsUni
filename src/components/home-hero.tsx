import { ArrowRight, Play } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { Link } from "@/i18n/navigation";
import { wrap } from "@/components/marketing-ui";
import { editorial } from "@/lib/editorial";
import { UNIVERSITY_LOGOS } from "@/lib/university-images";

const photo = (id: string, width: number, height: number, extra = "") =>
  `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${width}&h=${height}&q=80${extra}`;

// Stock photos (Unsplash). Decorative only: these people are not our students.
const FACES = ["photo-1749700332258-775b1b6b9cd5", "photo-1492462543947-040389c4a66c", "photo-1752650733356-f4cf951a3623", "photo-1531750026848-8ada78f641c2"];
// Tall 2:3 originals, requested by width only and shown at that shape: no cropping.
const TILES = ["photo-1618355776464-8666794d2520", "photo-1759852692971-a2abc6799cbd", "photo-1496317899792-9d7dbcd928a1", "photo-1721441933143-643398bed6f6", "photo-1770223914355-76a1f1c8f6fc", "photo-1760062744828-64801c56a039"];
const LOGO_SLUGS = ["um", "ukm", "usm", "upm", "utm", "taylors", "apu"];

export async function HomeHero({ locale, universities }: { locale: string; universities: number }) {
  const t = await getTranslations("home.hero");
  const type = editorial(locale);
  // Capped by screen height too, so the whole hero fits on one desktop screen.
  const headlineSize = locale === "en" ? "text-[clamp(min(62px,16.5vw),10.5vw,168px)]" : "text-[clamp(48px,8vw,128px)]";

  return (
    <section className={`${type.body} bg-white pt-[128px] text-ink md:pt-[168px]`}>
      <div className="flex items-center justify-center gap-5">
        <p>
          <span className="block text-[16px] font-semibold text-brand">{universities}</span>
          <span className="block text-[11px] text-black/50">{t("universitiesLabel")}</span>
        </p>
        <div className="flex" aria-hidden>
          {FACES.map((id) => (
            <img key={id} src={photo(id, 120, 120, "&crop=faces")} alt="" className="-ms-2.5 h-10 w-10 rounded-full border-2 border-white object-cover first:ms-0" />
          ))}
        </div>
        <Link href="/universities" aria-label={t("seeUniversities")} className="text-brand">
          <ArrowRight size={22} className="rtl:rotate-180" />
        </Link>
      </div>
      <p className="mx-auto mt-8 max-w-[480px] px-6 text-center text-[16px] leading-[1.65] md:text-[17px]">{t("subtitle")}</p>

      <div className="relative mx-auto mt-10 w-fit px-4 md:mt-12">
        <h1 className={`${type.headline} ${headlineSize}`}>
          <span className="block text-center md:pe-[1.7em] md:text-start">{t("titleLine1")}</span>
          <span className="flex items-center justify-center gap-8 md:justify-end">
            <span className={`${type.body} hidden items-center gap-2.5 text-[14px] font-normal normal-case leading-5 tracking-normal md:flex`}>
              <Link href="/universities" className="whitespace-nowrap rounded-full bg-brand px-7 py-4 text-white">{t("getStarted")}</Link>
              <Link href="/services" aria-label={t("howWeHelp")} className="grid h-[52px] w-[52px] place-items-center rounded-full bg-brand text-white">
                <Play size={16} fill="currentColor" className="rtl:rotate-180" />
              </Link>
            </span>
            {t("titleLine2")}
          </span>
        </h1>
        {/* Sits beside the first line, centred on it. */}
        <p className="absolute end-0 top-1/4 hidden -translate-y-1/2 whitespace-nowrap rounded-full bg-[#f4f4f2] px-6 py-3 text-[14px] font-medium lg:block">
          {t("tag")}
        </p>
      </div>
      <div className="mt-8 text-center md:hidden">
        <Link href="/universities" className="inline-block rounded-full bg-brand px-7 py-3 text-[14px] text-white">{t("getStarted")}</Link>
      </div>

      <div className="flex flex-wrap items-center justify-center gap-x-16 gap-y-7 px-6 py-14 opacity-50 grayscale md:py-24">
        {LOGO_SLUGS.filter((slug) => UNIVERSITY_LOGOS[slug]).map((slug) => (
          <img key={slug} src={UNIVERSITY_LOGOS[slug]} alt={slug.toUpperCase()} className="h-9 max-w-[130px] object-contain" />
        ))}
      </div>
      <div className={`${wrap} grid grid-cols-2 items-start gap-3 sm:grid-cols-3 md:gap-5 lg:grid-cols-6`} aria-hidden>
        {TILES.map((id) => (
          <img key={id} src={`https://images.unsplash.com/${id}?auto=format&w=600&q=80`} alt="" width={600} height={900} className="h-auto w-full rounded-[20px]" />
        ))}
      </div>
    </section>
  );
}
