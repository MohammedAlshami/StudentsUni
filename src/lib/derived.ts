import { normalizeProgramsList, type UniversitySource } from "@/lib/university-detail";
import { getUniversityStats, type UniversityStats } from "@/lib/university-stats";

// Site-wide totals that need every university. They are computed from local
// files in file mode, and precomputed at import time for the API.

export const FIELD_KEYWORDS = [
  "business", "science", "engineering", "comput", "medic", "education", "design", "law",
  "account", "psycholog", "architect", "hospitality", "communicat", "islamic", "health", "social",
] as const;

export type Derived = {
  universityStats: Record<string, UniversityStats>;
  fieldCounts: Record<string, number>;
};

export function computeDerived(sources: UniversitySource[]): Derived {
  const universityStats: Record<string, UniversityStats> = {};
  const fieldCounts: Record<string, number> = Object.fromEntries(FIELD_KEYWORDS.map((k) => [k, 0]));

  for (const source of sources) {
    universityStats[source.slug] = getUniversityStats(source);
    for (const { index } of source.levels) {
      for (const prog of normalizeProgramsList(index)) {
        if (typeof prog === "string") continue;
        const field = String(prog.field ?? "").toLowerCase();
        if (!field) continue;
        for (const keyword of FIELD_KEYWORDS) {
          if (field.includes(keyword)) fieldCounts[keyword]++;
        }
      }
    }
  }

  return { universityStats, fieldCounts };
}
