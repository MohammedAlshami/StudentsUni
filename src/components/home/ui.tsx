// The shared pieces of the home page: one heading, one button, one surface.
import { ArrowUpRight } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "@/i18n/navigation";

export const section = "py-[88px] md:py-[144px]";
/** Space between a section heading and its content. */
export const afterHeading = "mt-12 md:mt-16";
export const h2 = "text-[38px] leading-[1.1] md:text-[52px]";
export const surface = "bg-[#f4f4f2]";

export function SectionHeading({ title, className, action, onSurface = false }: { title: ReactNode; className: string; action?: { href: string; label: string }; onSurface?: boolean }) {
  return (
    <div className="flex flex-col items-start gap-6 md:flex-row md:items-end md:justify-between">
      <h2 className={`${className} ${h2} max-w-[620px]`}>{title}</h2>
      {action && <Button href={action.href} variant={onSurface ? "white" : "grey"}>{action.label}</Button>}
    </div>
  );
}

const BUTTONS = {
  solid: "bg-brand text-white hover:bg-brand-dark",
  /** Quiet buttons: grey on white, white on grey. */
  grey: "bg-[#f4f4f2] hover:bg-brand-dark hover:text-white",
  white: "bg-white hover:bg-brand-dark hover:text-white",
};

export function Button({ href, children, variant = "solid" }: { href: string; children: ReactNode; variant?: keyof typeof BUTTONS }) {
  return (
    <Link href={href} className={`inline-flex shrink-0 items-center gap-2.5 rounded-full px-7 py-4 text-[14px] font-medium transition-colors ${BUTTONS[variant]}`}>
      {children}
      <ArrowUpRight size={16} className="rtl:-rotate-90" />
    </Link>
  );
}

/** The final invitation at the bottom of a page. */
export function ClosingBlock({ title, className, button, body }: { title: ReactNode; className: string; button: string; body?: string }) {
  return (
    <section className={section}>
      <div className="mx-auto w-[calc(100%-2.6rem)] max-w-[760px] text-center">
        <h2 className={`${className} text-balance text-[42px] leading-[1.12] md:text-[64px]`}>{title}</h2>
        {body && <p className="mx-auto mt-7 max-w-[500px] text-[16px] leading-[1.75] text-black/60 md:text-[17px]">{body}</p>}
        <div className="mt-12">
          <Button href="/contact">{button}</Button>
        </div>
      </div>
    </section>
  );
}

/** A tall Unsplash photo, requested by width only so it is never cropped. Use 2:3 originals. */
export function TallPhoto({ id, className = "" }: { id: string; className?: string }) {
  return <img src={`https://images.unsplash.com/${id}?auto=format&w=700&q=80`} alt="" width={700} height={1050} className={`h-auto w-full rounded-[20px] ${className}`} />;
}

/** The centred heading at the top of an inner page. */
export function PageIntro({ title, subtitle, className }: { title: ReactNode; subtitle: ReactNode; className: string }) {
  return (
    <header className="px-[1.3rem] pt-[140px] text-center md:pt-[200px]">
      <h1 className={`${className} mx-auto max-w-[860px] text-balance text-[48px] leading-[1.08] md:text-[80px]`}>{title}</h1>
      <p className="mx-auto mt-8 max-w-[560px] text-[16px] leading-[1.7] text-black/60 md:text-[17px]">{subtitle}</p>
    </header>
  );
}
