export type ProgramLevelGroup =
  | "foundation"
  | "diploma"
  | "bachelor"
  | "master"
  | "phd"
  | "certificate"
  | "language"
  | "other";

export type ProgramOffering = {
  university: string;
  university_slug: string;
  level: string;
  level_group: ProgramLevelGroup;
  program_slug: string;
  name: string;
  duration: string | null;
  feeTotal: number | null;
  feePerYear: number | null;
  currency: string;
  mqaStatus: string | null;
};

export type CanonicalProgram = {
  slug: string;
  title: string;
  field: string;
  levels: ProgramLevelGroup[];
  offerings: ProgramOffering[];
  universityCount: number;
  feePerYearMin: number | null;
  feePerYearMax: number | null;
  feeTotalMin: number | null;
  feeTotalMax: number | null;
};

export type CanonicalProgramSummary = Omit<CanonicalProgram, "offerings">;

export const LEVEL_GROUP_ORDER: ProgramLevelGroup[] = [
  "foundation", "diploma", "bachelor", "master", "phd", "certificate", "language", "other",
];

export function sortOfferings(offerings: ProgramOffering[]): ProgramOffering[] {
  const levelRank = (g: ProgramLevelGroup) => {
    const i = LEVEL_GROUP_ORDER.indexOf(g);
    return i === -1 ? LEVEL_GROUP_ORDER.length : i;
  };
  return [...offerings].sort((a, b) => {
    const byLevel = levelRank(a.level_group) - levelRank(b.level_group);
    if (byLevel !== 0) return byLevel;
    const feeA = a.feePerYear ?? a.feeTotal ?? Number.POSITIVE_INFINITY;
    const feeB = b.feePerYear ?? b.feeTotal ?? Number.POSITIVE_INFINITY;
    return feeA - feeB;
  });
}