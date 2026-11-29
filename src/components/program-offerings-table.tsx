"use client";

import { useRef } from "react";
import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { Pagination, usePaging } from "@/components/directory";
import { getUniversityImage } from "@/lib/university-images";
import { formatUsd } from "@/lib/fees";
import type { ProgramLevelGroup, ProgramOffering } from "@/lib/program-catalog";

const LEVEL_KEYS: Record<ProgramLevelGroup, string> = {
  foundation: "foundation",
  diploma: "diploma",
  bachelor: "bachelor",
  master: "master",
  phd: "phd",
  certificate: "certificate",
  language: "language",
  other: "other",
};

const PAGE_SIZE = 10;

function Mark({ slug }: { slug: string }) {
  const image = getUniversityImage(slug);
  return (
    <span className="grid h-12 w-12 shrink-0 place-items-center overflow-hidden rounded-[12px] bg-white">
      {image && <img src={image.url} alt="" loading="lazy" className={image.kind === "logo" ? "max-h-[80%] max-w-[80%] object-contain" : "h-full w-full object-cover"} />}
    </span>
  );
}

export function ProgramOfferingsTable({ offerings }: { offerings: ProgramOffering[] }) {
  const t = useTranslations("programPage");
  const tLevels = useTranslations("levels");
  const paging = usePaging(offerings, PAGE_SIZE);
  const top = useRef<HTMLDivElement>(null);
  const fee = (amount: number | null, currency: string) => formatUsd(amount, currency) ?? "—";
  const key = (o: ProgramOffering) => `${o.university_slug}-${o.level}-${o.program_slug}`;
  const href = (o: ProgramOffering) => `/universities/${o.university_slug}/${o.level}/${o.program_slug}`;
  const level = (o: ProgramOffering) => tLevels(LEVEL_KEYS[o.level_group] as "foundation");

  return (
    <div ref={top} className="scroll-mt-[110px]">
      {/* Phones: one card per university */}
      <ul className="space-y-3 md:hidden">
        {paging.items.map((o) => (
          <li key={key(o)}>
            <Link href={href(o)} className="block rounded-[24px] bg-white p-6">
              <span className="flex items-center gap-4">
                <Mark slug={o.university_slug} />
                <span className="text-[16px] font-medium">{o.university}</span>
              </span>
              <span className="mt-4 block text-[14px] text-black/55">{level(o)} · {o.duration ?? "—"}</span>
              <span className="mt-4 grid grid-cols-2 gap-3">
                {[
                  [t("table.totalFee"), fee(o.feeTotal, o.currency)],
                  [t("table.perYear"), fee(o.feePerYear, o.currency)],
                ].map(([label, value]) => (
                  <span key={label} className="rounded-[16px] bg-[#f4f4f2] p-4">
                    <span className="block text-[12px] text-black/55">{label}</span>
                    <span className="mt-1 block text-[14px] font-medium">{value}</span>
                  </span>
                ))}
              </span>
            </Link>
          </li>
        ))}
      </ul>

      {/* Wider screens: the comparison table */}
      <div className="hidden overflow-x-auto rounded-[24px] bg-white p-3 md:block">
        <table className="w-full border-separate border-spacing-0 text-[15px]">
          <thead>
            <tr>
              {[t("table.university"), t("table.level"), t("table.duration"), t("table.totalFee"), t("table.perYear")].map((label) => (
                <th key={label} className="bg-brand px-5 py-4 text-start font-medium text-white first:rounded-s-[16px] last:rounded-e-[16px]">{label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {paging.items.map((o) => (
              <tr key={key(o)} className="even:bg-[#f4f4f2]">
                <td className="px-5 py-4 first:rounded-s-[16px]">
                  <Link href={href(o)} className="flex items-center gap-4 font-medium hover:text-brand">
                    <Mark slug={o.university_slug} />
                    <span>{o.university}</span>
                  </Link>
                </td>
                <td className="px-5 py-4 text-black/60">{level(o)}</td>
                <td className="px-5 py-4 text-black/60">{o.duration ?? "—"}</td>
                <td className="whitespace-nowrap px-5 py-4 font-medium">{fee(o.feeTotal, o.currency)}</td>
                <td className="whitespace-nowrap px-5 py-4 font-medium last:rounded-e-[16px]">{fee(o.feePerYear, o.currency)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Pagination paging={paging} onChange={() => top.current?.scrollIntoView({ behavior: "smooth" })} />
    </div>
  );
}
