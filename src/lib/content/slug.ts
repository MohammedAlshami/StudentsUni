/** Route parameters are used in file paths and API URLs, so keep them strict. */
export const isSlug = (value: string) => /^[a-z0-9][a-z0-9_-]{0,199}$/i.test(value);
