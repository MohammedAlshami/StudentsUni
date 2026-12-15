"use client";

// The subject-area page: header card with an arch collage, ticket-style programme rows,
// a "how it works" panel with contact details, and the universities that teach the subject.
import { ArrowLeft, ArrowUpRight, Mail } from "lucide-react";
import { useTranslations } from "next-intl";
import { type ReactNode, useState } from "react";
import AreaUniversities from "@/components/programs-area-unis";
import { wrap } from "@/components/marketing-ui";
import { Link } from "@/i18n/navigation";
import type { AreaProgram, AreaUniversity } from "@/lib/area-data";

type Props = { name: string; programs: AreaProgram[]; universities: AreaUniversity[]; images: string[]; titleClass: string };

const EMAIL = "info@malaysia2study.com";
const SOCIALS = [
  ["Instagram", "https://www.instagram.com/malaysia.2.study/"],
  ["Facebook", "https://www.facebook.com/Malaysia4"],
  ["LinkedIn", "https://www.linkedin.com/company/malaysia2study"],
] as const;

const GREY = "bg-[#f2f2f0]";
const HOVER = "transition-colors hover:bg-[#ebebe8]";
const TINT = "bg-[#e9efec]";
const PAGE = 12;
const arrow = <ArrowUpRight size={16} className="rtl:-rotate-90" />;

/* ───────────── small shared pieces ───────────── */

function usePaged(programs: AreaProgram[]) {
  const [shown, setShown] = useState(PAGE);
  return { items: programs.slice(0, shown), left: programs.length - shown, more: () => setShown((n) => n + PAGE) };
}
type Paged = ReturnType<typeof usePaged>;

function More({ s }: { s: Paged }) {
  const t = useTranslations("programsPage.areaPage");
  if (s.left <= 0) return null;
  return (
    <button type="button" onClick={s.more} className={`mt-6 rounded-full ${GREY} px-7 py-4 text-[14px] font-medium transition-colors hover:bg-brand hover:text-white`}>
      {t("showMore", { count: s.left })}
    </button>
  );
}

function LevelsText({ levels }: { levels: string[] }) {
  const tl = useTranslations("levels");
  return <>{levels.map((l) => tl(l as "foundation")).join(" · ")}</>;
}

function Fee({ fee, big = false, light = false }: { fee: string | null; big?: boolean; light?: boolean }) {
  const t = useTranslations("programsPage.areaPage");
  if (!fee) return <span className={`text-[13px] ${light ? "text-white/60" : "text-black/40"}`}>{t("feeOnRequest")}</span>;
  return (
    <span className="block">
      <span className={`block text-[11px] font-medium uppercase tracking-[.08em] ${light ? "text-white/60" : "text-black/45"}`}>{t("feePerYear")}</span>
      <span className={`block text-balance font-semibold ${big ? "text-[18px]" : "text-[15px]"}`}>{fee.replace(" – ", "\u00A0– ")}</span>
    </span>
  );
}

function Logo({ u, size = 56 }: { u: AreaUniversity; size?: number }) {
  const style = { width: size, height: size };
  return u.logo ? (
    <span style={style} className="grid shrink-0 place-items-center overflow-hidden rounded-full bg-white p-2">
      <img src={u.logo} alt="" loading="lazy" className="max-h-full max-w-full object-contain" />
    </span>
  ) : (
    <span style={style} className="grid shrink-0 place-items-center rounded-full bg-white text-[15px] font-semibold text-brand">{u.name.slice(0, 1)}</span>
  );
}

/* ───────────── header card art ───────────── */

function Collage({ images }: { images: string[] }) {
  return (
    <span aria-hidden className="pointer-events-none absolute inset-y-0 end-10 hidden w-[42%] items-end justify-end gap-3 md:flex">
      {images.slice(0, 3).map((src, i) => (
        <img key={src} src={src} alt="" className="w-1/3 rounded-t-full object-cover" style={{ height: `${[72, 92, 58][i]}%` }} />
      ))}
    </span>
  );
}

/* ───────────── the header card ───────────── */

function Hero({ p, tone, bg, children, big }: { p: Props; tone: "dark" | "light"; bg: string; children?: ReactNode; big?: ReactNode }) {
  const t = useTranslations("programsPage.areaPage");
  const f = useTranslations("filters");
  const dark = tone === "dark";
  const chip = dark ? "bg-white/15 text-white" : "bg-white text-ink";
  return (
    <div className={`relative isolate overflow-hidden rounded-[32px] ${bg} px-7 py-8 md:px-14 md:py-12 ${dark ? "text-white" : "text-ink"}`}>
      {children}
      <Link href="/programs" className={`inline-flex items-center gap-2 text-[14px] font-medium ${dark ? "text-white/75 hover:text-white" : "text-black/55 hover:text-ink"}`}>
        <ArrowLeft size={16} className="rtl:rotate-180" /> {t("back")}
      </Link>
      <div className="mt-10 flex flex-wrap gap-2.5 md:mt-14">
        <span className={`rounded-full px-4 py-2 text-[13px] font-medium ${chip}`}>{f("programmeCount", { count: p.programs.length })}</span>
        <span className={`rounded-full px-4 py-2 text-[13px] font-medium ${chip}`}>{f("universityCount", { count: p.universities.length })}</span>
      </div>
      <h1 className={`${p.titleClass} mt-6 max-w-[620px] text-balance text-[40px] leading-[1.08] md:text-[64px]`}>{p.name}</h1>
      <div className="mt-9 flex flex-wrap items-center gap-3">
        <Link href="/contact" className={`inline-flex items-center gap-2.5 rounded-full px-7 py-4 text-[15px] font-semibold transition-colors ${dark ? "bg-white text-ink hover:bg-[#f2f2f0]" : "bg-brand text-white hover:bg-brand-dark"}`}>
          {t("apply")} {arrow}
        </Link>
        <Link href="/contact" className={`inline-flex items-center rounded-full px-7 py-4 text-[15px] font-medium transition-colors ${dark ? "bg-white/15 hover:bg-white/25" : "bg-white hover:bg-[#f2f2f0]"}`}>
          {t("contactUs")}
        </Link>
      </div>
      {big}
    </div>
  );
}

