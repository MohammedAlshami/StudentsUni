"use client";

import { useEffect, useRef, useState, type ComponentType } from "react";
import { Link, usePathname } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { BookOpen, ChevronDown, GraduationCap, HandHelping, Info, Menu, Newspaper, X } from "lucide-react";
import { wrap } from "@/components/marketing-ui";
import { LanguageSwitcher } from "@/components/language-switcher";

// Pages whose very first section is a full-bleed photo/color hero get a
// transparent header that overlays it (matching the landing page). Everywhere
// else the header stays solid and in normal flow so it doesn't sit on top of
// plain white/beige content.
const HERO_PAGES = ["/", "/universities", "/programs", "/about", "/blog", "/services"];

function isHeroPage(pathname: string): boolean {
  if (HERO_PAGES.includes(pathname)) return true;
  if (/^\/universities\/[^/]+$/.test(pathname)) return true;
  if (/^\/blog\/[^/]+$/.test(pathname)) return true;
  if (/^\/programs\/[^/]+$/.test(pathname)) return true;
  return false;
}

type Icon = ComponentType<{ size?: number; className?: string; "aria-hidden"?: boolean }>;
type Item = { href: "/universities" | "/programs" | "/blog" | "/services" | "/about"; key: "universities" | "programs" | "blog" | "howWeHelp" | "about"; Icon: Icon };

const ITEMS: Item[] = [
  { href: "/universities", key: "universities", Icon: GraduationCap },
  { href: "/programs", key: "programs", Icon: BookOpen },
  { href: "/blog", key: "blog", Icon: Newspaper },
  { href: "/services", key: "howWeHelp", Icon: HandHelping },
  { href: "/about", key: "about", Icon: Info },
];

// The compact bar once the page is scrolled: two links stay, the rest go in a "More" dropdown.
const BAR = "w-full h-[54px] bg-white px-[20px] md:px-[40px] gap-[12px] md:gap-[26px]";
const INLINE = 2;

