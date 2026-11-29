import { setRequestLocale } from "next-intl/server";
import { HomeHero } from "@/components/home-hero";
import { Articles, Closing, Fields, LanguageCentres, Questions, Steps, Story, Universities, Why } from "@/components/home/sections";
import { routing } from "@/i18n/routing";
import { getBlogPosts, getDerived, getInstitutions, getLanguageCentreIndex, type Institution, type LanguageCentreSummary } from "@/lib/content";
import { editorial } from "@/lib/editorial";
import { FEATURED_LANGUAGE_CENTRE_SLUGS } from "@/lib/language-centre-images";
import { FEATURED_UNIVERSITY_SLUGS } from "@/lib/university-images";

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

/** The records for a curated list of slugs, in that order. */
function pick<T extends { slug: string }>(slugs: string[], records: T[]): T[] {
  const bySlug = new Map(records.map((record) => [record.slug, record]));
  return slugs.map((slug) => bySlug.get(slug)).filter((record): record is T => Boolean(record));
}

export default async function Home({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const [institutions, posts, { fieldCounts }, centres] = await Promise.all([
    getInstitutions(),
    getBlogPosts(),
    getDerived(),
    getLanguageCentreIndex(),
  ]);

  return (
    <main className={`${editorial(locale).body} overflow-x-hidden bg-white font-sans text-ink`}>
      <HomeHero locale={locale} universities={institutions.length} />
      <Universities locale={locale} items={pick<Institution>(FEATURED_UNIVERSITY_SLUGS, institutions)} />
      <Steps locale={locale} />
      <Fields locale={locale} counts={fieldCounts} />
      <LanguageCentres locale={locale} items={pick<LanguageCentreSummary>(FEATURED_LANGUAGE_CENTRE_SLUGS, centres)} />
      <Why locale={locale} />
      <Story locale={locale} />
      <Articles locale={locale} posts={posts.slice(0, 3)} />
      <Questions locale={locale} />
      <Closing locale={locale} />
    </main>
  );
}
