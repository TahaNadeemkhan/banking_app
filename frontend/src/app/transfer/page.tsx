import { MoneyActionForm } from "@/components/money-action-form";

export default function TransferPage() {
  return (
    <MoneyActionForm
      action="transfer"
      description="Send funds to another recipient reference and receive updated balance feedback."
      recipientLabel="Recipient reference"
      submitLabel="Submit transfer"
      title="Transfer funds"
    />
  );
}
