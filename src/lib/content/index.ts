import { cache } from "react";
import type { ContentSource } from "./types";

export type * from "./types";

/**
 * Set CONTENT_API_URL to read from the content API and render detail pages on
 * first visit. Leave it unset to use public/data and prerender everything.
 */
export const usingApi = Boolean(process.env.CONTENT_API_URL);

async function source(): Promise<ContentSource> {
  return usingApi ? (await import("./api")).apiContent : (await import("./files")).fileContent;
}

export const getInstitutions = cache(async () => (await source()).getInstitutions());
export const getUniversity = cache(async (slug: string) => (await source()).getUniversity(slug));
export const getProgramme = cache(async (slug: string, level: string, programme: string) =>
  (await source()).getProgramme(slug, level, programme)
);
export const getDerived = cache(async () => (await source()).getDerived());
export const getCatalog = cache(async () => (await source()).getCatalog());
export const getCatalogProgram = cache(async (slug: string) => (await source()).getCatalogProgram(slug));
export const getBlogPosts = cache(async () => (await source()).getBlogPosts());
export const getBlogPost = cache(async (slug: string) => (await source()).getBlogPost(slug));
export const getLanguageCentreIndex = cache(async () => (await source()).getLanguageCentreIndex());
export const getLanguageCentres = cache(async () => (await source()).getLanguageCentres());
export const getLanguageCentre = cache(async (slug: string) => (await source()).getLanguageCentre(slug));
