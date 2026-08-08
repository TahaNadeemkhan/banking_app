import Link from "next/link";
import ProtectedView from "@/components/protected-view";

export default function HistoryPage() {
  return (
    <ProtectedView title="Transaction History">
      <main className="mx-auto flex min-h-screen w-full max-w-2xl flex-col gap-4 px-6 py-10">
        <h1 className="text-3xl font-semibold tracking-tight">Transaction History</h1>
        <p className="text-sm text-slate-600">
          Transaction history list will be implemented in a follow-up ticket.
        </p>
        <Link href="/" className="text-sm font-medium text-slate-900 underline">
          Back to account home
        </Link>
      </main>
    </ProtectedView>
  );
}
