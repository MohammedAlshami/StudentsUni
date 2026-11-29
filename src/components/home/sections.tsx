// Home page sections below the hero. They share type, colour, corners and rules
// (see ui.tsx), and each has its own layout.
import { ArrowUpRight, Check, Plus } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { wrap } from "@/components/marketing-ui";
import { Link } from "@/i18n/navigation";
import type { BlogPostSummary, Institution, LanguageCentreSummary } from "@/lib/content";
import { FIELD_KEYWORDS } from "@/lib/derived";
import { editorial } from "@/lib/editorial";
import { getLanguageCentreImage } from "@/lib/language-centre-images";
import { UNIVERSITY_PHOTOS } from "@/lib/university-images";
import { afterHeading, Button, ClosingBlock, h2, SectionHeading, section, surface } from "./ui";

type Props = { locale: string };

export async function Universities({ locale, items }: Props & { items: Institution[] }) {
  const t = await getTranslations("home.featured");
  const tCommon = await getTranslations("common");
  const type = editorial(locale);
  const name = (u: Institution) => (locale === "ar" ? u.name_ar : locale === "zh" ? u.name_zh : u.name) || u.name;
  const kind = (value: string) => (tCommon.has(`institutionTypes.${value}`) ? tCommon(`institutionTypes.${value}`) : value);

  return (
    <section className={section}>
      <div className={wrap}>
        <SectionHeading className={type.title} title={t("label")} action={{ href: "/universities", label: t("cta") }} />
        <div className={`${afterHeading} grid gap-x-6 gap-y-14 sm:grid-cols-2 lg:grid-cols-3`}>
          {items.map((u) => (
            <Link key={u.slug} href={`/universities/${u.slug}`} className="group block">
              <div className="overflow-hidden rounded-[20px]">
                <img src={UNIVERSITY_PHOTOS[u.slug]} alt="" className="aspect-[4/3] w-full object-cover transition-transform duration-500 group-hover:scale-[1.04]" />
              </div>
              <h3 className={`${type.title} mt-6 text-[24px] leading-[1.25] group-hover:text-brand`}>{name(u)}</h3>
              <p className="mt-2 text-[14px] text-black/55">{[kind(u.type), u.state].filter(Boolean).join(" · ")}</p>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}

export async function Steps({ locale }: Props) {
  const t = await getTranslations("home.howWeHelp");
  const type = editorial(locale);
  const steps = t.raw("steps") as Array<{ title: string; desc: string; action: string }>;
  const links = ["/universities", "/contact", "/contact"];

  return (
    <section className={`${section} ${surface}`}>
      <div className={wrap}>
        <SectionHeading onSurface className={type.title} title={type.join(t("titleLine1"), t("titleLine2"))} action={{ href: "/contact", label: t("cta") }} />
        <ol className={`${afterHeading} grid gap-5 md:grid-cols-3 md:gap-6`}>
          {steps.map((step, i) => (
            <li key={step.title} className="flex flex-col items-start rounded-[24px] bg-white p-8 md:p-10">
              <span className={`${type.title} text-[52px] leading-none text-brand`}>{i + 1}</span>
              <h3 className={`${type.title} mt-12 text-[26px] leading-tight`}>{step.title}</h3>
              <p className="mb-8 mt-4 text-[15px] leading-[1.75] text-black/60">{step.desc}</p>
              <Link href={links[i]} className="mt-auto inline-flex items-center gap-1.5 text-[15px] font-medium text-brand hover:underline">
                {step.action} <ArrowUpRight size={15} className="rtl:-rotate-90" />
              </Link>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

export async function Fields({ locale, counts }: Props & { counts: Record<string, number> }) {
  const t = await getTranslations("home.fields");
  const type = editorial(locale);

  return (
    <section className={section}>
      <div className={wrap}>
        <SectionHeading className={type.title} title={t("label")} action={{ href: "/programs", label: t("cta") }} />
        <ul className={`${afterHeading} grid gap-3 md:grid-cols-2 md:gap-4`}>
          {FIELD_KEYWORDS.map((keyword) => (
            <li key={keyword} className="min-w-0">
              <Link href={`/programs?q=${keyword}`} className="group flex h-full items-center gap-3 rounded-[20px] bg-[#f4f4f2] py-5 pe-4 ps-5 md:gap-4 md:pe-5 md:ps-7 transition-colors hover:bg-brand-dark hover:text-white">
                <span className={`${type.title} min-w-0 text-[19px] leading-snug md:text-[24px]`}>{t(`categories.${keyword}`)}</span>
                <span className="ms-auto shrink-0 text-end text-[13px] text-black/50 group-hover:text-white/70 md:text-[14px]">
                  {counts[keyword] ?? 0} <span className="block sm:inline">{t("programmesSuffix")}</span>
                </span>
                <span className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-white text-ink">
                  <ArrowUpRight size={16} className="rtl:-rotate-90" />
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

export async function LanguageCentres({ locale, items }: Props & { items: LanguageCentreSummary[] }) {
  const t = await getTranslations("home.englishInstitutes");
  const type = editorial(locale);

  return (
    <section className={`${section} ${surface}`}>
      <div className={wrap}>
        <SectionHeading onSurface className={type.title} title={type.join(t("titleLine1"), t("titleLine2"))} action={{ href: "/language-centres", label: t("viewAll") }} />
        <div className={`${afterHeading} grid gap-5 sm:grid-cols-2 md:gap-6 lg:grid-cols-3`}>
          {items.map((centre) => {
            const image = getLanguageCentreImage(centre.slug);
            return (
              <Link key={centre.slug} href={`/language-centres/${centre.slug}`} className="group flex items-center gap-3 rounded-[24px] bg-white p-4 md:gap-5 md:p-5">
                {/* Contained, not cropped: these are a mix of logos and posters. */}
                <span className="grid h-[88px] w-[96px] shrink-0 place-items-center md:h-[104px] md:w-[132px] overflow-hidden rounded-[14px]">
                  <img src={image ?? "/brand/icon.png"} alt="" className="max-h-full max-w-full object-contain" />
                </span>
                <span className="min-w-0">
                  <span className={`${type.title} block text-[19px] leading-[1.3] [overflow-wrap:anywhere] group-hover:text-brand md:text-[21px]`}>{(locale === "ar" && centre.name_ar) || centre.name}</span>
                  {centre.city && <span className="mt-2 block text-[14px] text-black/55"><bdi>{centre.city}</bdi></span>}
                </span>
              </Link>
            );
          })}
        </div>
      </div>
    </section>
  );
}

export async function Why({ locale }: Props) {
  const t = await getTranslations("home.why");
  const tCommon = await getTranslations("common");
  const type = editorial(locale);
  const photos = ["photo-1624727828618-ee42ef2ec5cf", "photo-1721441932880-c5696039028e"];

  return (
    <section className={section}>
      <div className={`${wrap} grid items-center gap-12 lg:grid-cols-2 lg:gap-24`}>
        <div className="grid grid-cols-2 items-start gap-5 pb-10">
          {photos.map((id, i) => (
            <img key={id} src={`https://images.unsplash.com/${id}?auto=format&w=700&q=80`} alt="" width={700} height={1050} loading="lazy" className={`h-auto w-full rounded-[20px] ${i ? "translate-y-10" : ""}`} />
          ))}
        </div>
        <div>
          <h2 className={`${type.title} ${h2}`}>{t("title")}</h2>
          <p className="mt-8 max-w-[520px] text-[16px] leading-[1.8] text-black/60">{t("desc")}</p>
          <ul className="my-10 space-y-5">
            {[t("bullet1"), t("bullet2")].map((text) => (
              <li key={text} className="flex items-center gap-4 text-[16px] font-medium">
                <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand text-white">
                  <Check size={16} />
                </span>
                {text}
              </li>
            ))}
          </ul>
          <Button href="/contact">{tCommon("talkToUs")}</Button>
        </div>
      </div>
    </section>
  );
}

export async function Story({ locale }: Props) {
  const t = await getTranslations("home.stories");
  const type = editorial(locale);

  return (
    <section className={`${section} ${surface}`}>
      <figure className={`${wrap} text-center`}>
        <blockquote className={`${type.title} mx-auto max-w-[900px] text-[28px] leading-[1.45] md:text-[40px]`}>&ldquo;{t("quote")}&rdquo;</blockquote>
        <figcaption className="mt-10 text-[15px]">
          <span className="font-semibold">{t("author")}</span>
          <span className="ms-3 text-black/50">{t("role")}</span>
        </figcaption>
      </figure>
    </section>
  );
}

export async function Articles({ locale, posts }: Props & { posts: BlogPostSummary[] }) {
  const t = await getTranslations("home.blog");
  const type = editorial(locale);
  const dateLocale = { en: "en-MY", ar: "ar", zh: "zh-CN" }[locale] ?? "en-MY";

  return (
    <section className={section}>
      <div className={wrap}>
        <SectionHeading className={type.title} title={t("label")} action={{ href: "/blog", label: t("cta") }} />
        <div className={`${afterHeading} grid gap-x-6 gap-y-14 md:grid-cols-3`}>
          {posts.map((post) => (
            <Link key={post.slug} href={`/blog/${post.slug}`} className="group block">
              <div className="overflow-hidden rounded-[20px]">
                <img src={post.coverImage} alt="" loading="lazy" className="aspect-[4/3] w-full object-cover transition-transform duration-500 group-hover:scale-[1.04]" />
              </div>
              <p className="mt-6 text-[14px] font-medium text-brand">{post.category}</p>
              <h3 dir="auto" className={`${type.title} mt-3 text-[24px] leading-[1.3] group-hover:underline`}>{post.title}</h3>
              <p className="mt-4 text-[14px] text-black/55">
                {new Date(post.date).toLocaleDateString(dateLocale, { day: "numeric", month: "short", year: "numeric" })} · {t("readTime", { min: post.readTimeMin })}
              </p>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}

export async function Questions({ locale }: Props) {
  const t = await getTranslations("home.faq");
  const type = editorial(locale);
  const items = t.raw("items") as Array<{ q: string; a: string }>;

  return (
    <section className={`${section} ${surface}`}>
      <div className={`${wrap} grid gap-10 lg:grid-cols-[1fr_1.6fr] lg:gap-24`}>
        <h2 className={`${type.title} ${h2}`}>{t("label")}</h2>
        <div className="space-y-4">
          {items.map((item) => (
            <details key={item.q} className="group rounded-[20px] bg-white px-7 md:px-9">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-6 py-7 [&::-webkit-details-marker]:hidden">
                <span className={`${type.title} text-[20px] leading-snug md:text-[22px]`}>{item.q}</span>
                <Plus size={20} className="shrink-0 text-brand transition-transform group-open:rotate-45" />
              </summary>
              <p className="max-w-[620px] pb-8 text-[16px] leading-[1.8] text-black/60">{item.a}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}

export async function Closing({ locale }: Props) {
  const t = await getTranslations("home.cta");
  const tCommon = await getTranslations("common");
  const type = editorial(locale);

  return <ClosingBlock className={type.title} title={type.join(t("titleLine1"), t("titleLine2"))} button={tCommon("talkToUs")} />;
}
