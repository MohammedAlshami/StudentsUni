"use client";

import { useEffect, useMemo, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { Search, X } from "lucide-react";
import { loadUniversity, signOut } from "@/app/[locale]/admin/actions";
import { FIELDS, type Field, type ProgrammeCoverage, type UniversityCoverage } from "@/lib/admin/coverage";

const LABEL: Record<Field, string> = {
  basics: "Duration, mode & intakes",
  fee: "Official fee",
  requirements: "Programme requirements",
  english: "English requirement",
  mqa: "MQA code",
};
const TYPES = [
  ["all", "All"],
  ["public-university", "Public"],
  ["private-university", "Private universities"],
  ["private-university-college", "Private colleges"],
] as const;
const TYPE_NAME: Record<string, string> = {
  "public-university": "Public university",
  "private-university": "Private university",
  "private-university-college": "Private college",
};
const LEVELS: Record<string, string> = {
  foundation: "Foundation", asasi: "Foundation", "pre-university": "Foundation", "pre-university-foundation-studies": "Foundation",
  certificate: "Certificate", diploma: "Diploma", "advanced-diploma": "Advanced diploma",
  bachelor: "Bachelor", bachelors: "Bachelor", "bachelors-degree": "Bachelor", degree: "Bachelor", undergraduate: "Bachelor",
  master: "Master", masters: "Master", "masters-degree": "Master", postgraduate: "Postgraduate",
  "postgraduate-certificate": "Postgraduate certificate", "postgraduate-diploma": "Postgraduate diploma",
  phd: "PhD", doctorate: "Doctorate", doctoral: "Doctorate", "doctoral-degree": "Doctorate",
};
const levelName = (l: string) => LEVELS[l] ?? l.replace(/-/g, " ").replace(/^./, (c) => c.toUpperCase());
const pct = (have: number, total: number) => (total ? Math.round((100 * have) / total) : 0);
const nf = new Intl.NumberFormat("en");

function Bar({ value, className = "" }: { value: number; className?: string }) {
  return (
    <div className={`h-1.5 overflow-hidden rounded-full bg-black/[.07] ${className}`}>
      <div className="h-full rounded-full bg-brand" style={{ width: `${value}%` }} />
    </div>
  );
}

/** What a programme still needs, in plain words. */
function missing(p: ProgrammeCoverage): string[] {
  if (!p.detail) return ["No details at all"];
  const out: string[] = [];
  if (!p.basics) out.push("Duration, mode or intakes");
  if (p.fee === "none") out.push("Fee");
  if (p.fee === "third_party") out.push("Fee not from official source");
  if (p.fee_odd) out.push("Fee looks wrong");
  if (p.requirements === "none") out.push("Entry requirements");
  if (p.requirements === "general") out.push("Only general requirements");
  if (!p.english) out.push("English requirement");
  if (!p.mqa) out.push("MQA code");
  return out;
}

export function CoverageBoard({ universities, titleClass }: { universities: UniversityCoverage[]; titleClass: string }) {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [type, setType] = useState<(typeof TYPES)[number][0]>("all");
  const [sort, setSort] = useState<"low" | "high" | "name">("low");
  const [open, setOpen] = useState<UniversityCoverage | null>(null);

  const totals = useMemo(() => {
    const programmes = universities.reduce((s, u) => s + u.programmes, 0);
    const have = Object.fromEntries(FIELDS.map((f) => [f, universities.reduce((s, u) => s + u.have[f], 0)])) as Record<Field, number>;
    const complete = universities.reduce((s, u) => s + u.complete_programmes, 0);
    return { programmes, have, complete, percent: pct(FIELDS.reduce((s, f) => s + have[f], 0), programmes * FIELDS.length) };
  }, [universities]);

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = universities.filter(
      (u) => (type === "all" || u.type === type) && (!q || `${u.name} ${u.abbr ?? ""} ${u.slug}`.toLowerCase().includes(q)),
    );
    return list.sort((a, b) =>
      sort === "name" ? a.name.localeCompare(b.name) : sort === "low" ? a.percent - b.percent || a.name.localeCompare(b.name) : b.percent - a.percent || a.name.localeCompare(b.name),
    );
  }, [universities, query, type, sort]);

  return (
    <>
      <div className="flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
        <div>
          <h1 className={`${titleClass} text-[44px] leading-[1.05] md:text-[64px]`}>Data coverage</h1>
          <p className="mt-4 text-[15px] text-black/60">
            {universities.length} universities · {nf.format(totals.programmes)} programmes · {nf.format(totals.complete)} complete
          </p>
        </div>
        <button
          onClick={async () => { await signOut(); router.refresh(); }}
          className="self-start rounded-full bg-[#f4f4f2] px-6 py-3 text-[14px] transition-colors hover:bg-brand-dark hover:text-white md:self-auto"
        >
          Sign out
        </button>
      </div>

      {/* Overall */}
      <section className="mt-12 grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <div className="rounded-[20px] bg-brand p-6 text-white">
          <p className="text-[13px] text-white/75">Overall</p>
          <p className={`${titleClass} mt-2 text-[44px] leading-none`}>{totals.percent}%</p>
        </div>
        {FIELDS.map((f) => (
          <div key={f} className="rounded-[20px] bg-[#f4f4f2] p-6">
            <p className="text-[13px] text-black/55">{LABEL[f]}</p>
            <p className={`${titleClass} mt-2 text-[32px] leading-none`}>{pct(totals.have[f], totals.programmes)}%</p>
            <p className="mt-2 text-[12px] text-black/45">{nf.format(totals.have[f])} of {nf.format(totals.programmes)}</p>
          </div>
        ))}
      </section>

      {/* Controls */}
      <div className="mt-14 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap gap-2">
          {TYPES.map(([value, label]) => (
            <button
              key={value}
              onClick={() => setType(value)}
              className={`rounded-full px-5 py-2.5 text-[14px] transition-colors ${type === value ? "bg-brand text-white" : "bg-[#f4f4f2] hover:bg-[#ebebe8]"}`}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="flex gap-2">
          <label className="flex flex-1 items-center gap-2 rounded-full bg-[#f4f4f2] px-5 py-2.5 lg:w-[280px]">
            <Search size={16} className="text-black/40" />
            <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search universities" className="w-full bg-transparent text-[14px] outline-none" />
          </label>
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value as typeof sort)}
            aria-label="Sort"
            className="rounded-full bg-[#f4f4f2] px-5 py-2.5 text-[14px] outline-none"
          >
            <option value="low">Least covered first</option>
            <option value="high">Most covered first</option>
            <option value="name">A to Z</option>
          </select>
        </div>
      </div>

      {/* Universities */}
      <p className="mt-8 text-[13px] text-black/45">{shown.length} shown · click a university to see its programmes</p>
      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {shown.map((u) => (
          <button
            key={u.slug}
            onClick={() => setOpen(u)}
            className="group flex flex-col rounded-[20px] bg-[#f4f4f2] p-6 text-left transition-colors hover:bg-[#ebebe8]"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0">
                <p className="text-[16px] font-medium leading-snug">{u.name}</p>
                <p className="mt-1 text-[13px] text-black/50">
                  {TYPE_NAME[u.type ?? ""] ?? "University"} · {u.programmes} programmes
                </p>
              </div>
              <p className={`${titleClass} shrink-0 text-[34px] leading-none ${u.programmes ? "" : "text-black/30"}`}>{u.percent}%</p>
            </div>
            <Bar value={u.percent} className="mt-5" />
            {u.programmes ? (
              <dl className="mt-5 grid grid-cols-5 gap-2 text-center">
                {FIELDS.map((f) => (
                  <div key={f}>
                    <dt className="text-[11px] leading-tight text-black/45">{f === "basics" ? "Basics" : f === "fee" ? "Fee" : f === "requirements" ? "Reqs" : f === "english" ? "English" : "MQA"}</dt>
                    <dd className="mt-1 text-[14px] font-medium">{pct(u.have[f], u.programmes)}%</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <p className="mt-5 text-[13px] text-black/50">Nothing collected yet</p>
            )}
          </button>
        ))}
      </div>

      {open && <UniversityModal summary={open} titleClass={titleClass} onClose={() => setOpen(null)} />}
    </>
  );
}

function UniversityModal({ summary, titleClass, onClose }: { summary: UniversityCoverage; titleClass: string; onClose: () => void }) {
  const [programmes, setProgrammes] = useState<ProgrammeCoverage[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [, startTransition] = useTransition();
  const [tab, setTab] = useState<"missing" | "complete" | "all">("missing");
  const [query, setQuery] = useState("");
  const u = summary;

  useEffect(() => {
    startTransition(async () => {
      try {
        const data = await loadUniversity(u.slug);
        setProgrammes(data?.programmes ?? []);
      } catch {
        setError("Could not load the programmes. Refresh the page and try again.");
      }
    });
  }, [u.slug]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = overflow;
    };
  }, [onClose]);

  const rows = useMemo(() => (programmes ?? []).map((p) => ({ p, gaps: missing(p) })), [programmes]);
  const counts = { missing: rows.filter((r) => r.gaps.length).length, complete: rows.filter((r) => !r.gaps.length).length, all: rows.length };
  const q = query.trim().toLowerCase();
  const list = rows.filter(
    (r) => (tab === "all" || (tab === "missing" ? r.gaps.length > 0 : r.gaps.length === 0)) && (!q || r.p.name.toLowerCase().includes(q)),
  );

  return (
    <div className="fixed inset-0 z-[100] flex items-end justify-center bg-black/40 md:items-center md:p-6" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label={u.name}
        onClick={(e) => e.stopPropagation()}
        className="flex max-h-[92vh] w-full max-w-[920px] flex-col overflow-hidden rounded-t-[24px] bg-white md:rounded-[24px]"
      >
        <div className="flex items-start justify-between gap-6 px-6 pb-2 pt-7 md:px-10 md:pt-10">
          <div className="min-w-0">
            <h2 className={`${titleClass} text-[30px] leading-[1.1] md:text-[40px]`}>{u.name}</h2>
            <p className="mt-2 text-[14px] text-black/55">
              {TYPE_NAME[u.type ?? ""] ?? "University"}
              {u.state ? ` · ${u.state}` : ""} · {u.programmes} programmes · {u.complete_programmes} complete
              {u.website && (
                <>
                  {" · "}
                  <a href={u.website} target="_blank" rel="noreferrer" className="text-brand hover:underline">website</a>
                </>
              )}
            </p>
          </div>
          <button onClick={onClose} aria-label="Close" className="shrink-0 rounded-full bg-[#f4f4f2] p-3 transition-colors hover:bg-[#ebebe8]">
            <X size={18} />
          </button>
        </div>

        <div className="overflow-y-auto px-6 pb-10 md:px-10">
          {/* Per field */}
          <div className="mt-6 grid gap-x-10 gap-y-5 sm:grid-cols-2">
            {FIELDS.map((f) => (
              <div key={f}>
                <div className="flex justify-between text-[14px]">
                  <span>{LABEL[f]}</span>
                  <span className="text-black/55">{u.have[f]} of {u.programmes}</span>
                </div>
                <Bar value={pct(u.have[f], u.programmes)} className="mt-2" />
              </div>
            ))}
            <div className="flex items-end text-[13px] leading-[1.6] text-black/55">
              {[
                u.fee_third_party && `${u.fee_third_party} fees are from third-party sites, not confirmed`,
                u.requirements_general && `${u.requirements_general} have only the university's general requirements`,
                u.fee_odd && `${u.fee_odd} fees look wrong`,
              ].filter(Boolean).join(" · ")}
            </div>
          </div>

          {/* Programmes */}
          <div className="mt-10 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-wrap gap-2">
              {([["missing", "Missing data"], ["complete", "Complete"], ["all", "All"]] as const).map(([value, label]) => (
                <button
                  key={value}
                  onClick={() => setTab(value)}
                  className={`rounded-full px-5 py-2.5 text-[14px] transition-colors ${tab === value ? "bg-brand text-white" : "bg-[#f4f4f2] hover:bg-[#ebebe8]"}`}
                >
                  {label} {programmes && <span className="opacity-70">({counts[value]})</span>}
                </button>
              ))}
            </div>
            <label className="flex items-center gap-2 rounded-full bg-[#f4f4f2] px-5 py-2.5 sm:w-[240px]">
              <Search size={16} className="text-black/40" />
              <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search programmes" className="w-full bg-transparent text-[14px] outline-none" />
            </label>
          </div>

          <div className="mt-5">
            {error && <p className="py-10 text-center text-[14px] text-black/55">{error}</p>}
            {!programmes && !error && <p className="py-10 text-center text-[14px] text-black/45">Loading programmes…</p>}
            {programmes && list.length === 0 && (
              <p className="py-10 text-center text-[14px] text-black/45">
                {u.programmes === 0 ? "No programmes have been collected for this university yet." : "No programmes here."}
              </p>
            )}
            <ul className="flex flex-col gap-2">
              {list.map(({ p, gaps }) => (
                <li key={`${p.level}/${p.slug}`} className="rounded-[16px] bg-[#f8f8f6] px-5 py-4">
                  <div className="flex flex-col gap-1 sm:flex-row sm:items-baseline sm:justify-between sm:gap-6">
                    <p className="text-[15px] leading-snug">{p.name}</p>
                    <p className="shrink-0 text-[12px] text-black/45">{levelName(p.level)}</p>
                  </div>
                  {gaps.length ? (
                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {gaps.map((g) => (
                        <span key={g} className="rounded-full bg-white px-3 py-1 text-[12px] text-black/70">{g}</span>
                      ))}
                    </div>
                  ) : (
                    <p className="mt-1.5 text-[12px] text-brand">All data collected</p>
                  )}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
