import { Link } from "@/i18n/navigation";
import { getTranslations } from "next-intl/server";
import { wrap } from "@/components/marketing-ui";
import { LanguageSwitcher } from "@/components/language-switcher";

export async function SiteFooter() {
  const t = await getTranslations("footer");
  const tNav = await getTranslations("nav");

  return (
    <footer className="m-[16px] rounded-[24px] bg-brand py-[42px] font-sans text-white">
      <div className={wrap}>
        <Link href="/" className="flex justify-center py-[26px]">
          <img src="/brand/logo-white.png" alt="Malaysia2Study" className="h-auto w-[min(100%,420px)]" />
        </Link>
        <div className="mt-[36px] flex flex-wrap items-center justify-between gap-[26px]">
          <div className="flex flex-wrap gap-[26px] text-[13px] font-semibold">
            <Link href="/about">{tNav("about").toUpperCase()}</Link>
            <Link href="/programs">{tNav("programs").toUpperCase()}</Link>
            <Link href="/blog">{tNav("blog").toUpperCase()}</Link>
            <Link href="/services">{tNav("howWeHelp").toUpperCase()}</Link>
            <Link href="/contact">{t("contact").toUpperCase()}</Link>
          </div>
          <LanguageSwitcher variant="dark" />
        </div>
        <div className="mt-[56px] flex items-center justify-between text-[12px] text-white/55">
          {t("copyright")}
        </div>
      </div>
    </footer>
  );
}
