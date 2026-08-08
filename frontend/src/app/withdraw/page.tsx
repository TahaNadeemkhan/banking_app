import Link from "next/link";
import ProtectedView from "@/components/protected-view";

export default function WithdrawPage() {
  return (
    <ProtectedView title="Withdraw">
      <main className="mx-auto flex min-h-screen w-full max-w-2xl flex-col gap-4 px-6 py-10">
        <h1 className="text-3xl font-semibold tracking-tight">Withdraw</h1>
        <p className="text-sm text-slate-600">
          Withdraw form will be implemented in a follow-up ticket.
        </p>
        <Link href="/" className="text-sm font-medium text-slate-900 underline">
          Back to account home
        </Link>
      </main>
    </ProtectedView>
  );
}
