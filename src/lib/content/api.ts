import type { ContentSource } from "./types";
import { isSlug } from "./slug";

// Client for the content API in api/. Server-side only: the key must never
// reach the browser.

const REVALIDATE_SECONDS = 86_400;
const TIMEOUT_MS = 10_000;

/** 404 means "no such record". Every other failure throws, so Next.js never
 *  caches an outage as a missing page. */
async function request<T>(path: string): Promise<T | null> {
  const base = process.env.CONTENT_API_URL;
  const key = process.env.CONTENT_API_KEY;
  if (!base || !key) throw new Error("Set CONTENT_API_URL and CONTENT_API_KEY (see api/README.md)");
  const response = await fetch(`${base.replace(/\/$/, "")}${path}`, {
    headers: { "x-api-key": key },
    signal: AbortSignal.timeout(TIMEOUT_MS),
    next: { revalidate: REVALIDATE_SECONDS },
  });
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`Content API ${response.status} for ${path}`);
  return (await response.json()) as T;
}

async function required<T>(path: string): Promise<T> {
  const body = await request<T>(path);
  if (body === null) throw new Error(`Content API has no data at ${path}. Has the import run?`);
  return body;
}

const bySlug = async <T>(prefix: string, slug: string) => (isSlug(slug) ? request<T>(`${prefix}/${slug}`) : null);

export const apiContent: ContentSource = {
  getInstitutions: async () => (await required<{ institutions: never[] }>("/v1/institutions")).institutions,
  getUniversity: (slug) => bySlug("/v1/universities", slug),
  getProgramme: async (slug, level, programme) =>
    [slug, level, programme].every(isSlug)
      ? request(`/v1/universities/${slug}/programmes/${level}/${programme}`)
      : null,
  getDerived: () => required("/v1/derived"),
  getCatalog: () => required("/v1/programmes"),
  getCatalogProgram: (slug) => bySlug("/v1/programmes", slug),
  getBlogPosts: async () => (await required<{ posts: never[] }>("/v1/blog")).posts,
  getBlogPost: (slug) => bySlug("/v1/blog", slug),
  getLanguageCentreIndex: async () =>
    (await required<{ centres: never[] }>("/v1/language-centres/index")).centres,
  getLanguageCentres: async () => (await required<{ centres: never[] }>("/v1/language-centres")).centres,
  getLanguageCentre: (slug) => bySlug("/v1/language-centres", slug),
};
