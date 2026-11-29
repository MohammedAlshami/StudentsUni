import { Link } from "@/i18n/navigation";
import type { BlogPostSummary } from "@/lib/content";

export const formatPostDate = (iso: string, locale: string, month: "short" | "long" = "short") =>
  new Date(iso).toLocaleDateString({ ar: "ar", zh: "zh-CN" }[locale] ?? "en-MY", { day: "numeric", month, year: "numeric" });

/** A white article card for grey surfaces. */
export function PostCard({ post, locale, readTime, titleClass }: { post: BlogPostSummary; locale: string; readTime: string; titleClass: string }) {
  return (
    <Link href={`/blog/${post.slug}`} className="group flex flex-col rounded-[24px] bg-white p-3">
      <div className="overflow-hidden rounded-[16px]">
        <img src={post.coverImage} alt="" loading="lazy" className="aspect-[4/3] w-full object-cover transition-transform duration-500 group-hover:scale-[1.04]" />
      </div>
      <div className="flex flex-1 flex-col px-4 pb-4 pt-6">
        <p className="text-[14px] font-medium text-brand">{post.category}</p>
        <h2 dir="auto" className={`${titleClass} mt-3 text-[24px] leading-[1.3] group-hover:text-brand`}>{post.title}</h2>
        <p dir="auto" className="mb-6 mt-3 line-clamp-3 text-[15px] leading-[1.75] text-black/60">{post.excerpt}</p>
        <p className="mt-auto text-[13px] text-black/50">{formatPostDate(post.date, locale)} · {readTime}</p>
      </div>
    </Link>
  );
}