// Slides away on scroll-down and returns on scroll-up. Both take a deliberate stretch of
// scrolling first, so a small flick never makes it jump.
function useAutoHide(hold: boolean) {
  const [hidden, setHidden] = useState(false);
  useEffect(() => {
    let last = window.scrollY;
    let run = 0;
    const onScroll = () => {
      const y = window.scrollY;
      const dy = y - last;
      last = y;
      if (y < 100) {
        run = 0;
        setHidden(false);
        return;
      }
      if (dy > 0) {
        run = run > 0 ? run + dy : dy;
        if (run > 160) setHidden(true);
      } else if (dy < 0) {
        run = run < 0 ? run + dy : dy;
        if (run < -110) setHidden(false);
      }
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  return hidden && !hold;
}

function useActive() {
  const pathname = usePathname();
  return (href: string) => pathname === href || pathname.startsWith(`${href}/`);
}

/** A small dropdown: a button with a chevron, opening a panel of icon + label rows. */
function Dropdown({ label, items, icon: Lead }: { label: string; items: Item[]; icon?: Icon }) {
  const t = useTranslations("nav");
  const active = useActive();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const away = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", away);
    return () => document.removeEventListener("mousedown", away);
  }, []);
  return (
    <div ref={ref} className="relative">
      <button type="button" aria-expanded={open} onClick={() => setOpen((v) => !v)} className="flex items-center gap-[6px] rounded-full py-[6px] transition-colors hover:text-brand">
        {Lead && <Lead size={16} aria-hidden />}
        {label}
        <ChevronDown size={13} aria-hidden className={`transition-transform duration-300 ${open ? "rotate-180" : ""}`} />
      </button>
      <div
        role="menu"
        aria-hidden={!open}
        className={`absolute end-0 top-[calc(100%+12px)] z-30 w-[236px] origin-top-right rounded-[20px] bg-[#f2f2f0] p-[8px] text-ink transition duration-300 rtl:origin-top-left ${open ? "translate-y-0 opacity-100" : "pointer-events-none -translate-y-1 opacity-0"}`}
      >
        {items.map(({ href, key, Icon }) => (
          <Link key={href} href={href} role="menuitem" tabIndex={open ? 0 : -1} onClick={() => setOpen(false)} className={`flex items-center gap-[12px] rounded-[14px] px-[10px] py-[9px] text-[13px] font-semibold normal-case tracking-normal transition-colors hover:bg-white ${active(href) ? "text-brand" : ""}`}>
            <span className="grid size-[34px] shrink-0 place-items-center rounded-full bg-white">
              <Icon size={16} aria-hidden />
            </span>
            {t(key)}
          </Link>
        ))}
      </div>
    </div>
  );
}

export function SiteHeader() {
  const pathname = usePathname();
  const t = useTranslations("nav");
  const active = useActive();
  const [lifted, setLifted] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const hidden = useAutoHide(menuOpen);
  // Pages that open on a light background need dark header text.
  const bareHero =
    ["/", "/about", "/services", "/universities", "/programs", "/blog", "/contact"].includes(pathname) ||
    /^\/(blog|programs|universities|language-centres)\/[^/]+$/.test(pathname) ||
    /^\/programs\/area\/[^/]+$/.test(pathname);
  const transparent = isHeroPage(pathname) || bareHero;
  const bar = lifted && !menuOpen; // the compact floating bar
  const darkText = menuOpen || bar || (bareHero && !lifted);

  // The logo's petals vanish on green, so it turns white there.
  const logo = darkText ? "/brand/logo.png" : "/brand/logo-white.png";

  useEffect(() => {
    const onScroll = () => setLifted(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const inline = bar ? ITEMS.slice(0, INLINE) : ITEMS;
  const rest = bar ? ITEMS.slice(INLINE) : [];

  return (
    <>
      <header
        style={{
          transform: hidden ? "translateY(-115%)" : "translateY(0)",
          opacity: hidden ? 0 : 1,
          // Leaves slowly; comes back a touch later and a touch slower.
          transition: hidden
            ? "transform 900ms cubic-bezier(.4,0,.2,1), opacity 700ms ease, color 300ms"
            : "transform 750ms cubic-bezier(.22,1,.36,1) 120ms, opacity 500ms ease 120ms, color 300ms",
        }}
        className={`fixed inset-x-0 top-0 z-20 ${darkText ? "text-ink" : "text-white"} ${menuOpen ? "bg-white" : !transparent && !lifted ? "bg-brand" : "bg-transparent"}`}
      >
        <div
          className={`flex items-center font-semibold uppercase tracking-wide transition-[background-color,height,border-radius] duration-500 ease-out ${
            bar ? `${BAR} text-[13px]` : `${wrap} h-[83px] gap-[10px] text-[14px] md:gap-[42px]`
          }`}
        >
          <Link href="/" className="me-auto flex min-w-0 items-center">
            <img
              src={logo}
              alt="Malaysia2Study"
              className={`w-auto max-w-full object-contain transition-[height] duration-300 ${bar ? "h-[26px] md:h-[28px]" : "h-[32px] md:h-[46px]"}`}
            />
          </Link>
          <nav className={`hidden items-center whitespace-nowrap md:flex ${bar ? "gap-[22px]" : "gap-[30px]"}`}>
            {inline.map(({ href, key, Icon }) => {
              return (
                <Link
                  key={href}
                  href={href}
                  className={`flex items-center gap-[8px] transition-colors hover:text-brand ${active(href) && bar ? "text-brand" : ""}`}
                >
                  <Icon size={bar ? 17 : 16} aria-hidden />
                  {t(key)}
                </Link>
              );
            })}
            {bar && <Dropdown label={t("more")} items={rest} />}
          </nav>
          <LanguageSwitcher variant={darkText ? "light" : "dark"} />
          <button
            type="button"
            onClick={() => setMenuOpen((v) => !v)}
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            aria-expanded={menuOpen}
            className={`flex h-[40px] w-[40px] shrink-0 items-center justify-center rounded-full md:hidden ${darkText ? "bg-[#f4f4f2]" : "border border-white/25"}`}
          >
            {menuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
        {menuOpen && (
          <nav className="bg-white md:hidden">
            <div className={`${wrap} flex flex-col gap-[4px] pb-[20px] text-[15px] font-semibold uppercase tracking-wide`}>
              {ITEMS.map(({ href, key, Icon }) => (
                <Link key={href} href={href} onClick={() => setMenuOpen(false)} className={`flex items-center gap-[14px] rounded-[16px] px-[8px] py-[10px] hover:bg-[#f2f2f0] ${active(href) ? "text-brand" : ""}`}>
                  <span className="grid size-[38px] place-items-center rounded-full bg-[#f2f2f0]">
                    <Icon size={18} aria-hidden />
                  </span>
                  {t(key)}
                </Link>
              ))}
            </div>
          </nav>
        )}
      </header>
      {!transparent && <div className="h-[83px]" aria-hidden />}
    </>
  );
}
