// Data coverage for the admin page, read live from the content API (no cache).
// Server-side only: the API key must never reach the browser.

export const FIELDS = ["basics", "fee", "requirements", "english", "mqa"] as const;
export type Field = (typeof FIELDS)[number];

export type UniversityCoverage = {
  slug: string;
  name: string;
  abbr: string | null;
  type: string | null;
  state: string | null;
  website: string | null;
  programmes: number;
  complete_programmes: number;
  have: Record<Field, number>;
  fee_third_party: number;
  fee_odd: number;
  requirements_general: number;
  no_detail: number;
  percent: number;
};

export type ProgrammeCoverage = {
  slug: string;
  level: string;
  name: string;
  detail: boolean;
  basics: boolean;
  fee: "official" | "third_party" | "none";
  fee_odd: boolean;
  requirements: "specific" | "general" | "none";
  english: boolean;
  mqa: boolean;
};

async function get<T>(path: string): Promise<T | null> {
  const base = process.env.CONTENT_API_URL;
  const key = process.env.CONTENT_API_KEY;
  if (!base || !key) throw new Error("Set CONTENT_API_URL and CONTENT_API_KEY (see api/README.md)");
  const response = await fetch(`${base.replace(/\/$/, "")}${path}`, {
    headers: { "x-api-key": key },
    signal: AbortSignal.timeout(15_000),
    cache: "no-store",
  });
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`Content API ${response.status} for ${path}`);
  return (await response.json()) as T;
}

export async function getCoverageSummary(): Promise<UniversityCoverage[]> {
  return (await get<{ universities: UniversityCoverage[] }>("/v1/coverage"))?.universities ?? [];
}

export async function getUniversityCoverage(slug: string) {
  if (!/^[A-Za-z0-9][A-Za-z0-9_-]{0,199}$/.test(slug)) return null;
  return get<{ university: UniversityCoverage; programmes: ProgrammeCoverage[] }>(`/v1/coverage/${slug}`);
}
