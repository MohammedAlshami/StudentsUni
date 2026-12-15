import { getTranslations } from "next-intl/server";
import { LanguageSwitcher } from "@/components/language-switcher";
import { Link } from "@/i18n/navigation";
import { wrap } from "@/components/marketing-ui";

const PHOTO = "https://images.unsplash.com/photo-1566914447826-bf04e54bf1be?q=80&w=1631&auto=format&fit=crop&ixlib=rb-4.1.0";

const socials = [
  {
    label: "Instagram",
    href: "https://www.instagram.com/malaysia.2.study/",
    icon: "M12 2.2c3.2 0 3.6 0 4.8.1 3.200.1 4.800 1.700 4.900 4.900.1 1.300.1 1.600.1 4.800s0 3.600-.1 4.800c-.1 3.200-1.700 4.800-4.900 4.900-1.300.1-1.600.1-4.800.1s-3.600 0-4.800-.1c-3.300-.1-4.800-1.700-4.900-4.900C2.2 15.6 2.2 15.2 2.2 12s0-3.6.1-4.8C2.400 4 4 2.400 7.200 2.300 8.400 2.200 8.800 2.200 12 2.200ZM12 0C8.700 0 8.300 0 7.100.1 2.700.3.3 2.700.1 7.100 0 8.300 0 8.700 0 12s0 3.700.1 4.900c.2 4.400 2.600 6.800 7 7C8.300 24 8.700 24 12 24s3.700 0 4.900-.1c4.400-.2 6.800-2.600 7-7 .1-1.200.1-1.600.1-4.900s0-3.700-.1-4.900c-.2-4.400-2.600-6.800-7-7C15.700 0 15.3 0 12 0Zm0 5.800a6.200 6.200 0 1 0 0 12.400 6.200 6.200 0 0 0 0-12.400ZM12 16a4 4 0 1 1 0-8 4 4 0 0 1 0 8Zm6.4-11.8a1.4 1.4 0 1 0 0 2.9 1.4 1.4 0 0 0 0-2.900Z",
  },
  {
    label: "Facebook",
    href: "https://www.facebook.com/Malaysia4",
    icon: "M24 12a12 12 0 1 0-13.9 11.9v-8.4H7.1V12h3V9.4c0-3 1.800-4.700 4.500-4.700 1.300 0 2.700.2 2.700.2v3h-1.500c-1.500 0-2 .9-2 1.900V12h3.3l-.5 3.500h-2.800v8.4A12 12 0 0 0 24 12Z",
  },
  {
    label: "LinkedIn",
    href: "https://www.linkedin.com/company/malaysia2study",
    icon: "M20.4 20.5h-3.6v-5.6c0-1.3 0-3-1.9-3s-2.100 1.400-2.100 2.900v5.700H9.3V9h3.4v1.600h.1c.5-.9 1.600-1.900 3.400-1.900 3.600 0 4.300 2.400 4.300 5.500v6.300ZM5.300 7.4a2.100 2.100 0 1 1 0-4.1 2.100 2.100 0 0 1 0 4.1Zm1.800 13.100H3.500V9h3.600v11.500ZM22.2 0H1.8C.8 0 0 .8 0 1.700v20.600c0 .9.8 1.700 1.800 1.700h20.400c1 0 1.800-.8 1.800-1.700V1.7C24 .8 23.2 0 22.2 0Z",
  },
];

// Photo rises from the end corner and fades on every side that touches the card.
const photoMask = [
  "linear-gradient(135deg, transparent 12%, #000 58%)",
  "linear-gradient(to bottom, transparent, #000 30%)",
  "linear-gradient(to top, transparent, #000 38%)",
  "linear-gradient(to right, transparent, #000 30%)",
].join(", ");

export async function SiteFooter() {
  const t = await getTranslations("footer");
  const tNav = await getTranslations("nav");
  const links = [
    { href: "/about", label: tNav("about") },
    { href: "/programs", label: tNav("programs") },
    { href: "/blog", label: tNav("blog") },
    { href: "/services", label: tNav("howWeHelp") },
    { href: "/contact", label: t("contact") },
  ];

  return (
    <footer className="relative isolate m-[16px] overflow-hidden rounded-[28px] bg-gradient-to-b from-[#f2f2f0] from-45% to-white py-[64px] font-sans text-ink">
      <span
        aria-hidden
        className="pointer-events-none absolute bottom-0 end-0 -z-10 h-full w-[38%] sm:w-[52%] rtl:-scale-x-100"
        style={{ maskImage: photoMask, WebkitMaskImage: photoMask, maskComposite: "intersect", WebkitMaskComposite: "source-in" }}
      >
        <img src={PHOTO} alt="" loading="lazy" className="h-full w-full object-cover" />
      </span>
      <div className={wrap}>
        <Link href="/" className="block w-[110px]">
          <img src="/brand/logo.png" alt="Malaysia2Study" className="h-auto w-full" />
        </Link>
        <ul className="mt-10 space-y-3 text-[17px] font-medium">
          {links.map((l) => (
            <li key={l.href}>
              <Link href={l.href} className="transition-colors hover:text-brand">{l.label}</Link>
            </li>
          ))}
        </ul>
        <div className="mt-12 flex flex-wrap items-center gap-3">
          {socials.map(({ label, href, icon }) => (
            <a key={label} href={href} target="_blank" rel="noopener noreferrer" aria-label={label} title={label} className="grid size-11 place-items-center rounded-full bg-white text-ink transition-colors hover:bg-brand hover:text-white">
              <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" className="size-[19px]">
                <path d={icon} />
              </svg>
            </a>
          ))}
          <LanguageSwitcher variant="light" />
        </div>
        <p className="mt-10 text-[12px] text-black/45">{t("copyright")}</p>
      </div>
    </footer>
  );
}
