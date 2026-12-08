import type { Metadata } from "next";
import { connection } from "next/server";
import { setRequestLocale } from "next-intl/server";
import { CoverageBoard } from "@/components/admin/coverage-board";
import { PinForm } from "@/components/admin/pin-form";
import { wrap } from "@/components/marketing-ui";
import { getCoverageSummary } from "@/lib/admin/coverage";
import { adminConfigured, isAdmin } from "@/lib/admin/session";
import { editorial } from "@/lib/editorial";

export const metadata: Metadata = {
  title: "Admin · Malaysia2Study",
  robots: { index: false, follow: false },
};

export default async function AdminPage({ params }: { params: Promise<{ locale: string }> }) {
  // Always per request: the PIN check and the data must never be frozen at build time.
  await connection();
  const { locale } = await params;
  setRequestLocale(locale);
  const type = editorial("en");
  const signedIn = await isAdmin();

  return (
    <div dir="ltr" className={`${type.body} min-h-screen bg-white text-ink`}>
      <div className={`${wrap} pb-[120px] pt-[130px] md:pt-[140px]`}>
        {signedIn ? (
          <CoverageBoard universities={await getCoverageSummary()} titleClass={type.title} />
        ) : (
          <PinForm titleClass={type.title} configured={adminConfigured()} />
        )}
      </div>
    </div>
  );
}
