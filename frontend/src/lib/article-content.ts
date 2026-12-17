import { ArticleDetail } from "@/lib/api";

function normalizeWhitespace(value: string): string {
  return value.replace(/\u00a0/g, " ").replace(/\s+/g, " ").trim();
}

function stripHtml(value: string): string {
  return value
    .replace(/<[^>]+>/g, " ")
    .replace(/&nbsp;/gi, " ")
    .replace(/&amp;/gi, "&")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">")
    .replace(/&quot;/gi, '"')
    .replace(/&#39;/gi, "'");
}

function stripLeadingDuplicateTitle(body: string, title: string, publisherName?: string | null): string {
  const lines = body
    .split(/\r?\n+/)
    .map((line) => normalizeWhitespace(line))
    .filter(Boolean);
  const normalizedTitle = normalizeWhitespace(title).toLowerCase();
  const baseTitle = normalizedTitle.replace(/\s[-|]\s[^-|]+$/, "").trim();
  const normalizedPublisher = normalizeWhitespace(publisherName || "").toLowerCase();

  const filtered = lines.filter((line) => {
    const low = line.toLowerCase();
    if (low === normalizedTitle) return false;
    if (baseTitle && (low === baseTitle || low === `${baseTitle} ${normalizedPublisher}`.trim())) {
      return false;
    }
    return true;
  });

  return filtered.join("\n\n").trim();
}

export type ResolvedArticleBody = {
  text: string;
  isExcerptStub: boolean;
};

/** Resolve non-duplicate readable body text and detect RSS title-only stubs. */
export function resolveArticleBody(article: ArticleDetail): ResolvedArticleBody {
  const rawCandidate =
    article.cleaned_content?.trim() ||
    article.extracted_content?.trim() ||
    article.raw_content?.trim() ||
    (article.description ? stripHtml(article.description).trim() : "");

  if (!rawCandidate) {
    return { text: "", isExcerptStub: true };
  }

  const deduped = stripLeadingDuplicateTitle(rawCandidate, article.title, article.publisher_name);
  const cleanedDescription = article.description
    ? stripLeadingDuplicateTitle(stripHtml(article.description), article.title, article.publisher_name)
    : "";

  const chosen = deduped.length >= cleanedDescription.length ? deduped : cleanedDescription;
  const meaningfulLength = normalizeWhitespace(chosen).length;

  return {
    text: chosen,
    isExcerptStub: meaningfulLength < 120,
  };
}
