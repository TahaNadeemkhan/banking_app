import { MoneyActionForm } from "@/components/money-action-form";

export default function WithdrawPage() {
  return (
    <MoneyActionForm
      action="withdraw"
      description="Remove funds from your account while validating available balance on submit."
      submitLabel="Submit withdrawal"
      title="Withdraw money"
    />
  );
}
