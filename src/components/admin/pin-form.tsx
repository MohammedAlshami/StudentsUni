"use client";

import { useActionState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { signIn, type SignInState } from "@/app/[locale]/admin/actions";

export function PinForm({ titleClass, configured }: { titleClass: string; configured: boolean }) {
  const router = useRouter();
  const [state, action, pending] = useActionState(signIn, { error: null, ok: false } satisfies SignInState);

  useEffect(() => {
    if (state.ok) router.refresh();
  }, [state, router]);

  return (
    <div className="mx-auto max-w-[420px] text-center">
      <h1 className={`${titleClass} text-[44px] leading-[1.1] md:text-[56px]`}>Admin</h1>
      <p className="mt-5 text-[15px] leading-[1.7] text-black/60">Enter the PIN to see the data coverage.</p>
      {configured ? (
        <form action={action} className="mt-10 flex flex-col gap-4">
          <input
            name="pin"
            type="password"
            inputMode="numeric"
            autoComplete="off"
            autoFocus
            placeholder="PIN"
            aria-label="PIN"
            className="w-full rounded-full bg-[#f4f4f2] px-7 py-4 text-center text-[20px] tracking-[.4em] outline-none focus:bg-[#ebebe8]"
          />
          <button
            type="submit"
            disabled={pending}
            className="rounded-full bg-brand px-7 py-4 text-[14px] font-medium text-white transition-colors hover:bg-brand-dark disabled:opacity-60"
          >
            {pending ? "Checking…" : "Open"}
          </button>
          <p role="alert" className="min-h-[24px] text-[14px] text-black/60">{state.error}</p>
        </form>
      ) : (
        <p className="mt-10 rounded-[20px] bg-[#f4f4f2] p-6 text-[14px] text-black/60">The admin PIN has not been set up on the server yet.</p>
      )}
    </div>
  );
}
