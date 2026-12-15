// The subject-area cards on /programs.
import { ArrowUpRight } from "lucide-react";
import { wrap } from "@/components/marketing-ui";
import { Link } from "@/i18n/navigation";
import type { ProgramArea } from "@/lib/program-areas";

export type DraftCard = {
  area: ProgramArea;
  name: string;
  count: number;
  /** "221 programmes", in the visitor's language. */
  countLabel: string;
  /** Just the word: "programmes". */
  unit: string;
  examples: string[];
  href: string;
  /** Three photos; the first is the cover. */
  images: string[];
};

type Props = { cards: DraftCard[]; title: string };

const arrow = <ArrowUpRight size={16} className="rtl:-rotate-90" />;

/** The round arrow every card ends with, so each one reads as clickable. */
function Go({ className = "bg-[var(--tint)] text-ink group-hover:bg-brand group-hover:text-white" }: { className?: string }) {
  return <span className={`grid h-11 w-11 shrink-0 place-items-center rounded-full transition-colors ${className}`}>{arrow}</span>;
}

/** A photo in the end-side corner of its card. It fades out smoothly: diagonally towards the card's middle, and along its two far edges. */
function CornerPhoto({ src, top, rtl, className }: { src: string; top: boolean; rtl: boolean; className: string }) {
  const diag = top ? (rtl ? "315deg" : "45deg") : rtl ? "225deg" : "135deg";
  const mask = [
    `linear-gradient(${diag}, transparent 14%, #000 60%)`,
    `linear-gradient(${top ? "to top" : "to bottom"}, transparent, #000 30%)`,
    `linear-gradient(${rtl ? "to left" : "to right"}, transparent, #000 30%)`,
  ].join(", ");
  return (
    <span
      aria-hidden
      className={`pointer-events-none absolute end-0 overflow-hidden ${top ? "top-0" : "bottom-0"} ${className}`}
      style={{ maskImage: mask, WebkitMaskImage: mask, maskComposite: "intersect", WebkitMaskComposite: "source-in" }}
    >
      <img src={src} alt="" loading="lazy" className="h-full w-full object-cover transition-transform duration-700 group-hover:scale-[1.05]" />
    </span>
  );
}

/** 3. Light grey cards; the photo rises from the bottom corner and fades out through a pattern. */
export function AreaCards({ cards, title, rtl }: Props & { rtl: boolean }) {
  return (
    <section className="py-[56px] md:py-[88px]">
      <ul className={`${wrap} grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3`}>
        {cards.map((c) => (
          <li key={c.area}>
            <Link href={c.href} className="group relative flex h-full min-h-[300px] flex-col overflow-hidden rounded-[28px] bg-[#f2f2f0] p-8 transition-colors hover:bg-[#ebebe8]">
              <CornerPhoto src={c.images[0]} top={false} rtl={rtl} className="h-[78%] w-[66%]" />
              <h2 className={`${title} relative z-10 max-w-[75%] text-[28px] leading-[1.15]`}>{c.name}</h2>
              <p className="relative z-10 mt-3 text-[14px] font-medium text-brand">{c.countLabel}</p>
              <span className="relative z-10 mt-auto">
                <Go className="bg-white text-ink group-hover:bg-brand group-hover:text-white" />
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
