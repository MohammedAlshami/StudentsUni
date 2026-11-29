// TEMPORARY: compare home hero drafts at /hero-preview?v=1 ... ?v=6.
// Delete this folder once one is chosen.
import { Link } from "@/i18n/navigation";
import { getDerived, getInstitutions } from "@/lib/content";
import { FONTS_URL, HEROES } from "./heroes";

export const metadata = { robots: { index: false } };

export default async function HeroPreview({ searchParams }: { searchParams: Promise<{ v?: string }> }) {
  const [{ v }, institutions, { universityStats }] = await Promise.all([searchParams, getInstitutions(), getDerived()]);
  const total = Object.values(universityStats).reduce((sum, s) => sum + s.totalPrograms, 0);
  const index = Math.min(Math.max(Number(v) || 1, 1), HEROES.length) - 1;
  const { Component } = HEROES[index];

  return (
    // Covers the site header and footer so each draft shows with its own.
    <div className="fixed inset-0 z-50 overflow-y-auto bg-white font-sans">
      <link rel="stylesheet" href={FONTS_URL} precedence="default" />
      <Component universities={institutions.length} programmes={`${(Math.floor(total / 100) * 100).toLocaleString("en-US")}+`} />
      <div className="fixed bottom-4 right-4 z-[60] flex gap-1 rounded-full bg-black p-1.5 text-[13px] text-white shadow-xl">
        {HEROES.map((hero, i) => (
          <Link key={hero.name} href={`/hero-preview?v=${i + 1}`} title={hero.name} className={`rounded-full px-3 py-1.5 ${i === index ? "bg-white font-semibold text-black" : "hover:bg-neutral-700"}`}>
            {i + 1}
            {i === index && ` · ${hero.name}`}
          </Link>
        ))}
      </div>
    </div>
  );
}
