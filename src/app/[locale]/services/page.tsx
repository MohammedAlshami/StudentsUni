import { Check } from "lucide-react";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { afterHeading, Button, ClosingBlock, h2, section, surface, TallPhoto } from "@/components/home/ui";
import { wrap } from "@/components/marketing-ui";
import { routing } from "@/i18n/routing";
import { editorial } from "@/lib/editorial";

// Stock photos (Unsplash), decorative only.
const PHOTOS = ["photo-1573325431041-d3e7d5d67139", "photo-1526781480235-d79b4866aa9c"];

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export default async function ServicesPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("services");
  const type = editorial(locale);
  const services = t.raw("items") as Array<{ title: string; description: string; steps: string[] }>;
  const process = t.raw("process.steps") as Array<{ title: string; desc: string }>;

  return (
    <div className={`${type.body} bg-white font-sans text-ink`}>
      <section className="pb-[88px] pt-[140px] md:pb-[144px] md:pt-[184px]">
        <div className={`${wrap} grid items-center gap-16 lg:grid-cols-2 lg:gap-24`}>
          <div>
            <h1 className={`${type.title} text-[52px] leading-[1.05] md:text-[88px]`}>{t("header.title")}</h1>
            <p className="mt-8 max-w-[460px] text-[17px] leading-[1.75] text-black/60 md:text-[18px]">{t("header.subtitle")}</p>
            <div className="mt-10">
              <Button href="/contact">{t("cta.button")}</Button>
            </div>
          </div>
          <div className="grid grid-cols-2 items-start gap-3 pb-10 md:gap-6" aria-hidden>
            {PHOTOS.map((id, i) => (
              <TallPhoto key={id} id={id} className={i ? "translate-y-10" : ""} />
            ))}
          </div>
        </div>
      </section>

      <section className={`${section} ${surface}`}>
        <div className={`${wrap} grid gap-5 md:grid-cols-2 md:gap-6 lg:grid-cols-3`}>
          {services.map((service) => (
            <article key={service.title} className="flex flex-col rounded-[24px] bg-white p-8 md:p-10">
              <h2 className={`${type.title} text-[28px] leading-tight`}>{service.title}</h2>
              <p className="mb-10 mt-5 text-[15px] leading-[1.8] text-black/60">{service.description}</p>
              <ol className="mt-auto space-y-4">
                {service.steps.map((step) => (
                  <li key={step} className="flex items-center gap-3.5 text-[15px] font-medium">
                    <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-brand text-white">
                      <Check size={14} aria-hidden />
                    </span>
                    {step}
                  </li>
                ))}
              </ol>
            </article>
          ))}
        </div>
      </section>

      <section className={`${section} bg-brand text-white`}>
        <div className={wrap}>
          <h2 className={`${type.title} ${h2} text-center`}>{t("process.title")}</h2>
          <ol className={`${afterHeading} grid gap-12 text-center sm:grid-cols-2 lg:grid-cols-4 lg:gap-8`}>
            {process.map((step, i) => (
              <li key={step.title}>
                <span className={`${type.title} mx-auto grid h-20 w-20 place-items-center rounded-full bg-white text-[32px] text-brand`}>{i + 1}</span>
                <h3 className={`${type.title} mt-8 text-[26px]`}>{step.title}</h3>
                <p className="mx-auto mt-3 max-w-[240px] text-[15px] leading-[1.75] text-white/75">{step.desc}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <ClosingBlock className={type.title} title={t("cta.text")} button={t("cta.button")} />
    </div>
  );
}
