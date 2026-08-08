import Link from "next/link";

export default function SignInPage() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-xl flex-col items-center justify-center gap-4 px-6 py-10 text-center">
      <h1 className="text-3xl font-semibold tracking-tight">Sign In</h1>
      <p className="text-sm text-slate-600">
        Your session is required to access protected banking screens.
      </p>
      <p className="text-sm text-slate-600">
        Complete sign-in to continue to your account home.
      </p>
      <Link
        href="/"
        className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700"
      >
        Return to account home
      </Link>
    </main>
  );
}
