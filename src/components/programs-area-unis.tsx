"use client";

// The "universities teaching this subject" section of an area page: each logo sits in a
// ring that fills with the share of the area's programmes that university teaches.
import { useTranslations } from "next-intl";
import { useState } from "react";
import { Link } from "@/i18n/navigation";
import type { AreaUniversity } from "@/lib/area-data";


const GREY = "bg-[#f2f2f0]";
const HOVER = "transition-colors hover:bg-[#ebebe8]";
const PAGE = 12;
const href = (u: AreaUniversity) => `/universities/${u.slug}`;

/* ───────────── pieces ───────────── */

function Logo({ u, size = 56, bg = "bg-white" }: { u: AreaUniversity; size?: number; bg?: string }) {
  const style = { width: size, height: size };
  return u.logo ? (
    <span style={style} className={`grid shrink-0 place-items-center overflow-hidden rounded-full ${bg} p-2`}>
      <img src={u.logo} alt="" loading="lazy" className="max-h-full max-w-full object-contain" />
    </span>
  ) : (
    <span style={style} className={`grid shrink-0 place-items-center rounded-full ${bg} text-[15px] font-semibold text-brand`}>{u.name.slice(0, 1)}</span>
  );
}

function useMore(unis: AreaUniversity[]) {
  const [shown, setShown] = useState(PAGE);
  return { items: unis.slice(0, shown), left: unis.length - shown, more: () => setShown((n) => n + PAGE) };
}

function More({ s }: { s: ReturnType<typeof useMore> }) {
  const t = useTranslations("programsPage.areaPage");
  if (s.left <= 0) return null;
  return (
    <button type="button" onClick={s.more} className={`mt-6 rounded-full ${GREY} px-7 py-4 text-[14px] font-medium transition-colors hover:bg-brand hover:text-white`}>
      {t("showMore", { count: s.left })}
    </button>
  );
}

const useTeaches = () => {
  const t = useTranslations("programsPage.areaPage");
  return (count: number) => t("teaches", { count });
};

export default function AreaUniversities({ unis }: { unis: AreaUniversity[] }) {
  const s = useMore(unis);
  const teaches = useTeaches();
  const top = unis[0]?.count || 1;
  const R = 46;
  const C = 2 * Math.PI * R;
  return (
    <div>
      <ul className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
        {s.items.map((u) => (
          <li key={u.slug}>
            <Link href={href(u)} className={`flex h-full flex-col items-center gap-4 rounded-[28px] ${GREY} ${HOVER} px-4 py-8 text-center`}>
              <span className="relative grid h-[104px] w-[104px] place-items-center">
                <svg viewBox="0 0 104 104" className="absolute inset-0 -rotate-90 rtl:rotate-90">
                  <circle cx="52" cy="52" r={R} fill="none" stroke="#fff" strokeWidth="5" />
                  <circle cx="52" cy="52" r={R} fill="none" stroke="#285b50" strokeWidth="5" strokeLinecap="round" strokeDasharray={C} strokeDashoffset={C * (1 - u.count / top)} />
                </svg>
                <Logo u={u} size={72} />
              </span>
              <span className="text-[15px] font-semibold leading-snug">{u.name}</span>
              <span className="text-[12px] text-black/50">{teaches(u.count)}</span>
            </Link>
          </li>
        ))}
      </ul>
      <More s={s} />
    </div>
  );
}
