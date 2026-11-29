import { getTranslations, setRequestLocale } from "next-intl/server";
import { afterHeading, ClosingBlock, h2, section, surface, TallPhoto } from "@/components/home/ui";
import { wrap } from "@/components/marketing-ui";
import { routing } from "@/i18n/routing";
import { editorial } from "@/lib/editorial";

// Stock photos (Unsplash), decorative only.
const PHOTOS = ["photo-1570897234456-a6d0a709574f", "photo-1741699427768-fbb97fc21425", "photo-1621376225372-c86f16f47a09", "photo-1603764377193-75b991876878"];

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export default async function AboutPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("about");
  const tCommon = await getTranslations("common");
  const type = editorial(locale);
  const mission = t.raw("mission.items") as Array<{ title: string; desc: string }>;

  return (
    <div className={`${type.body} bg-white font-sans text-ink`}>
      <section className="pb-[88px] pt-[140px] md:pb-[144px] md:pt-[200px]">
        <div className={wrap}>
          <div className="mx-auto max-w-[900px] text-center">
            <h1 className={`${type.title} text-[48px] leading-[1.08] md:text-[80px]`}>{type.join(t("hero.titleLine1"), t("hero.titleLine2"))}</h1>
            <p className="mx-auto mt-8 max-w-[520px] text-[16px] leading-[1.7] text-black/60 md:text-[17px]">{t("hero.subtitle")}</p>
          </div>
          {/* Every second photo sits lower, so the row has room to breathe. */}
          <div className="mt-16 grid grid-cols-2 items-start gap-3 pb-10 md:mt-24 md:grid-cols-4 md:gap-6" aria-hidden>
            {PHOTOS.map((id, i) => (
              <TallPhoto key={id} id={id} className={i % 2 ? "translate-y-10" : ""} />
            ))}
          </div>
        </div>
      </section>

      <section className={`${section} ${surface}`}>
        <div className={`${wrap} grid gap-10 lg:grid-cols-[1fr_1.4fr] lg:gap-24`}>
          <h2 className={`${type.title} ${h2}`}>{t("story.title")}</h2>
          <div>
            <p className={`${type.title} text-[24px] leading-[1.5] md:text-[30px]`}>{t("story.p1")}</p>
            <div className="mt-10 grid gap-8 text-[16px] leading-[1.8] text-black/60 md:grid-cols-2">
              <p>{t("story.p2")}</p>
              <p>{t("story.p3")}</p>
            </div>
          </div>
        </div>
      </section>

      <section className={section}>
        <div className={wrap}>
          <h2 className={`${type.title} ${h2} text-center`}>{t("mission.title")}</h2>
          <div className={`${afterHeading} grid gap-5 md:grid-cols-3 md:gap-6`}>
            {mission.map((item, i) => (
              <div key={item.title} className="flex flex-col rounded-[24px] bg-[#f4f4f2] p-8 md:min-h-[300px] md:p-10">
                <span className={`${type.title} text-[52px] leading-none text-brand`}>{i + 1}</span>
                <h3 className={`${type.title} mt-12 text-[30px] leading-tight md:mt-auto`}>{item.title}</h3>
                <p className="mt-4 text-[16px] leading-[1.75] text-black/60">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <ClosingBlock className={type.title} title={type.join(t("cta.titleLine1"), t("cta.titleLine2"))} button={tCommon("talkToUs")} />
    </div>
  );
}
