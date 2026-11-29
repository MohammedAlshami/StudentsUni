import { cache } from "react";
import { apiContent } from "./api";

export type * from "./types";

// All content lives in MongoDB and is read through the API in api/.
export const getInstitutions = cache(apiContent.getInstitutions);
export const getUniversity = cache(apiContent.getUniversity);
export const getProgramme = cache(apiContent.getProgramme);
export const getDerived = cache(apiContent.getDerived);
export const getCatalog = cache(apiContent.getCatalog);
export const getCatalogProgram = cache(apiContent.getCatalogProgram);
export const getBlogPosts = cache(apiContent.getBlogPosts);
export const getBlogPost = cache(apiContent.getBlogPost);
export const getLanguageCentreIndex = cache(apiContent.getLanguageCentreIndex);
export const getLanguageCentres = cache(apiContent.getLanguageCentres);
export const getLanguageCentre = cache(apiContent.getLanguageCentre);
