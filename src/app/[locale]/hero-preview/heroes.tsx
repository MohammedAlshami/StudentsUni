// TEMPORARY design drafts for picking a home page hero. English only.
// Each one follows a reference layout. Photos are from Unsplash, characters from
// Open Doodles. No glassmorphism: every card and button is solid.
import { ArrowRight, ArrowUpRight, Calendar, ChevronDown, Heart, Menu, Phone, Play, Plus, Search, Sparkles } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { UNIVERSITY_LOGOS } from "@/lib/university-images";

export const FONTS_URL =
  "https://fonts.googleapis.com/css2?family=Chewy&family=Inter+Tight:wght@300;400;500;600;700&family=Newsreader:opsz,wght@6..72,400;6..72,500&family=Poppins:wght@400;500;600&family=Titillium+Web:wght@400;600;700&display=swap";

const inter = "font-['Inter_Tight']";
const poppins = "font-['Poppins']";
const serif = "font-['Newsreader']";
const chunky = "font-['Chewy']";
const titillium = "font-['Titillium_Web']";

export type Facts = { universities: number; programmes: string };

const photo = (id: string, w: number, h: number, extra = "") =>
  `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${w}&h=${h}&q=80${extra}`;

const FACES = ["photo-1749700332258-775b1b6b9cd5", "photo-1492462543947-040389c4a66c", "photo-1752650733356-f4cf951a3623", "photo-1531750026848-8ada78f641c2"];
const face = (i: number) => photo(FACES[i], 120, 120, "&crop=faces");
const LOGOS = ["um", "ukm", "usm", "upm", "utm", "taylors", "apu"].filter((s) => UNIVERSITY_LOGOS[s]);
const LINKS = [["Universities", "/universities"], ["Programmes", "/programs"], ["Blog", "/blog"], ["About", "/about"]] as const;

function Brand({ light = false, className = "" }: { light?: boolean; className?: string }) {
  return (
    <Link href="/" className={`flex items-center gap-2 font-semibold tracking-tight ${className}`}>
      <img src={light ? "/logo-light.svg" : "/logo.svg"} alt="" className="h-[1.3em] w-auto" />
      Malaysia2Study
    </Link>
  );
}

function Links({ className = "", carets = false }: { className?: string; carets?: boolean }) {
  return (
    <div className={`hidden items-center gap-10 md:flex ${className}`}>
      {LINKS.map(([label, href]) => (
        <Link key={href} href={href} className="flex items-center gap-1.5 hover:opacity-70">
          {label}
          {carets && <ChevronDown size={14} />}
        </Link>
      ))}
    </div>
  );
}

function Faces({ count, size, children }: { count: number; size: string; children?: React.ReactNode }) {
  return (
    <div className="flex">
      {FACES.slice(0, count).map((id, i) => (
        <img key={id} src={face(i)} alt="" className={`-ms-2.5 rounded-full border-2 border-white object-cover first:ms-0 ${size}`} />
      ))}
      {children}
    </div>
  );
}

function LogoRow({ label, className = "" }: { label?: string; className?: string }) {
  return (
    <div className={`px-6 text-center ${className}`}>
      {label && <p className="mb-6 text-[18px]">{label}</p>}
      <div className="flex flex-wrap items-center justify-center gap-x-16 gap-y-4">
        {LOGOS.map((s) => (
          <img key={s} src={UNIVERSITY_LOGOS[s]} alt={s.toUpperCase()} className="h-10 max-w-[130px] object-contain" />
        ))}
      </div>
    </div>
  );
}

