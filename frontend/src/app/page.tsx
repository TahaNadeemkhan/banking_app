"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import {
  ApiError,
  clearSessionToken,
  fetchBalance,
  getSessionToken
} from "@/lib/api";

type ViewState = "checking-session" | "loading-balance" | "ready" | "error";

const quickActions = [
  {
    href: "/deposit",
    title: "Deposit",
    description: "Add money to your account balance."
  },
  {
    href: "/withdraw",
    title: "Withdraw",
    description: "Take money out of your available funds."
  },
  {
    href: "/transfer",
    title: "Transfer",
    description: "Send money to another account reference."
  },
  {
    href: "/history",
    title: "Transaction History",
    description: "Review all of your account activity."
  }
] as const;

export default function HomePage() {
  const router = useRouter();
  const [viewState, setViewState] = useState<ViewState>("checking-session");
  const [balance, setBalance] = useState<number | null>(null);
  const [errorMessage, setErrorMessage] = useState<string>("");

  useEffect(() => {
    let isActive = true;

    const sessionToken = getSessionToken();
    if (!sessionToken) {
      router.replace("/sign-in");
      return;
    }

    setViewState("loading-balance");

    fetchBalance(sessionToken)
      .then((payload) => {
        if (!isActive) {
          return;
        }

        setBalance(payload.balance);
        setViewState("ready");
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
            : "Unable to load account balance at this time."
        );
        setViewState("error");
      });

    return () => {
      isActive = false;
    };
  }, [router]);

  if (viewState === "checking-session" || viewState === "loading-balance") {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col items-center justify-center gap-3 px-6 py-10">
        <h1 className="text-3xl font-semibold tracking-tight">Account Home</h1>
        <p className="text-sm text-slate-600">Loading your current balance...</p>
      </main>
    );
  }

  if (viewState === "error") {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col items-center justify-center gap-4 px-6 py-10">
        <h1 className="text-3xl font-semibold tracking-tight">Account Home</h1>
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

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col gap-8 px-6 py-10">
      <header>
        <h1 className="text-3xl font-semibold tracking-tight">Account Home</h1>
        <p className="mt-2 text-sm text-slate-600">Welcome back. Here is your current balance.</p>
      </header>

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <p className="text-sm text-slate-500">Available balance</p>
        <p className="mt-2 text-4xl font-semibold text-slate-900">
          ${balance?.toFixed(2) ?? "0.00"}
        </p>
      </section>

      <section>
        <h2 className="text-lg font-semibold text-slate-900">Quick actions</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {quickActions.map((action) => (
            <Link
              key={action.href}
              href={action.href}
              className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm transition hover:border-slate-300 hover:shadow"
            >
              <p className="text-base font-medium text-slate-900">{action.title}</p>
              <p className="mt-1 text-sm text-slate-600">{action.description}</p>
            </Link>
          ))}
        </div>
      </section>
    </main>
  );
}
