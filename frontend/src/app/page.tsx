"use client";

import { useEffect, useState } from "react";
import { API_BASE_URL, fetchHealth } from "@/lib/api";

export default function HomePage() {
  const [status, setStatus] = useState("Checking backend health...");

  useEffect(() => {
    let isMounted = true;

    fetchHealth()
      .then((health) => {
        if (!isMounted) return;
        setStatus(`Backend is ${health.status}`);
      })
      .catch((error: unknown) => {
        if (!isMounted) return;
        const message =
          error instanceof Error ? error.message : "Unknown error occurred";
        setStatus(`Backend unavailable: ${message}`);
      });

    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-2xl flex-col items-center justify-center gap-6 px-6 py-10">
      <h1 className="text-3xl font-semibold tracking-tight">Dummy Banking App</h1>
      <p className="text-slate-700">Next.js + Tailwind frontend is running.</p>
      <div className="w-full rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <p className="text-sm text-slate-500">Configured API base URL</p>
        <p className="mt-1 font-mono text-sm">
          {API_BASE_URL ?? "Not set (see frontend/.env.local)"}
        </p>
      </div>
      <div className="w-full rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <p className="text-sm text-slate-500">Health check</p>
        <p className="mt-1 text-sm font-medium">{status}</p>
      </div>
    </main>
  );
}
