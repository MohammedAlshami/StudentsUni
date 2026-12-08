"use server";

import { cookies } from "next/headers";
import { getUniversityCoverage } from "@/lib/admin/coverage";
import { ADMIN_COOKIE, ADMIN_MAX_AGE, adminConfigured, adminToken, isAdmin, pinMatches } from "@/lib/admin/session";

export type SignInState = { error: string | null; ok: boolean };

export async function signIn(_state: SignInState, form: FormData): Promise<SignInState> {
  if (!adminConfigured()) return { error: "The admin PIN is not set up on the server.", ok: false };
  const pin = String(form.get("pin") ?? "").trim();
  if (!pinMatches(pin)) {
    // Slows down guessing.
    await new Promise((resolve) => setTimeout(resolve, 1500));
    return { error: "Wrong PIN. Try again.", ok: false };
  }
  (await cookies()).set(ADMIN_COOKIE, await adminToken(pin), {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "strict",
    path: "/",
    maxAge: ADMIN_MAX_AGE,
  });
  return { error: null, ok: true };
}

export async function signOut(): Promise<void> {
  (await cookies()).delete(ADMIN_COOKIE);
}

export async function loadUniversity(slug: string) {
  if (!(await isAdmin())) throw new Error("Not signed in");
  return getUniversityCoverage(slug);
}
