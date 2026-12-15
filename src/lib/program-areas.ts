// The umbrella subject areas shown on /programs. The catalog's own `field` values
// are inconsistent (236 spellings, some are levels), so each programme is placed by
// its title first and its field second. The first matching rule wins.

export const PROGRAM_AREAS = [
  "foundation",
  "medical",
  "engineering",
  "computing",
  "business",
  "media",
  "law",
  "science",
  "education",
  "islamic",
  "social",
  "other",
] as const;

export type ProgramArea = (typeof PROGRAM_AREAS)[number];

const RULES: Array<[ProgramArea, RegExp]> = [
  ["foundation", /foundation|asasi|pre-?university|a-?level|stpm|matriculation/],
  ["law", /\blaw\b|\blaws\b|\blegal\b|jurisprudence|\bllb\b|\bllm\b|undang/],
  ["medical", /medic|perubatan|kesihatan|nurs|pharm|dent|health|physiotherap|biomedical|nutrition|dietet|radiograph|radiotherap|diagnostic imaging|radiolog|optometr|ophthal|ophtal|audiolog|clinical|periodont|psycholog|counsel|veterinar|occupational (safety|therapy)|midwif|surgery|cardiovascular/],
  ["education", /educat|pendidikan|teaching|\btesl\b|\btesol\b|pedagog|early childhood|childhood/],
  ["computing", /comput|komputer|software|information (tech|system)|\bit\b|\bict\b|cyber|data (science|analytic)|sains data|artificial|network|informatics|game|\bai\b|communication technology|information communication|blockchain|digital forensic|mobile development/],
  ["social", /social|sociolog|politic|public (admin|policy)|government|governance|international relations|hubungan antarabangsa|criminolog|criminal justice|history|strateg|pertahanan|defen[cs]e|translation|interpret|linguist|language|english|chinese|malay|humanit|liberal|leadership|anthropolog|geograph|literature|asean|asian|heritage|nationhood|southeast/],
  ["science", /biotech|biolog|genetic|agronom|agrotech|agropreneur|crop|herbal|bio ?resource|agricult|forest|aquacult|fisher|food|plantation/],
  ["engineering", /engineer|kejuruteraan|mechanic|electr|civil|chemical|architect|built environment|building|construction|surveying|planning|automotive|marine|maritime|nautical|aerospace|petroleum|oil|mining|materials|geomatics|mechatron|robotic|manufactur|telecommunication|polymer|industrial|energy|fuel|technolog/],
  ["business", /business|perniagaan|manage|pengurusan|account|perakaunan|financ|bank|market|econom|entrepreneur|technopreneur|hospitality|tourism|culinary|logistic|supply chain|rantaian bekalan|human resource|actuar|commerce|aviation|penerbangan|retail|events|audit|taxation|insurance|investment|corporate/],
  ["science", /science|sains|mathemat|statistic|physic|chemi|biolog|agricult|forest|environment|food|geolog|fisher|aquacult|plantation|ecology|conservation|earth|research/],
  ["media", /design|\bart|media|communicat|film|animation|multimedia|journalism|broadcast|creative|fashion|music|perform|visual|photograph|advertis|cinematic|drama|public relations|audio/],
  ["islamic", /islam|syariah|shariah|quran|sunnah|fiqh|usuluddin|dakwah|hadith|halal|arabic|muamalat/],
];

/** The area a canonical programme belongs to. */
export function programArea(title: string, field: string): ProgramArea {
  const text = `${title} ${field}`.toLowerCase();
  for (const [area, rule] of RULES) if (rule.test(text)) return area;
  return "other";
}

export function isProgramArea(value: string): value is ProgramArea {
  return (PROGRAM_AREAS as readonly string[]).includes(value);
}

// Labels that say nothing on their own, or are degree types rather than subjects.
const GENERIC_TITLE = /philosophy|sarjana|doktor|mphil|transfer|dual award|placement|continuing|^(science|business|management|arts|studies|general|technology|engineering)$/i;

const wordSet = (title: string) =>
  new Set(title.toLowerCase().split(/\s+/).map((word) => (word.length > 3 ? word.replace(/s$/, "") : word)));

/**
 * Up to `limit` well-known majors to preview an area. `titles` must already be
 * sorted by how widely each is offered. Near-duplicates ("Law" and "Laws",
 * "Early Childhood Education" and "Education Early Childhood Education") count once.
 */
export function pickExamples(area: ProgramArea, titles: string[], limit = 3): string[] {
  if (area === "other" || area === "foundation") return []; // their titles are too mixed to preview
  const chosen: Array<{ title: string; words: Set<string> }> = [];
  for (const title of titles) {
    if (chosen.length === limit) break;
    if (GENERIC_TITLE.test(title.trim())) continue;
    const words = wordSet(title);
    const same = chosen.some((c) => c.words.size === words.size && [...words].every((w) => c.words.has(w)));
    if (!same) chosen.push({ title, words });
  }
  return chosen.map((c) => c.title);
}
