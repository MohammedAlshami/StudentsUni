import { getTranslations, setRequestLocale } from "next-intl/server";
import BlogClient from "@/components/blog-client";
import { ClosingBlock, PageIntro } from "@/components/home/ui";
import { routing } from "@/i18n/routing";
import { getBlogPosts } from "@/lib/content";
import { editorial } from "@/lib/editorial";

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export default async function BlogPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const posts = await getBlogPosts();
  const t = await getTranslations("blogPage");
  const tCommon = await getTranslations("common");
  const type = editorial(locale);

  return (
    <div className={`${type.body} bg-white font-sans text-ink`}>
      <PageIntro className={type.title} title={type.join(t("hero.titleLine1"), t("hero.titleLine2"))} subtitle={t("hero.subtitle", { count: posts.length })} />
      <BlogClient posts={posts} />
      <ClosingBlock className={type.title} title={type.join(t("cta.titleLine1"), t("cta.titleLine2"))} body={t("cta.body")} button={tCommon("talkToUs")} />
    </div>
  );
}
