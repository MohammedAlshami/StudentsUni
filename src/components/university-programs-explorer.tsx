"use client";

import { useEffect, useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Award, Briefcase, Calendar, CheckCircle2, Clock, GraduationCap, Layers, MapPin, Wallet, X } from "lucide-react";
import { Directory, FilterChips, SearchForm, usePaging } from "@/components/directory";
import { editorial } from "@/lib/editorial";
import { useLocale, useTranslations } from "next-intl";
import type { LevelPrograms, ProgramSummary } from "@/lib/university-detail";
import { formatUsd } from "@/lib/fees";
import { getProgramImage } from "@/lib/program-images";

const PAGE_SIZE = 6;

type FlatProgram = ProgramSummary & { levelKey: string };

function formatFee(fee: number | null, feePerYear: number | null, currency: string): string | null {
  const total = formatUsd(fee, currency);
  if (total) return total;
  const perYear = formatUsd(feePerYear, currency);
  if (perYear) return `${perYear}/yr`;
  return null;
}

// `slug` is accepted for API compatibility with the parent page; the explorer
// keeps everything inline (no per-programme routes) so it isn't read here.
export function UniversityProgramsExplorer({
  levels,
}: {
  slug: string;
  levels: LevelPrograms[];
}) {
  const t = useTranslations("programsExplorer");
  const tLevels = useTranslations("levels");
  const locale = useLocale();

  const allPrograms = useMemo<FlatProgram[]>(
    () => levels.flatMap((l) => l.programs.map((p) => ({ ...p, levelKey: l.level }))),
    [levels]
  );

  const [selectedLevel, setSelectedLevel] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [sortBy, setSortBy] = useState("default");
  const [selected, setSelected] = useState<FlatProgram | null>(null);
  const [tab, setTab] = useState("overview");
  const type = editorial(locale);

  const levelCounts = useMemo(() => {
    const map = new Map<string, number>();
    for (const p of allPrograms) map.set(p.levelKey, (map.get(p.levelKey) ?? 0) + 1);
    return map;
  }, [allPrograms]);

  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return allPrograms
      .filter((p) => {
        if (selectedLevel !== "all" && p.levelKey !== selectedLevel) return false;
        if (!q) return true;
        return [p.name, p.name_ar, p.name_zh, p.field, p.field_ar, p.field_zh]
          .filter(Boolean)
          .some((v) => String(v).toLowerCase().includes(q));
      })
      .sort((a, b) => {
        if (sortBy === "fee-desc") return (b.fee ?? -1) - (a.fee ?? -1);
        if (sortBy === "fee-asc")
          return (a.fee ?? Number.MAX_SAFE_INTEGER) - (b.fee ?? Number.MAX_SAFE_INTEGER);
        if (sortBy === "title") return a.name.localeCompare(b.name);
        return 0;
      });
  }, [allPrograms, selectedLevel, searchQuery, sortBy]);

  const paging = usePaging(filtered, PAGE_SIZE);

  // Lock body scroll + close on Escape while the modal is open.
  useEffect(() => {
    if (!selected) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setSelected(null);
    };
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = previous;
      window.removeEventListener("keydown", onKey);
    };
  }, [selected]);

  const levelLabel = (key: string) =>
    tLevels.has(key as "foundation") ? tLevels(key as "foundation") : key.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  const localised = (p: FlatProgram, en: string, ar?: string, zh?: string) =>
    locale === "ar" ? ar || en : locale === "zh" ? zh || en : en;

  const feeText = selected ? formatFee(selected.fee, selected.fee_per_year, selected.currency) : null;

  // Only offer tabs that actually have content for this programme.
  const requirementsList = useMemo(() => {
    if (!selected) return [] as Array<{ label: string; value: string }>;
    const r = selected.requirements ?? {};
    const map: Array<[keyof typeof r, string]> = [
      ["english_requirement", t("reqEnglish")],
      ["a_level", t("reqALevel")],
      ["ib", t("reqIb")],
      ["other_qualifications", t("reqOther")],
      ["previous_education", t("reqPrevious")],
      ["pre_university", t("reqPreUniversity")],
      ["foundation", t("reqFoundation")],
      ["diploma_pathway", t("reqDiploma")],
      ["general", t("reqGeneral")],
    ];
    return map
      .filter(([key]) => typeof r[key] === "string" && (r[key] as string).trim())
      .map(([key, label]) => ({ label, value: r[key] as string }));
  }, [selected, t]);

  const hasOverview = Boolean(
    selected &&
      (selected.description ||
        selected.accreditation?.mqa_status ||
        selected.accreditation?.mqa_ref ||
        selected.faculty ||
        selected.campus ||
        selected.awarding_body ||
        selected.awarding_country)
  );

  const openProgram = (p: FlatProgram) => {
    setSelected(p);
    setTab("overview");
  };

  return (
    <>
      <Directory
        paging={paging}
        summary={t("showing", paging.range)}
        empty={`${t("emptyTitle")}. ${t("emptyBody")}`}
        controls={
          <>
            <SearchForm
              initial=""
              placeholder={t("searchPlaceholder")}
              onSearch={(value) => {
                setSearchQuery(value);
                paging.reset();
              }}
            />
            <FilterChips
              options={[
                { value: "all", label: `${t("allCourses")} (${allPrograms.length})` },
                ...levels.map((l) => ({ value: l.level, label: `${levelLabel(l.level)} (${levelCounts.get(l.level) ?? 0})` })),
              ]}
              value={selectedLevel}
              onChange={(value) => {
                setSelectedLevel(value);
                paging.reset();
              }}
            />
            <label className="mt-2 flex items-center gap-2 rounded-full bg-[#f4f4f2] px-6 py-1 text-[14px]">
              <span className="text-black/55">{t("sortLabel")}</span>
              <select
                value={sortBy}
                onChange={(e) => {
                  setSortBy(e.target.value);
                  paging.reset();
                }}
                className="cursor-pointer bg-transparent py-2.5 text-[16px] font-medium outline-none md:text-[14px]"
              >
                <option value="default">{t("sortDefault")}</option>
                <option value="fee-desc">{t("sortFeeDesc")}</option>
                <option value="fee-asc">{t("sortFeeAsc")}</option>
                <option value="title">{t("sortTitle")}</option>
              </select>
            </label>
          </>
        }
      >
        {paging.items.map((p) => {
          const fee = formatFee(p.fee, p.fee_per_year, p.currency);
          return (
            <button key={`${p.levelKey}-${p.slug}`} type="button" onClick={() => openProgram(p)} className="group flex flex-col rounded-[24px] bg-white p-3 text-start">
              <span className="block w-full overflow-hidden rounded-[16px] bg-[#f4f4f2]">
                <img src={getProgramImage(p.field, p.name, 600)} alt="" loading="lazy" className="aspect-[16/10] w-full object-cover transition-transform duration-500 group-hover:scale-[1.04]" />
              </span>
              <span className="flex w-full flex-1 flex-col px-4 pb-4 pt-6">
                <span className="text-[14px] font-medium text-brand">{levelLabel(p.levelKey)}</span>
                <span className={`${type.title} mt-3 block text-[23px] leading-[1.3] group-hover:text-brand`}>{localised(p, p.name, p.name_ar, p.name_zh)}</span>
                <span className="mb-6 mt-2.5 block text-[14px] text-black/55">{[localised(p, p.field, p.field_ar, p.field_zh), p.duration].filter(Boolean).join(" · ")}</span>
                <span className="mt-auto self-start rounded-full bg-[#f4f4f2] px-4 py-2 text-[13px] font-medium">{fee ?? (p.not_open_to_international ? t("notOpenInternational") : t("feePending"))}</span>
              </span>
            </button>
          );
        })}
      </Directory>

      {/* Detail modal */}
      <AnimatePresence>
        {selected && (
          <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto p-[16px] sm:p-[24px]">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.15 }}
              onClick={() => setSelected(null)}
              className="fixed inset-0 bg-black/40"
            />
            <motion.div
              initial={{ opacity: 0, scale: 0.96, y: 8 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.96, y: 8 }}
              transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
              role="dialog"
              aria-modal="true"
              className="relative z-10 my-auto w-full max-w-2xl overflow-hidden rounded-[28px] bg-white"
            >
              {/* Banner */}
              <div className="relative aspect-[21/9] w-full bg-[#f5efeb]">
                <img
                  src={getProgramImage(selected.field, selected.name, 900)}
                  alt=""
                  aria-hidden="true"
                  className="h-full w-full object-cover"
                />
                <button
                  type="button"
                  onClick={() => setSelected(null)}
                  aria-label={t("close")}
                  className="absolute right-[12px] top-[12px] rounded-full bg-white p-[10px] text-ink transition-colors hover:bg-[#f4f4f2]"
                >
                  <X size={16} />
                </button>
                <div className="absolute bottom-[12px] left-[16px] flex gap-[8px]">
                  <span className="rounded-full bg-white px-4 py-2 text-[12px] font-medium text-ink">
                    {levelLabel(selected.levelKey)}
                  </span>
                  <span className="rounded-full bg-brand px-4 py-2 text-[12px] font-medium text-white">
                    {localised(selected, selected.field, selected.field_ar, selected.field_zh)}
                  </span>
                </div>
              </div>

              {/* Title + quick info */}
              <div className="p-[24px] pb-0">
                <h2 className={`${type.title} text-[28px] leading-[1.25]`}>
                  {localised(selected, selected.name, selected.name_ar, selected.name_zh)}
                </h2>
                <div className="mt-[14px] grid grid-cols-2 gap-[10px] text-[12px] sm:grid-cols-4">
                  <div className="rounded-[16px] bg-[#f4f4f2] p-[14px]">
                    <span className="block text-[10px] font-bold uppercase tracking-[.08em] text-black/45">{t("duration")}</span>
                    <span className="mt-[2px] block font-semibold text-ink">{selected.duration ?? "—"}</span>
                  </div>
                  <div className="rounded-[16px] bg-[#f4f4f2] p-[14px]">
                    <span className="block text-[10px] font-bold uppercase tracking-[.08em] text-black/45">{t("tuition")}</span>
                    <span className="mt-[2px] block font-semibold text-brand">
                      {feeText ?? (selected.not_open_to_international ? t("notOpenInternational") : t("feePending"))}
                    </span>
                  </div>
                  <div className="rounded-[16px] bg-[#f4f4f2] p-[14px]">
                    <span className="block text-[10px] font-bold uppercase tracking-[.08em] text-black/45">{t("intakes")}</span>
                    <span className="mt-[2px] block font-semibold text-ink">
                      {selected.intakes?.length ? selected.intakes.join(", ") : "—"}
                    </span>
                  </div>
                  <div className="rounded-[16px] bg-[#f4f4f2] p-[14px]">
                    <span className="block text-[10px] font-bold uppercase tracking-[.08em] text-black/45">{t("studyMode")}</span>
                    <span className="mt-[2px] block font-semibold text-ink">{selected.mode ?? "—"}</span>
                  </div>
                </div>

                {/* Tabs */}
                <div className="mt-6 flex flex-wrap items-center gap-2">
                  {[
                    { id: "overview", label: t("tabOverview"), visible: hasOverview },
                    { id: "requirements", label: t("tabRequirements"), visible: requirementsList.length > 0 },
                    { id: "details", label: t("tabDetails"), visible: true },
                  ]
                    .filter((x) => x.visible)
                    .map((x) => (
                      <button
                        key={x.id}
                        type="button"
                        onClick={() => setTab(x.id)}
                        className={`whitespace-nowrap rounded-full px-5 py-2.5 text-[13px] font-medium transition-colors ${tab === x.id ? "bg-brand text-white" : "bg-[#f4f4f2] hover:bg-[#e8e8e5]"}`}
                      >
                        {x.label}
                      </button>
                    ))}
                </div>
              </div>

              {/* Tab content */}
              <div className="space-y-[14px] p-[24px] text-[14px] leading-relaxed text-black/65">
                {tab === "overview" && (
                  <motion.div initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} className="space-y-[14px]">
                    {selected.description && (
                      <div>
                        <h4 className="mb-[6px] text-[14px] font-bold text-ink">{t("description")}</h4>
                        <p>{selected.description}</p>
                      </div>
                    )}
                    <div className="grid grid-cols-1 gap-[8px] sm:grid-cols-2">
                      {[
                        { icon: Award, label: t("accreditation"), value: selected.accreditation?.mqa_status ?? selected.accreditation?.mqa_ref },
                        { icon: MapPin, label: t("faculty"), value: selected.faculty },
                        { icon: Layers, label: t("campus"), value: selected.campus },
                        { icon: Briefcase, label: t("awarding"), value: [selected.awarding_body, selected.awarding_country].filter(Boolean).join(" — ") },
                      ]
                        .filter((x) => x.value)
                        .map((x) => (
                          <div key={x.label} className="flex items-start gap-[8px] rounded-[16px] bg-[#f4f4f2] p-[14px]">
                            <x.icon size={16} className="mt-[2px] shrink-0 text-brand" />
                            <div>
                              <span className="block font-semibold text-ink">{x.label}</span>
                              <span className="text-[11px] text-black/55">{x.value}</span>
                            </div>
                          </div>
                        ))}
                    </div>
                  </motion.div>
                )}

                {tab === "requirements" && (
                  <motion.div initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} className="space-y-[8px]">
                    <h4 className="text-[14px] font-bold text-ink">{t("requirementsTitle")}</h4>
                    <ul className="space-y-[8px]">
                      {requirementsList.map((r) => (
                        <li key={r.label} className="flex items-start gap-[8px] rounded-[16px] bg-[#f4f4f2] p-[14px]">
                          <CheckCircle2 size={16} className="mt-[2px] shrink-0 text-brand" />
                          <span className="text-ink/80">
                            <b className="font-semibold text-ink">{r.label}:</b> {r.value}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </motion.div>
                )}

                {tab === "details" && (
                  <motion.div initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} className="space-y-[8px]">
                    <h4 className="text-[14px] font-bold text-ink">{t("detailsTitle")}</h4>
                    <div className="grid grid-cols-1 gap-[8px] sm:grid-cols-2">
                      {[
                        { icon: GraduationCap, label: t("level"), value: levelLabel(selected.levelKey) },
                        { icon: Clock, label: t("duration"), value: selected.duration },
                        { icon: Wallet, label: t("tuition"), value: feeText },
                        { icon: Calendar, label: t("intakes"), value: selected.intakes?.length ? selected.intakes.join(", ") : null },
                        { icon: Layers, label: t("studyMode"), value: selected.mode },
                        { icon: Award, label: t("credits"), value: selected.credits != null ? String(selected.credits) : null },
                      ]
                        .filter((x) => x.value)
                        .map((x) => (
                          <div key={x.label} className="flex items-start gap-[8px] rounded-[16px] bg-[#f4f4f2] p-[14px]">
                            <x.icon size={16} className="mt-[2px] shrink-0 text-brand" />
                            <div>
                              <span className="block text-[10px] font-bold uppercase tracking-[.08em] text-black/45">{x.label}</span>
                              <span className="font-semibold text-ink">{x.value}</span>
                            </div>
                          </div>
                        ))}
                    </div>
                    {selected.hasDetail && (
                      <p className="pt-[4px] text-[11px] text-black/40">{t("sourceNote")}</p>
                    )}
                  </motion.div>
                )}
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </>
  );
}
