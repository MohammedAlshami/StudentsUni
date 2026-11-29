"use client";

// Shared by the universities, programmes and blog listings.
import { useRef, useState, type ReactNode } from "react";
import { ChevronLeft, ChevronRight, Search } from "lucide-react";
import { useTranslations } from "next-intl";
import { wrap } from "@/components/marketing-ui";

/** Applies on the button or Enter, never while typing. */
export function SearchForm({ initial, placeholder, onSearch }: { initial: string; placeholder: string; onSearch: (query: string) => void }) {
  const t = useTranslations("filters");
  const [draft, setDraft] = useState(initial);

  return (
    <form
      role="search"
      onSubmit={(event) => {
        event.preventDefault();
        onSearch(draft.trim());
      }}
      className="flex w-full max-w-[720px] items-center gap-3 rounded-full bg-[#f4f4f2] py-2 pe-2 ps-6 focus-within:ring-2 focus-within:ring-brand"
    >
      <Search size={20} className="shrink-0 text-brand" aria-hidden />
      <input
        type="search"
        enterKeyHint="search"
        aria-label={placeholder}
        placeholder={placeholder}
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
        className="min-w-0 flex-1 text-ellipsis bg-transparent py-3 text-[16px] outline-none placeholder:text-black/40"
      />
      <button type="submit" className="shrink-0 rounded-full bg-brand px-5 py-3.5 text-[14px] font-medium text-white transition-colors hover:bg-brand-dark md:px-8">
        {t("searchButton")}
      </button>
    </form>
  );
}

export function FilterChips({ options, value, onChange }: { options: Array<{ value: string; label: string }>; value: string; onChange: (value: string) => void }) {
  return (
    <div className="flex max-w-[900px] flex-wrap justify-center gap-2">
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={value === option.value}
          onClick={() => onChange(option.value)}
          className={`rounded-full px-6 py-3 text-[14px] font-medium transition-colors ${
            value === option.value ? "bg-brand text-white" : "bg-[#f4f4f2] hover:bg-[#e8e8e5]"
          }`}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

function pageNumbers(current: number, total: number): (number | "…")[] {
  if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1);
  const sorted = [...new Set([1, total, current, current - 1, current + 1])].filter((p) => p >= 1 && p <= total).sort((a, b) => a - b);
  return sorted.flatMap((p, i) => (i > 0 && p - sorted[i - 1] > 1 ? ["…" as const, p] : [p]));
}

/** Pages through already-filtered items. Call reset() when the filters change. */
export function usePaging<T>(items: T[], size: number) {
  const [page, setPage] = useState(1);
  const total = Math.max(1, Math.ceil(items.length / size));
  const current = Math.min(page, total);
  const start = (current - 1) * size;
  return {
    current,
    total,
    items: items.slice(start, start + size),
    range: { from: items.length ? start + 1 : 0, to: Math.min(start + size, items.length), total: items.length },
    setPage,
    reset: () => setPage(1),
  };
}

type Paging = Omit<ReturnType<typeof usePaging<unknown>>, "items">;

/** Numbered page buttons, for grey surfaces. */
export function Pagination({ paging, onChange }: { paging: Paging; onChange?: () => void }) {
  const t = useTranslations("common");
  const button = "grid h-12 w-12 place-items-center rounded-full text-[14px] font-medium transition-colors";
  const go = (page: number) => {
    paging.setPage(page);
    onChange?.();
  };
  if (paging.total <= 1) return null;

  return (
    <nav className="mt-16 flex flex-wrap items-center justify-center gap-2">
      <button type="button" onClick={() => go(paging.current - 1)} disabled={paging.current === 1} aria-label={t("previousPage")} className={`${button} bg-white disabled:opacity-40`}>
        <ChevronLeft size={18} className="rtl:rotate-180" />
      </button>
      {pageNumbers(paging.current, paging.total).map((p, i) =>
        p === "…" ? (
          <span key={`gap-${i}`} className="px-1 text-black/40">…</span>
        ) : (
          <button key={p} type="button" onClick={() => go(p)} aria-current={p === paging.current ? "page" : undefined} className={`${button} ${p === paging.current ? "bg-brand text-white" : "bg-white hover:bg-[#e8e8e5]"}`}>
            {p}
          </button>
        )
      )}
      <button type="button" onClick={() => go(paging.current + 1)} disabled={paging.current === paging.total} aria-label={t("nextPage")} className={`${button} bg-white disabled:opacity-40`}>
        <ChevronRight size={18} className="rtl:rotate-180" />
      </button>
    </nav>
  );
}

/** Controls on white, then the results on a grey surface with pagination. */
export function Directory({
  controls,
  summary,
  empty,
  paging,
  children,
}: {
  controls: ReactNode;
  summary: string;
  empty: string;
  paging: Paging;
  children: ReactNode;
}) {
  const results = useRef<HTMLDivElement>(null);

  return (
    <div>
      <div className={`${wrap} flex flex-col items-center gap-4 pb-[72px] pt-12 md:pb-24 md:pt-16`}>{controls}</div>
      <div ref={results} className="bg-[#f4f4f2] py-[72px] md:py-[104px]">
        <div className={wrap}>
          <p aria-live="polite" className="mb-8 text-[14px] text-black/55">{summary}</p>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 md:gap-6 lg:grid-cols-3">{children}</div>
          {paging.range.total === 0 && <p className="py-16 text-center text-[17px] text-black/55">{empty}</p>}
          <Pagination paging={paging} onChange={() => results.current?.scrollIntoView({ behavior: "smooth" })} />
        </div>
      </div>
    </div>
  );
}
