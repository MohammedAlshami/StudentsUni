import type { UniversitySource } from "@/lib/university-detail";
import type { CanonicalProgram, CanonicalProgramSummary } from "@/lib/program-catalog";
import type { LanguageCentre } from "@/lib/language-centres";
import type { Derived } from "@/lib/derived";

export type Institution = {
  slug: string;
  name: string;
  name_ar?: string;
  name_zh?: string;
  abbr: string;
  type: string;
  state: string | null;
  city: string | null;
};

export type LanguageCentreSummary = {
  slug: string;
  name: string;
  name_ar?: string;
  city?: string | null;
  logo?: string | null;
  description?: string | null;
  student_count?: number | null;
  course_count?: number;
  website?: string | null;
};

export type BlogPostSummary = {
  slug: string;
  title: string;
  category: string;
  tags: string[];
  coverImage: string;
  author: string;
  date: string;
  readTimeMin: number;
  excerpt: string;
};

export type BlogPost = BlogPostSummary & {
  intro: string[];
  sections: Array<{
    heading: string;
    paragraphs: string[];
    list?: string[];
    table?: { caption?: string; headers: string[]; rows: string[][] };
  }>;
  faqs?: Array<{ question: string; answer: string }>;
};

/** One programme: a university document cut down to a single index entry. */
export type ProgrammeSource = {
  university: UniversitySource;
  canonical: { slug: string; title: string; universityCount: number } | null;
};

export type ContentSource = {
  getInstitutions(): Promise<Institution[]>;
  getUniversity(slug: string): Promise<UniversitySource | null>;
  getProgramme(slug: string, level: string, programme: string): Promise<ProgrammeSource | null>;
  getDerived(): Promise<Derived>;
  getCatalog(): Promise<{ programs: CanonicalProgramSummary[]; universityCount: number }>;
  getCatalogProgram(slug: string): Promise<CanonicalProgram | null>;
  getBlogPosts(): Promise<BlogPostSummary[]>;
  getBlogPost(slug: string): Promise<BlogPost | null>;
  getLanguageCentreIndex(): Promise<LanguageCentreSummary[]>;
  getLanguageCentres(): Promise<LanguageCentre[]>;
  getLanguageCentre(slug: string): Promise<LanguageCentre | null>;
};
