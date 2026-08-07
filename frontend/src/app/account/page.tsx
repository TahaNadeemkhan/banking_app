"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { clearSessionToken, hasSessionToken } from "@/lib/auth";

export default function AccountHomePage() {
  const router = useRouter();

  useEffect(() => {
    if (!hasSessionToken()) {
      router.replace("/login");
    }
  }, [router]);

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-2xl flex-col justify-center gap-6 px-6 py-10">
      <div className="rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-2xl font-semibold tracking-tight">Account home</h1>
        <p className="mt-2 text-sm text-slate-600">
          You are signed in. Balance and money action screens are available in the next tickets.
        </p>

        <button
          type="button"
          onClick={() => {
            clearSessionToken();
            router.replace("/login");
          }}
          className="mt-6 rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
        >
          Sign out
        </button>
      </div>
    </main>
  );
}
