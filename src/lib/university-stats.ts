import { normalizeProgramsList, loadProgramDetail, type UniversitySource } from "@/lib/university-detail";

export type UniversityStats = {
  totalPrograms: number;
  feeRange: { min: number; max: number; currency: string } | null;
};

const MAX_DETAIL_SCANNED = 80;

export function getUniversityStats(source: UniversitySource): UniversityStats {
  const { slug } = source;
  let totalPrograms = 0;
  let min = Infinity;
  let max = -Infinity;
  let currency = "MYR";
  let scanned = 0;

  outer: for (const { level, index, details } of source.levels) {
    const programs = normalizeProgramsList(index);
    totalPrograms += programs.length;

    for (const prog of programs) {
      if (scanned >= MAX_DETAIL_SCANNED) break outer;
      const detail = loadProgramDetail(slug, slug, level, prog, details);
      if (!detail.hasDetail) continue;
      scanned++;
      const fee = detail.fees.total;
      if (typeof fee === "number" && fee > 0) {
        currency = detail.fees.currency;
        if (fee < min) min = fee;
        if (fee > max) max = fee;
      }
    }
  }

  return {
    totalPrograms,
    feeRange: min === Infinity ? null : { min, max, currency },
  };
}
