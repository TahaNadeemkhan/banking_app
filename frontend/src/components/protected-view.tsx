"use client";

import { ReactNode, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import {
  ApiError,
  clearSessionToken,
  fetchBalance,
  getSessionToken
} from "@/lib/api";

type GuardState = "checking" | "ready" | "error";

type ProtectedViewProps = {
  title: string;
  children: ReactNode;
};

export default function ProtectedView({ title, children }: ProtectedViewProps) {
  const router = useRouter();
  const [guardState, setGuardState] = useState<GuardState>("checking");
  const [errorMessage, setErrorMessage] = useState<string>("");

  useEffect(() => {
    let isActive = true;

    const sessionToken = getSessionToken();
    if (!sessionToken) {
      router.replace("/sign-in");
      return;
    }

    fetchBalance(sessionToken)
      .then(() => {
        if (!isActive) {
          return;
        }

        setGuardState("ready");
      })
      .catch((error: unknown) => {
        if (!isActive) {
          return;
        }

        if (error instanceof ApiError && error.statusCode === 401) {
          clearSessionToken();
          router.replace("/sign-in");
          return;
        }

        setErrorMessage(
          error instanceof Error
            ? error.message
            : "Unable to validate your session at this time."
        );
        setGuardState("error");
      });

    return () => {
      isActive = false;
    };
  }, [router]);

  if (guardState === "checking") {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-2xl flex-col items-center justify-center gap-3 px-6 py-10">
        <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
        <p className="text-sm text-slate-600">Validating your session...</p>
      </main>
    );
  }

  if (guardState === "error") {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-2xl flex-col items-center justify-center gap-4 px-6 py-10 text-center">
        <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
        <p className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {errorMessage}
        </p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700"
        >
          Retry
        </button>
      </main>
    );
  }

  return <>{children}</>;
}
