// What a subject-area page shows beyond the list of majors: each major's fee range,
// and the universities that teach anything in the area. Both come from the
// programme's offerings, so the page fetches each programme once (cached by Next).
import { getCatalogProgram, getInstitutions } from "@/lib/content";
import { formatUsdRange } from "@/lib/fees";
import { UNIVERSITY_LOGOS, UNIVERSITY_PHOTOS } from "@/lib/university-images";
import type { CanonicalProgramSummary } from "@/lib/program-catalog";

export type AreaProgram = {
  slug: string;
  title: string;
  levels: string[];
  universityCount: number;
  /** Fee per year, in USD. Null when no confirmed fee exists, so it is left blank. */
  fee: string | null;
};

export type AreaUniversity = {
  slug: string;
  name: string;
  city: string | null;
  logo: string | null;
  /** A real campus photo, when we have one. */
  photo: string | null;
  /** How many of the area's majors it teaches. */
  count: number;
};

const CONCURRENCY = 10;

async function inBatches<T, R>(items: T[], run: (item: T) => Promise<R>): Promise<R[]> {
  const results: R[] = [];
  for (let i = 0; i < items.length; i += CONCURRENCY) {
    results.push(...(await Promise.all(items.slice(i, i + CONCURRENCY).map(run))));
  }
  return results;
}

export async function loadAreaData(summaries: CanonicalProgramSummary[], locale: string) {
  const [details, institutions] = await Promise.all([
    inBatches(summaries, (p) => getCatalogProgram(p.slug)),
    getInstitutions(),
  ]);
  const institution = new Map(institutions.map((i) => [i.slug, i]));

  const universities = new Map<string, AreaUniversity>();
  const programs: AreaProgram[] = summaries.map((summary, index) => {
    const detail = details[index];
    for (const slug of new Set(detail?.offerings.map((o) => o.university_slug) ?? [])) {
      const known = institution.get(slug);
      const name =
        (locale === "ar" && known?.name_ar) || (locale === "zh" && known?.name_zh) || known?.name || slug;
      const entry = universities.get(slug) ?? { slug, name, city: known?.city ?? null, logo: UNIVERSITY_LOGOS[slug] ?? null, photo: UNIVERSITY_PHOTOS[slug] ?? null, count: 0 };
      entry.count += 1;
      universities.set(slug, entry);
    }
    const currency = detail?.offerings.find((o) => o.feeTotal || o.feePerYear)?.currency ?? "MYR";
    return {
      slug: summary.slug,
      title: summary.title,
      levels: summary.levels,
      universityCount: summary.universityCount,
      fee: formatUsdRange(summary.feePerYearMin, summary.feePerYearMax, currency),
    };
  });

  return {
    programs,
    universities: [...universities.values()].sort((a, b) => b.count - a.count || a.name.localeCompare(b.name)),
  };
}
