import type { ReactNode } from "react";
import { PageIntro } from "@/components/home/ui";

// Wide ribbons sweeping down from the top corners, behind the heading. They are drawn in the
// brand colour and its tints, and each one draws itself in a beat after the last.

const H = 680;
const BLUE = "var(--color-brand)";
const SOFT = "color-mix(in srgb, var(--color-brand) 20%, white)";
const PALE = "color-mix(in srgb, var(--color-brand) 11%, white)";

function Side() {
  return (
    <g fill="none" strokeLinecap="round" className="art-draw">
      {Array.from({ length: 3 }, (_, i) => (
        <path
          key={i}
          pathLength={1}
          d={`M${-150 + i * 110} -30C${60 + i * 64} 190 ${-110 + i * 74} 420 ${90 + i * 50} ${H + 40}`}
          strokeWidth={34}
          style={{ animationDelay: `${i * 48}ms`, stroke: i === 2 ? BLUE : i % 2 ? PALE : SOFT, strokeOpacity: i === 2 ? 0.35 : 0.8 }}
        />
      ))}
    </g>
  );
}

// One ribbon group per side, sized to the screen width (not stretched to fill it), so on a
// phone a slim set still hugs each edge and on wide monitors it stays a fixed size.
const SIDE = "pointer-events-none absolute top-0 -z-10 aspect-[300/680] w-[clamp(84px,19vw,300px)] [mask-image:linear-gradient(to_bottom,#000_72%,transparent)]";

export default function ProgramsHero({ className, title, subtitle }: { className: string; title: ReactNode; subtitle: ReactNode }) {
  return (
    <div className="relative isolate overflow-x-clip">
      <style>{`.art-draw path{stroke-dasharray:1;animation:art-draw 1.6s cubic-bezier(.33,0,.15,1) backwards}@keyframes art-draw{from{stroke-dashoffset:1;stroke-opacity:0}}@media(prefers-reduced-motion:reduce){.art-draw path{animation:none}}`}</style>
      <svg aria-hidden viewBox={`0 0 300 ${H}`} className={`${SIDE} left-0`}>
        <Side />
      </svg>
      <svg aria-hidden viewBox={`0 0 300 ${H}`} className={`${SIDE} right-0 -scale-x-100`}>
        <Side />
      </svg>
      <PageIntro className={className} title={title} subtitle={subtitle} />
    </div>
  );
}