/* ───────────── programme lists ───────────── */

/** 7. Ticket rows: the price sits on a stub with notches. */
function RowsTicket({ programs }: { programs: AreaProgram[] }) {
  const s = usePaged(programs);
  const f = useTranslations("filters");
  return (
    <div>
      <ul className="space-y-3">
        {s.items.map((p) => (
          <li key={p.slug}>
            <Link href={`/programs/${p.slug}`} className="group flex overflow-hidden rounded-[22px] border border-black/10 bg-white transition-colors hover:bg-[#fafaf8]">
              <span className="min-w-0 flex-1 p-6">
                <span className="block text-[19px] font-semibold leading-snug">{p.title}</span>
                <span className="mt-1.5 block text-[13px] text-black/55"><LevelsText levels={p.levels} /></span>
                <span className="mt-3 block text-[13px] font-medium text-brand">{f("universityCount", { count: p.universityCount })}</span>
              </span>
              <span className="relative flex w-[150px] shrink-0 flex-col items-center justify-center bg-brand px-3 text-center text-white transition-colors group-hover:bg-brand-dark sm:w-[190px]">
                <span aria-hidden className="absolute -top-3 -start-3 h-6 w-6 rounded-full bg-white" />
                <span aria-hidden className="absolute -bottom-3 -start-3 h-6 w-6 rounded-full bg-white" />
                <Fee fee={p.fee} big light />
              </span>
            </Link>
          </li>
        ))}
      </ul>
      <More s={s} />
    </div>
  );
}

/* ───────────── side panels ───────────── */

function Contact({ light = false }: { light?: boolean }) {
  const t = useTranslations("programsPage.areaPage");
  return (
    <div className="space-y-5">
      <a href={`mailto:${EMAIL}`} className="flex items-center gap-3 text-[15px] font-medium hover:underline"><Mail size={18} /> {EMAIL}</a>
      <div>
        <p className={`text-[12px] font-medium uppercase tracking-[.08em] ${light ? "text-white/65" : "text-black/50"}`}>{t("followUs")}</p>
        <p className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-[14px] font-medium">
          {SOCIALS.map(([label, href]) => <a key={label} href={href} target="_blank" rel="noopener noreferrer" className="hover:underline">{label}</a>)}
        </p>
      </div>
    </div>
  );
}

function Side({ name }: { name: string }) {
  const t = useTranslations("programsPage.areaPage");
  return (
    <aside className={`rounded-[28px] ${GREY} p-8`}>
      <h2 className="text-[24px] font-semibold leading-snug">{t("stepsTitle")}</h2>
      <ol className="mt-6 space-y-4">
        {(["step1", "step2", "step3"] as const).map((k, i) => (
          <li key={k} className="flex items-center gap-4 text-[15px]">
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-white text-[13px] font-semibold text-brand">{i + 1}</span>
            {t(k)}
          </li>
        ))}
      </ol>
      <Link href="/contact" className="mt-7 flex w-full items-center justify-between rounded-full bg-ink px-7 py-4 text-[15px] font-semibold text-white transition-colors hover:bg-brand">
        {t("apply")} {arrow}
      </Link>
      <div className="mt-8">
        <p className="mb-4 text-[13px] font-semibold text-brand">{t("talkTitle")}</p>
        <Contact />
      </div>
      <span className="sr-only">{name}</span>
    </aside>
  );
}

/* ───────────── university lists ───────────── */

/* ───────────── frame and the ten designs ───────────── */

function Heading({ children, count }: { children: ReactNode; count?: number }) {
  return (
    <h2 className="mb-6 flex items-center gap-3 text-[24px] font-semibold">
      {children}
      {count != null && <span className={`rounded-full ${TINT} px-3 py-0.5 text-[13px] font-medium text-brand`}>{count}</span>}
    </h2>
  );
}

export default function AreaPage(p: Props) {
  const t = useTranslations("programsPage.areaPage");
  return (
    <>
      <div className={`${wrap} pt-[104px] md:pt-[120px]`}>
        <Hero p={p} tone="light" bg={TINT} big={<div className="hidden min-h-[40px] md:block" />}>
          <Collage images={[p.images[0], p.images[1] ?? p.images[0], p.images[2] ?? p.images[0]]} />
        </Hero>
      </div>
      <section className={`${wrap} pt-12 md:pt-16`}>
        <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_380px] lg:items-start lg:gap-12">
          <div className="min-w-0">
            <Heading count={p.programs.length}>{t("programmesHeading")}</Heading>
            <RowsTicket programs={p.programs} />
          </div>
          <div className="lg:sticky lg:top-[96px]"><Side name={p.name} /></div>
        </div>
      </section>
      <section className={`${wrap} pb-[88px] pt-16 md:pb-[120px] md:pt-24`}>
        <Heading count={p.universities.length}>{t("whereToStudy", { area: p.name })}</Heading>
        <AreaUniversities unis={p.universities} />
      </section>
    </>
  );
}
