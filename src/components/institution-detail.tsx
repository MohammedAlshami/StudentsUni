import type { ReactNode } from "react";
import { ArrowLeft, ArrowUpRight, type LucideIcon } from "lucide-react";
import { afterHeading, Button, ClosingBlock, h2, section, surface } from "@/components/home/ui";
import { wrap } from "@/components/marketing-ui";
import { Link } from "@/i18n/navigation";
import type { editorial } from "@/lib/editorial";

/**
 * Shared detail-page shell used by both institution types
 * (/universities/[slug] and /language-centres/[slug]).
 *
 * The owning page is responsible for loading its own data and mapping it into
 * these props — this component only renders the layout, so both pages stay
 * visually identical.
 */

export type DetailStat = {
  value: ReactNode;
  label: string;
};

export type DetailMetaItem = {
  icon?: LucideIcon;
  text: string;
  href?: string;
};

export type InstitutionDetailProps = {
  type: ReturnType<typeof editorial>;
  // header
  backHref: string;
  backLabel: string;
  coverPhoto: string | null;
  avatarUrl: string | null;
  avatarAlt: string;
  avatarFallback: string;
  badgeLabel: string;
  title: string;
  abbr?: string;
  meta: DetailMetaItem[];
  applyLabel: string;
  // quick facts
  stats: DetailStat[];
  // about
  aboutLabel: string;
  aboutText: ReactNode;
  sourcesNote?: ReactNode;
  // gallery
  gallery: string[];
  galleryLabel: string;
  galleryCaption: string;
  // main content (programmes explorer, courses table, …); lays out its own width
  contentLabel: string;
  children: ReactNode;
  // closing invitation
  ctaTitle: string;
  ctaPillLabel: string;
};

const chip = "inline-flex items-center gap-2 rounded-full bg-[#f4f4f2] px-5 py-3 text-[14px] font-medium";

export function InstitutionDetail(props: InstitutionDetailProps) {
  const { type, coverPhoto, avatarUrl, avatarAlt, stats, gallery, meta } = props;
  // The cover is already shown at the top, so the gallery holds the others.
  const photos = gallery.filter((url) => url !== coverPhoto);

  return (
    <div className={`${type.body} bg-white font-sans text-ink`}>
      {/* The back button sits at the start of the page, in line with the logo. */}
      <div className={`${wrap} pt-[112px] md:pt-[128px]`}>
        <Link href={props.backHref} className={`${chip} transition-colors hover:bg-[#e8e8e5]`}>
          <ArrowLeft size={16} className="rtl:rotate-180" /> {props.backLabel}
        </Link>
      </div>

      <header className={`${wrap} pt-10 text-center md:pt-12`}>
        <div className="flex flex-col items-center">
          {avatarUrl && avatarUrl !== coverPhoto ? (
            <img src={avatarUrl} alt="" className="h-24 w-auto max-w-[220px] object-contain" />
          ) : !avatarUrl ? (
            <span className="grid h-24 min-w-24 place-items-center rounded-[24px] bg-brand px-4 text-[24px] font-semibold text-white">{props.avatarFallback}</span>
          ) : null}
          <p className="mt-8 text-[15px] font-medium text-brand">{props.badgeLabel}</p>
          <h1 className={`${type.title} mt-5 max-w-[900px] text-balance text-[40px] leading-[1.12] md:text-[64px]`}>{props.title}</h1>
          {props.abbr && <p className="mt-4 text-[16px] text-black/50">{props.abbr}</p>}
        </div>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-2.5">
          {meta.map((item) =>
            item.href ? (
              <a key={item.text} href={item.href} target="_blank" rel="noopener noreferrer" className={`${chip} max-w-full break-all transition-colors hover:bg-[#e8e8e5]`}>
                {item.text} <ArrowUpRight size={15} className="shrink-0 rtl:-rotate-90" />
              </a>
            ) : (
              <span key={item.text} className={chip}>
                {item.icon ? <item.icon size={15} className="text-brand" /> : null}
                {item.text}
              </span>
            )
          )}
        </div>
        <div className="mt-8">
          <Button href="/contact">{props.applyLabel}</Button>
        </div>
      </header>

      {coverPhoto && (
        <div className={`${wrap} mt-16 md:mt-24`}>
          {/* Shown at its own shape, so nothing is cut off. */}
          <img src={coverPhoto} alt={avatarAlt} className="mx-auto h-auto max-h-[720px] w-auto max-w-full rounded-[24px]" />
        </div>
      )}

      <dl className={`${wrap} mt-16 grid md:mt-24 grid-cols-2 gap-3 pb-[72px] md:gap-6 lg:grid-cols-4 lg:pb-[104px]`}>
        {stats.map((stat) => (
          <div key={stat.label} className="flex flex-col-reverse justify-end gap-3 rounded-[24px] bg-[#f4f4f2] p-6 md:p-8">
            <dt className="text-[14px] text-black/55">{stat.label}</dt>
            <dd className={`${type.title} text-[21px] leading-tight md:text-[30px]`}>{stat.value}</dd>
          </div>
        ))}
      </dl>

      <section className={`${section} ${surface}`}>
        <div className={`${wrap} grid gap-8 lg:grid-cols-[1fr_1.6fr] lg:gap-24`}>
          <h2 className={`${type.title} ${h2}`}>{props.aboutLabel}</h2>
          <div>
            <p className="text-[18px] leading-[1.85] md:text-[20px]">{props.aboutText}</p>
            {props.sourcesNote && <p className="mt-8 text-[14px] leading-relaxed text-black/50">{props.sourcesNote}</p>}
          </div>
        </div>
      </section>

      {photos.length > 0 && (
        <section className={section}>
          <div className={wrap}>
            <h2 className={`${type.title} ${h2}`}>{props.galleryLabel}</h2>
            <div className={`${afterHeading} gap-6 ${photos.length > 2 ? "columns-1 sm:columns-2 lg:columns-3" : "columns-1 sm:columns-2"}`}>
              {photos.map((url) => (
                <img key={url} src={url} alt={avatarAlt} loading="lazy" className="mb-6 h-auto w-full break-inside-avoid rounded-[20px]" />
              ))}
            </div>
            <p className="mt-2 text-[13px] text-black/50">{props.galleryCaption}</p>
          </div>
        </section>
      )}
      {/* With no extra photos, the credit for the cover still needs to show. */}
      {photos.length === 0 && coverPhoto && gallery.length > 0 && <p className={`${wrap} pt-6 text-[13px] text-black/50`}>{props.galleryCaption}</p>}

      <section className="pt-[88px] md:pt-[144px]">
        <h2 className={`${type.title} ${h2} px-[1.3rem] text-center`}>{props.contentLabel}</h2>
        {props.children}
      </section>

      <ClosingBlock className={type.title} title={props.ctaTitle} button={props.ctaPillLabel} />
    </div>
  );
}
