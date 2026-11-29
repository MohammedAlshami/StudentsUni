"use client";

import { useLocale } from "next-intl";

// Shown when a page cannot be rendered, for example while the content API is
// unreachable. Errors are not cached, so a retry fetches again.
const COPY: Record<string, { title: string; body: string; retry: string }> = {
  en: { title: "This page is temporarily unavailable", body: "Please try again in a few minutes.", retry: "Try again" },
  ar: { title: "هذه الصفحة غير متاحة مؤقتاً", body: "يرجى المحاولة مرة أخرى بعد بضع دقائق.", retry: "إعادة المحاولة" },
  zh: { title: "该页面暂时无法访问", body: "请几分钟后再试。", retry: "重试" },
};

export default function ErrorPage({ retry }: { error: Error & { digest?: string }; retry: () => void }) {
  const copy = COPY[useLocale()] ?? COPY.en;
  return (
    <div className="bg-white px-[21px] py-[140px] text-center font-sans text-[#242927]">
      <h1 className="text-[21px] font-bold">{copy.title}</h1>
      <p className="mt-[10px] text-[15px] text-black/60">{copy.body}</p>
      <button type="button" onClick={() => retry()} className="mt-[16px] text-[14px] underline">
        {copy.retry}
      </button>
    </div>
  );
}
