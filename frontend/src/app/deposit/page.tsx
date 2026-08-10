import { MoneyActionForm } from "@/components/money-action-form";

export default function DepositPage() {
  return (
    <MoneyActionForm
      action="deposit"
      description="Add funds to your account with immediate balance confirmation."
      submitLabel="Submit deposit"
      title="Deposit money"
    />
  );
}
