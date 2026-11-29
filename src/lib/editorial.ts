import { Poppins, Tinos } from "next/font/google";

// Shared type for the home page. Poppins and Tinos have no Arabic or Chinese
// glyphs, so those locales keep the site font. Tight letter spacing is Latin
// only: it breaks Arabic joining.
const poppins = Poppins({ subsets: ["latin"], weight: ["400", "500", "600"] });
const tinos = Tinos({ subsets: ["latin"], weight: "400" });

export function editorial(locale: string) {
  const latin = locale === "en";
  return {
    body: latin ? poppins.className : "",
    /** Section and card titles. */
    title: latin ? `${tinos.className} tracking-[-.02em]` : "font-bold",
    /** The oversized hero headline only. */
    headline: latin ? `${tinos.className} uppercase leading-[.9] tracking-[-.045em]` : "font-bold leading-[1.2]",
    /** Joins two translated lines into one sentence. */
    join: (a: string, b: string) => (locale === "zh" ? `${a}${b}` : `${a} ${b}`),
  };
}
