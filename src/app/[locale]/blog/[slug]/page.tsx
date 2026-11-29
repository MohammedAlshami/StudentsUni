import { ArrowLeft, Plus } from "lucide-react";
import { notFound } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { afterHeading, ClosingBlock, h2, section, surface } from "@/components/home/ui";
import { wrap } from "@/components/marketing-ui";
import { formatPostDate, PostCard } from "@/components/post-card";
import { Link } from "@/i18n/navigation";
import { getBlogPost, getBlogPosts } from "@/lib/content";
import { editorial } from "@/lib/editorial";

const column = "mx-auto w-[calc(100%-2.6rem)] max-w-[740px]";

export function generateStaticParams() {
  return []; // rendered on first visit, then cached
}

export default async function BlogPostPage({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("blogPage");
  const tFilters = await getTranslations("filters");
  const tCommon = await getTranslations("common");
  const post = await getBlogPost(slug);
  if (!post) notFound();

  const type = editorial(locale);
  const others = (await getBlogPosts()).filter((p) => p.slug !== slug);
  // Same category first, topped up with the newest of the rest.
  const related = [...others.filter((p) => p.category === post.category), ...others.filter((p) => p.category !== post.category)].slice(0, 3);
  const readTime = (min: number) => tFilters("readTime", { min });

  return (
    <div className={`${type.body} bg-white font-sans text-ink`}>
      <article>
        <div className={`${wrap} pt-[112px] md:pt-[128px]`}>
          <Link href="/blog" className="inline-flex items-center gap-2 rounded-full bg-[#f4f4f2] px-5 py-2.5 text-[14px] font-medium transition-colors hover:bg-[#e8e8e5]">
            <ArrowLeft size={16} className="rtl:rotate-180" /> {t("allArticles")}
          </Link>
        </div>

        <header className={`${column} pt-10 text-center md:pt-12`}>
          <p className="text-[15px] font-medium text-brand">{post.category}</p>
          <h1 dir="auto" className={`${type.title} mt-5 text-balance text-[40px] leading-[1.12] md:text-[60px]`}>{post.title}</h1>
          <p dir="auto" className="mx-auto mt-7 max-w-[600px] text-[17px] leading-[1.75] text-black/60">{post.excerpt}</p>
          <p className="mt-8 text-[14px] text-black/50">
            <bdi>{post.author}</bdi> · {formatPostDate(post.date, locale, "long")} · {readTime(post.readTimeMin)}
          </p>
        </header>

        {/* The cover keeps its own shape, so it is shown whole. */}
        <div className="mx-auto mt-14 w-[calc(100%-2.6rem)] max-w-[1040px] md:mt-20">
          <img src={post.coverImage} alt="" className="h-auto w-full rounded-[24px]" />
        </div>

        <div dir="auto" className={`${column} py-[72px] md:py-[104px]`}>
          {post.intro.map((paragraph) => (
            <p key={paragraph} className="mb-6 text-[19px] leading-[1.85] md:text-[21px]">{paragraph}</p>
          ))}

          {post.sections.map((part) => (
            <section key={part.heading} className="mt-16">
              <h2 className={`${type.title} text-[30px] leading-[1.25] md:text-[36px]`}>{part.heading}</h2>
              {part.paragraphs.map((paragraph) => (
                <p key={paragraph} className="mt-6 text-[17px] leading-[1.9] text-black/70">{paragraph}</p>
              ))}
              {part.list && (
                <ul className="mt-7 space-y-4">
                  {part.list.map((item) => (
                    <li key={item} className="flex gap-4 text-[17px] leading-[1.75] text-black/70">
                      <span className="mt-[11px] h-2 w-2 shrink-0 rounded-full bg-brand" aria-hidden />
                      {item}
                    </li>
                  ))}
                </ul>
              )}
              {part.table && (
                <figure className="mt-8">
                  {/* Phones: one card per row, so wide tables need no sideways scrolling. */}
                  <ul className="space-y-3 sm:hidden">
                    {part.table.rows.map((row, r) => (
                      <li key={r} className="rounded-[20px] bg-[#f4f4f2] p-5">
                        <p className="text-[16px] font-medium">{row[0]}</p>
                        <dl className="mt-3 space-y-3">
                          {row.slice(1).map((cell, c) => (
                            <div key={c}>
                              <dt className="text-[12px] text-black/50">{part.table!.headers[c + 1]}</dt>
                              <dd className="mt-0.5 text-[15px] leading-relaxed">{cell}</dd>
                            </div>
                          ))}
                        </dl>
                      </li>
                    ))}
                  </ul>
                  <div className="hidden overflow-x-auto rounded-[20px] bg-[#f4f4f2] p-2 sm:block">
                    <table className="w-full border-separate border-spacing-0 text-start text-[14px] md:text-[15px]">
                      <thead>
                        <tr>
                          {part.table.headers.map((header) => (
                            <th key={header} className="bg-brand px-2 py-4 md:px-4 text-start align-bottom font-medium text-white first:rounded-s-[14px] last:rounded-e-[14px] md:px-5">{header}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {part.table.rows.map((row, r) => (
                          <tr key={r} className="even:bg-white">
                            {row.map((cell, c) => (
                              <td key={c} className="px-2 py-4 align-top leading-relaxed md:px-5 first:rounded-s-[14px] last:rounded-e-[14px] md:px-5">{cell}</td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  {part.table.caption && <figcaption className="mt-4 text-[13px] text-black/50">{part.table.caption}</figcaption>}
                </figure>
              )}
            </section>
          ))}

          {post.faqs && post.faqs.length > 0 && (
            <section className="mt-20">
              <h2 className={`${type.title} text-[30px] leading-[1.25] md:text-[36px]`}>{t("faqTitle")}</h2>
              <div className="mt-8 space-y-3">
                {post.faqs.map((faq) => (
                  <details key={faq.question} className="group rounded-[20px] bg-[#f4f4f2] px-7">
                    <summary className="flex cursor-pointer list-none items-center justify-between gap-6 py-6 [&::-webkit-details-marker]:hidden">
                      <span className={`${type.title} text-[20px] leading-snug`}>{faq.question}</span>
                      <Plus size={20} className="shrink-0 text-brand transition-transform group-open:rotate-45" />
                    </summary>
                    <p className="pb-7 text-[16px] leading-[1.8] text-black/65">{faq.answer}</p>
                  </details>
                ))}
              </div>
            </section>
          )}

          <ul className="mt-14 flex flex-wrap gap-2">
            {post.tags.map((tag) => (
              <li key={tag} className="rounded-full bg-[#f4f4f2] px-4 py-2 text-[13px] font-medium">{tag}</li>
            ))}
          </ul>
        </div>
      </article>

      {related.length > 0 && (
        <section className={`${section} ${surface}`}>
          <div className={wrap}>
            <h2 className={`${type.title} ${h2} text-center`}>{t("relatedTitle")}</h2>
            <div className={`${afterHeading} grid gap-5 md:grid-cols-3 md:gap-6`}>
              {related.map((item) => (
                <PostCard key={item.slug} post={item} locale={locale} titleClass={type.title} readTime={readTime(item.readTimeMin)} />
              ))}
            </div>
          </div>
        </section>
      )}

      <ClosingBlock className={type.title} title={t("guidanceTitle")} body={t("guidanceBody")} button={tCommon("talkToUs")} />
    </div>
  );
}
