// The admin PIN lives in the ADMIN_PIN secret, never in this (public) repo.
// The cookie holds an HMAC of the PIN, so changing the PIN signs everyone out.
import { cookies } from "next/headers";

export const ADMIN_COOKIE = "m2s_admin";
export const ADMIN_MAX_AGE = 60 * 60 * 24 * 7;

export function adminConfigured(): boolean {
  return Boolean(process.env.ADMIN_PIN && process.env.CONTENT_API_KEY);
}

export async function adminToken(pin: string): Promise<string> {
  const secret = process.env.CONTENT_API_KEY ?? "";
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const signature = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(`admin:${pin}`));
  return Array.from(new Uint8Array(signature), (b) => b.toString(16).padStart(2, "0")).join("");
}

function sameText(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

export function pinMatches(pin: string): boolean {
  const expected = process.env.ADMIN_PIN ?? "";
  return expected.length > 0 && sameText(pin, expected);
}

export async function isAdmin(): Promise<boolean> {
  if (!adminConfigured()) return false;
  const value = (await cookies()).get(ADMIN_COOKIE)?.value ?? "";
  return sameText(value, await adminToken(process.env.ADMIN_PIN!));
}
