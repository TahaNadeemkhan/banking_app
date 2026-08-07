"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { hasSessionToken } from "@/lib/auth";

export default function HomePage() {
  const router = useRouter();

  useEffect(() => {
    router.replace(hasSessionToken() ? "/account" : "/login");
  }, [router]);

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-md flex-col items-center justify-center gap-3 px-6 py-10">
      <h1 className="text-xl font-semibold tracking-tight">Dummy Banking App</h1>
      <p className="text-sm text-slate-600">Redirecting to your session...</p>
    </main>
  );
}
