"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Directory, FilterChips, SearchForm, usePaging } from "@/components/directory";
import { PostCard } from "@/components/post-card";
import type { BlogPostSummary } from "@/lib/content";
import { editorial } from "@/lib/editorial";

const PAGE_SIZE = 9;
const ALL = "All";

export default function BlogClient({ posts }: { posts: BlogPostSummary[] }) {
  const t = useTranslations("filters");
  const locale = useLocale();
  const type = editorial(locale);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState(ALL);
  // Only categories that have articles, in the order they first appear.
  const categories = [...new Set(posts.map((p) => p.category))];

  const needle = query.toLowerCase();
  const filtered = posts.filter(
    (p) =>
      (p.title.toLowerCase().includes(needle) || p.excerpt.toLowerCase().includes(needle) || p.tags.some((tag) => tag.toLowerCase().includes(needle))) &&
      (category === ALL || p.category === category)
  );
  const paging = usePaging(filtered, PAGE_SIZE);

  return (
    <Directory
      paging={paging}
      summary={t("showingArticles", paging.range)}
      empty={t("noResultsArticles")}
      controls={
        <>
          <SearchForm
            initial=""
            placeholder={t("searchPlaceholderArticles")}
            onSearch={(value) => {
              setQuery(value);
              paging.reset();
            }}
          />
          <FilterChips
            options={[{ value: ALL, label: t("typeFilters.all") }, ...categories.map((value) => ({ value, label: value }))]}
            value={category}
            onChange={(value) => {
              setCategory(value);
              paging.reset();
            }}
          />
        </>
      }
    >
      {paging.items.map((post) => (
        <PostCard key={post.slug} post={post} locale={locale} titleClass={type.title} readTime={t("readTime", { min: post.readTimeMin })} />
      ))}
    </Directory>
  );
}