/* 1. Reference: Execora */
function CardHero({ universities }: Facts) {
  return (
    <section className={`${inter} flex h-screen min-h-[760px] flex-col bg-white text-[#111]`}>
      <nav className="flex items-center justify-between gap-3 md:grid md:grid-cols-[1fr_auto_1fr] px-6 py-5 md:px-10">
        <Brand className="text-[18px] md:text-[23px]" />
        <Links className="text-[15px]" />
        <div className="col-start-3 flex justify-end gap-2.5">
          <Link href="/contact" className="whitespace-nowrap rounded-full border border-black/10 px-4 py-2.5 text-[13px] font-medium md:px-5 md:py-3 md:text-[15px]">Contact Us</Link>
          <Link href="/contact" aria-label="Call us" className="hidden h-[50px] w-[50px] place-items-center rounded-full border border-black/10 md:grid"><Phone size={18} fill="currentColor" /></Link>
        </div>
      </nav>
      <div className="relative mx-4 mb-8 flex-1 overflow-hidden rounded-[44px] text-white md:mx-8">
        <img src={photo("photo-1713946598467-fcf9332c56ea", 2000, 1200)} alt="" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-[linear-gradient(32deg,#6fb512_0%,rgba(111,181,18,.92)_18%,rgba(111,181,18,.35)_42%,transparent_62%)]" />
        <div className="absolute bottom-10 left-6 max-w-[680px] md:bottom-14 md:left-10">
          <h1 className="text-[46px] leading-[1.15] tracking-[-.03em] md:text-[66px]">Study in Malaysia.<br />Start with Clarity.</h1>
          <p className="mt-4 max-w-[480px] text-[17px] leading-relaxed text-white/90">Compare universities, check fees, and get free guidance from search to registration.</p>
          <Link href="/contact" className="mt-7 inline-flex items-center gap-3 rounded-full bg-white px-7 py-3.5 text-[15px] font-medium text-[#111]">Talk to Us <ArrowRight size={17} /></Link>
        </div>
        <div className="absolute bottom-10 right-10 hidden w-[200px] rounded-3xl bg-[#3f4a22] p-5 lg:block">
          <Faces count={3} size="h-10 w-10">
            <span className="-ms-2.5 grid h-10 w-10 place-items-center rounded-full border-2 border-white bg-[#6fb512]"><Plus size={18} /></span>
          </Faces>
          <p className="mt-5 text-[34px] leading-none">{universities}</p>
          <p className="mt-2 text-[14px] leading-snug text-white/80">Universities you can explore.</p>
        </div>
      </div>
    </section>
  );
}

/* 2. Reference: Mindly */
function SoftHero() {
  const side = "w-[300px] bg-[#f7f6f4]";
  const cards = [
    { q: "What can I study with my results?", face: 0, href: "/programs", c: `${side} -rotate-[10deg] translate-y-12 translate-x-4`, note: "Browse programmes" },
    { q: "How do I choose the right university?", face: -1, href: "/universities", c: "z-10 w-[300px] bg-[#ecebfb]", note: "Compare universities" },
    { q: "How much will studying in Malaysia cost?", face: 2, href: "/programs", c: `${side} rotate-[12deg] translate-y-12 -translate-x-4`, note: "See programme fees" },
  ];
  return (
    <section className={`${inter} relative flex h-screen min-h-[760px] flex-col overflow-hidden bg-[linear-gradient(100deg,#d9d7f4_0%,#f5f4f5_42%,#f6f0e2_100%)] text-[#0d0d14]`}>
      <div className="pointer-events-none absolute inset-0 bg-[repeating-linear-gradient(90deg,transparent_0_79px,#fff_79px_80px),repeating-linear-gradient(0deg,transparent_0_79px,#fff_79px_80px)] opacity-60 [mask-image:linear-gradient(transparent_20%,black_90%)]" />
      <nav className="relative flex items-center justify-between gap-3 md:grid md:grid-cols-[1fr_auto_1fr] px-6 py-8 md:px-24">
        <Brand className={`${serif} text-[20px] md:text-[28px]`} />
        <Links className="text-[15px] text-black/70" />
        <Link href="/contact" className="col-start-3 justify-self-end whitespace-nowrap rounded-full bg-[#1c1c1e] px-4 py-2.5 text-[13px] md:px-7 md:py-3.5 md:text-[15px] font-medium text-white">Get Started</Link>
      </nav>
      <div className="relative px-6 pt-[6vh] text-center">
        <h1 className={`${serif} text-[46px] leading-[1.12] tracking-[-.015em] md:text-[68px]`}>Your future deserves<br />a place that feels right</h1>
        <p className="mx-auto mt-6 max-w-[520px] text-[17px] leading-relaxed text-black/60">Explore universities, compare programmes, and ask us anything, all in one simple place.</p>
        <div className="mt-8 flex justify-center gap-3">
          <Link href="/universities" className="rounded-full bg-[#1c1c1e] px-8 py-4 text-[15px] font-medium text-white">Start Here</Link>
          <Link href="/programs" className="rounded-full bg-[#eef0ee] px-10 py-4 text-[15px] font-medium">Explore</Link>
        </div>
      </div>
      <span className="absolute left-[21%] top-[56%] hidden h-16 w-16 place-items-center rounded-full bg-white shadow-xl md:grid"><span className="grid h-11 w-11 place-items-center rounded-full bg-[#ffd54a] text-white"><Sparkles size={20} /></span></span>
      <span className="absolute right-[15%] top-[24%] hidden h-[72px] w-[72px] place-items-center rounded-full bg-white shadow-xl md:grid"><span className="grid h-12 w-12 place-items-center rounded-full bg-[#9d96e6] text-white"><Heart size={20} fill="currentColor" /></span></span>
      <div className="relative mt-auto flex h-[270px] items-start justify-center">
        <svg aria-hidden viewBox="0 0 160 130" className="absolute left-[calc(50%-390px)] top-[-26px] hidden w-[170px] md:block">
          <path d="M8 130C4 70 28 38 56 34c-2-22 28-26 32-6 34-4 66 34 64 102Z" fill="#b9b3f2" />
          <ellipse cx="68" cy="70" rx="12" ry="15" fill="#fff" /><ellipse cx="96" cy="66" rx="12" ry="15" fill="#fff" />
          <circle cx="71" cy="72" r="7" fill="#17171f" /><circle cx="99" cy="68" r="7" fill="#17171f" />
        </svg>
        {cards.map((card) => (
          <Link key={card.q} href={card.href} className={`relative flex h-[320px] shrink-0 flex-col items-center rounded-[22px] border-[3px] border-white px-7 pt-12 text-center shadow-[0_22px_50px_rgba(40,36,90,.16)] ${card.c}`}>
            {card.face >= 0 ? (
              <img src={face(card.face)} alt="" className="h-14 w-14 rounded-full object-cover" />
            ) : (
              <span className="grid h-14 w-14 place-items-center rounded-full bg-white"><img src="/logo.svg" alt="" className="w-9" /></span>
            )}
            <span className={`${serif} mt-6 text-[25px] leading-[1.15]`}>{card.q}</span>
            <span className="mt-4 text-[13px] text-black/50">{card.note}</span>
          </Link>
        ))}
      </div>
    </section>
  );
}

/* 3. Reference: Ouaken */
function StudioHero({ universities, programmes }: Facts) {
  return (
    <section className={`${inter} flex h-screen min-h-[860px] flex-col bg-white text-[#111]`}>
      <div className="bg-[#b5f5c0] py-2.5 text-center text-[14px] text-[#12451f]">Free guidance from search to registration</div>
      <div className="relative flex-1 overflow-hidden text-white">
        <img src={photo("photo-1650347683799-c2e44df2859c", 2200, 1300)} alt="" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-[linear-gradient(70deg,rgba(30,18,10,.8)_0%,rgba(30,18,10,.35)_50%,rgba(30,18,10,.18)_100%)]" />
        <nav className="relative flex items-center justify-between gap-3 md:grid md:grid-cols-[1fr_auto_1fr] px-6 py-7 md:px-[60px]">
          <Brand light className="text-[19px] md:text-[30px]" />
          <Links className="text-[15px]" />
          <Link href="/contact" className="col-start-3 justify-self-end whitespace-nowrap rounded-full bg-[#4a3a2e] px-4 py-2.5 text-[13px] md:px-6 md:py-3 md:text-[15px]">Contact us</Link>
        </nav>
        <div className="absolute bottom-14 left-6 max-w-[660px] md:left-[60px]">
          <h1 className="text-[48px] font-light leading-[1.06] tracking-[-.025em] md:text-[72px]">Study in Malaysia<br />the smart way</h1>
          <p className="mt-4 max-w-[460px] text-[18px] leading-snug text-white/90">Compare programmes and fees in one place, with free help when you apply.</p>
          <div className="mt-8 flex items-center gap-2.5">
            <Link href="/universities" className="rounded-full bg-white px-8 py-4 text-[16px] font-medium text-[#111]">Find a University</Link>
            <Link href="/universities" aria-label="Find a university" className="grid h-14 w-14 place-items-center rounded-full bg-white text-[#111]"><ArrowUpRight size={20} /></Link>
          </div>
        </div>
        <div className="absolute bottom-14 right-[60px] hidden w-[350px] grid-cols-2 gap-1.5 text-[#111] lg:grid">
          <div className="relative col-span-2 h-[190px] overflow-hidden rounded-[22px] bg-white p-4">
            <p className="w-[170px] text-[21px] font-medium leading-[1.05] tracking-tight">Find your programme the easy way</p>
            <p className="mt-2 w-[160px] text-[12px] leading-snug text-black/50">Search by field and study level</p>
            <Link href="/programs" className="absolute bottom-4 left-4 rounded-full bg-black px-4 py-2 text-[12px] text-white">Learn More</Link>
            <img src={photo("photo-1665567032056-4d22d92638da", 360, 420)} alt="" className="absolute bottom-3 right-3 top-3 w-[145px] rounded-2xl object-cover" />
          </div>
          <div className="relative h-[150px] overflow-hidden rounded-[22px] bg-white p-4">
            <img src="https://upload.wikimedia.org/wikipedia/commons/8/80/World_map_-_low_resolution.svg" alt="" className="absolute inset-x-2 top-3 w-[155px] opacity-15" />
            <p className="absolute bottom-8 text-[24px] font-semibold">3</p>
            <p className="absolute bottom-3.5 text-[11px] text-black/50">Languages on our site</p>
          </div>
          <div className="relative h-[150px] rounded-[22px] bg-white p-4">
            <p className="text-[26px] font-semibold">{programmes}</p>
            <p className="mt-1 border-t border-black/10 pt-2 text-[11px] text-black/50">Programmes at {universities} universities</p>
            <div className="absolute bottom-4"><Faces count={3} size="h-8 w-8" /></div>
          </div>
        </div>
      </div>
      <LogoRow label="Universities you can explore" className="py-7" />
    </section>
  );
}

/* 4. Reference: Aura */
function EditorialHero({ universities }: Facts) {
  const tiles = ["photo-1627556704290-2b1f5853ff78", "photo-1523240795612-9a054b0db644", "photo-1665567032056-4d22d92638da", "photo-1749700332258-775b1b6b9cd5", "photo-1761781342506-30f68c930a16", "photo-1523580846011-d3a5bc25702b", "photo-1658235081452-c2ded30b8d9f"];
  const times = "font-['Times_New_Roman',_'Liberation_Serif',_serif]";
  return (
    <section className={`${poppins} flex h-screen min-h-[900px] flex-col overflow-hidden bg-white text-black`}>
      <nav className="flex items-center justify-between px-6 py-8 md:px-[100px]">
        <Brand className="text-[18px] md:text-[23px]" />
        <div className="flex items-center gap-2.5">
          <div className="hidden gap-6 rounded-full bg-[#f5f5f5] px-5 py-3 md:flex"><Link href="/universities" aria-label="Search"><Search size={16} /></Link><Link href="/contact" aria-label="Book a consultation"><Calendar size={16} /></Link></div>
          <Link href="/about" className="flex items-center gap-3 rounded-full bg-[#f5f5f5] px-5 py-3 text-[14px]">Menu <Menu size={16} /></Link>
        </div>
      </nav>
      <div className="flex items-center justify-center gap-5">
        <p><span className="block text-[16px] font-semibold text-[#1c39d6]">{universities}</span><span className="block text-[11px] text-black/40">Universities</span></p>
        <Faces count={4} size="h-10 w-10" />
        <Link href="/universities" aria-label="See universities" className="text-[#1c39d6]"><ArrowRight size={22} /></Link>
      </div>
      <p className="mx-auto mt-5 max-w-[470px] px-6 text-center text-[16px] leading-[1.5]">We help you find the right university, compare programmes, and take the next step with confidence.</p>
      <div className="relative mx-auto mt-3 w-fit px-4">
        <h1 className={`${times} text-[clamp(62px,10.5vw,168px)] uppercase leading-[.9] tracking-[-.045em]`}>
          <span className="block md:pe-[1.7em]">Study in</span>
          <span className="flex items-center justify-end gap-8">
            <span className={`${poppins} hidden items-center gap-2.5 normal-case tracking-normal md:flex`}>
              <Link href="/universities" className="whitespace-nowrap rounded-full bg-black px-7 py-4 text-[14px] leading-5 text-white">Get Started</Link>
              <Link href="/services" aria-label="How we help" className="grid h-[52px] w-[52px] place-items-center rounded-full bg-black text-white"><Play size={16} fill="currentColor" /></Link>
            </span>
            Malaysia!
          </span>
        </h1>
        <p className="absolute right-0 top-[14%] hidden border-s-[3px] border-[#9aa7f0] bg-gradient-to-r from-[#eef0fd] to-white py-2.5 pe-8 ps-3.5 text-[14px] font-medium leading-snug lg:block">Based on<br />your needs</p>
      </div>
      <Link href="/universities" className="mx-auto mt-4 rounded-full bg-black px-7 py-3 text-[14px] text-white md:hidden">Get Started</Link>
      <LogoRow className="mt-auto py-7 opacity-50 grayscale" />
      <div className="mt-auto flex justify-center gap-3">
        {tiles.map((id) => <img key={id} src={photo(id, 520, 440)} alt="" className="h-[220px] w-[262px] shrink-0 rounded-t-[56px] object-cover" />)}
      </div>
    </section>
  );
}

/* 5. Reference: Pet Shelter */
const SCENE = [
  { art: "Reading", blob: "#e3dbf3", at: "left-[8%] top-[11%] w-[17%]", shape: "46% 54% 60% 40% / 55% 45% 55% 45%" },
  { art: "Doggie", blob: "#fde6de", at: "left-[41%] top-[10%] w-[18%]", shape: "55% 45% 40% 60% / 60% 50% 50% 40%" },
  { art: "Jumping", blob: "#bfe9d7", at: "right-[5%] top-[7%] w-[22%]", shape: "60% 40% 52% 48% / 48% 58% 42% 52%" },
  { art: "DogJump", blob: "#fde3da", at: "left-[3%] bottom-[9%] w-[23%]", shape: "42% 58% 55% 45% / 52% 42% 58% 48%" },
  { art: "Selfie", blob: "#d6edf4", at: "left-[38%] -bottom-[7%] w-[24%]", shape: "50% 50% 38% 62% / 62% 56% 44% 38%" },
  { art: "SittingReading", blob: "#fde3da", at: "right-[4%] bottom-[8%] w-[22%]", shape: "55% 45% 48% 52% / 44% 60% 40% 56%" },
];

function PlayfulHero() {
  return (
    <section className={`${poppins} relative flex h-screen min-h-[780px] flex-col overflow-hidden bg-[#f6f4e8] text-[#222c60]`}>
      <svg aria-hidden viewBox="0 0 1440 860" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 h-full w-full fill-none stroke-[#f0a088]" strokeWidth="1.3">
        <path d="M0 440C140 330 250 410 340 330S600 150 770 260s440 120 670-120M930 0c-40 120 40 220 200 200s230 40 310 190M0 590c120-40 190 90 330 100" />
        <ellipse cx="715" cy="455" rx="370" ry="235" transform="rotate(-5 715 455)" /><ellipse cx="725" cy="450" rx="362" ry="226" transform="rotate(2 725 450)" /><ellipse cx="708" cy="462" rx="378" ry="222" transform="rotate(-9 708 462)" />
      </svg>
      <nav className="relative z-10 flex items-center justify-between px-6 py-8 md:px-[52px]">
        <Brand className={`${chunky} text-[27px] !font-normal`} />
        <Links className="!gap-[88px] text-[15px]" />
        <Link href="/contact" className="rounded-full border-2 border-[#222c60] px-6 py-2 text-[14px] font-semibold">Contact us</Link>
      </nav>
      {SCENE.map((s) => (
        <div key={s.art} className={`pointer-events-none absolute hidden aspect-[1.15] place-items-center md:grid ${s.at}`} style={{ background: s.blob, borderRadius: s.shape }}>
          <img src={`/hero-preview/${s.art}.svg`} alt="" className="w-[118%] max-w-none" />
        </div>
      ))}
      <div className="relative flex flex-1 flex-col items-center justify-center px-6 pb-10 text-center">
        <h1 className={`${chunky} text-[76px] leading-none md:text-[clamp(90px,10.5vw,160px)]`}>Find your uni</h1>
        <p className="mt-5 max-w-[420px] text-[17px] leading-[1.6]">Explore universities and programmes in Malaysia. Find your next step here!</p>
        <Link href="/universities" className="mt-6 rounded-[50%/60%] bg-[#222c60] px-14 py-4 text-[16px] font-semibold text-white">Get started</Link>
      </div>
    </section>
  );
}

/* 6. Bonus. Reference: BlueOrange */
function PearlHero({ universities, programmes }: Facts) {
  return (
    <section className={`${titillium} flex h-screen min-h-[820px] flex-col bg-white p-4 text-[#0b0d12] md:p-5`}>
      <div className="relative flex-1 overflow-hidden rounded-[34px] bg-[#f2f2f4]">
        <img src={photo("photo-1618005198919-d3d4b5a92ead", 2200, 1300)} alt="" className="absolute inset-x-0 bottom-0 h-[76%] w-full object-cover opacity-70 brightness-110 saturate-[.6] [mask-image:linear-gradient(transparent,black_55%)]" />
        <nav className="relative flex items-center justify-between gap-3 md:grid md:grid-cols-[1fr_auto_1fr] px-6 py-7 md:px-[44px]">
          <Brand className="text-[18px] md:text-[27px]" />
          <Links carets className="rounded-full border border-[#e4e4e8] bg-[#f8f8f9] px-8 py-3.5 text-[16px] font-semibold" />
          <Link href="/contact" className="col-start-3 justify-self-end whitespace-nowrap rounded-full bg-black px-4 py-2.5 text-[13px] md:px-7 md:py-3.5 md:text-[15px] font-semibold text-white">Contact Us</Link>
        </nav>
        <div className="relative grid gap-6 px-6 pt-8 md:grid-cols-2 md:px-[44px]">
          <div>
            <span className="inline-block rounded-full bg-white px-3.5 py-1.5 text-[14px] font-semibold text-[#16406e] shadow-sm">Study in Malaysia</span>
            <h1 className="mt-4 text-[48px] font-semibold leading-[1.08] tracking-[-.015em] md:text-[72px]">Turning Plans into<br />University Places</h1>
          </div>
          <div className="pt-10 md:ps-10">
            <p className="max-w-[580px] text-[18px] leading-[1.6] text-black/75">Compare {programmes} programmes across {universities} universities, with free guidance from search to registration.</p>
            <Link href="/universities" className="mt-6 inline-flex items-center gap-3 rounded-full bg-[#ffb01f] px-7 py-4 text-[16px] font-semibold">Get Started <ArrowUpRight size={18} /></Link>
          </div>
        </div>
      </div>
      <LogoRow className="hidden pb-3 pt-8 md:block" />
    </section>
  );
}

export const HEROES = [
  { name: "Execora style", Component: CardHero },
  { name: "Mindly style", Component: SoftHero },
  { name: "Ouaken style", Component: StudioHero },
  { name: "Aura style", Component: EditorialHero },
  { name: "Pet Shelter style", Component: PlayfulHero },
  { name: "BlueOrange style", Component: PearlHero },
];
