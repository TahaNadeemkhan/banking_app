"use client";

import Link from "next/link";
import { FormEvent, useMemo, useState } from "react";

import { MoneyAction, submitMoneyAction } from "@/lib/api";
import { validateAndNormalizeAmount } from "@/lib/money";

type MoneyActionFormProps = {
  action: MoneyAction;
  title: string;
  description: string;
  recipientLabel?: string;
  submitLabel: string;
};

function formatBalance(balance: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD"
  }).format(balance);
}

function getSubmittingLabel(action: MoneyAction): string {
  if (action === "deposit") return "Depositing...";
  if (action === "withdraw") return "Withdrawing...";
  return "Transferring...";
}

export function MoneyActionForm({
  action,
  title,
  description,
  recipientLabel,
  submitLabel
}: MoneyActionFormProps) {
  const [amount, setAmount] = useState("");
  const [recipientReference, setRecipientReference] = useState("");
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [requestError, setRequestError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const actionName = useMemo(() => action[0].toUpperCase() + action.slice(1), [action]);
  const requiresRecipient = action === "transfer";

  const handleAmountBlur = () => {
    const validation = validateAndNormalizeAmount(amount);
    if (validation.isValid) {
      setAmount(validation.normalizedAmount);
      return;
    }

    if (amount.trim().length > 0) {
      setFieldError(validation.error);
    }
  };

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (isSubmitting) {
      return;
    }

    setFieldError(null);
    setRequestError(null);
    setSuccessMessage(null);

    if (requiresRecipient && recipientReference.trim().length === 0) {
      setFieldError("Recipient reference is required.");
      return;
    }

    const validation = validateAndNormalizeAmount(amount);
    if (!validation.isValid) {
      setFieldError(validation.error);
      return;
    }

    try {
      setIsSubmitting(true);

      const response = await submitMoneyAction(action, {
        amount: validation.normalizedAmount,
        recipientReference: requiresRecipient ? recipientReference.trim() : undefined
      });

      setAmount(validation.normalizedAmount);
      setSuccessMessage(
        `${actionName} successful. Updated balance: ${formatBalance(response.balance)}.`
      );
    } catch (error: unknown) {
      setRequestError(
        error instanceof Error
          ? error.message
          : `${actionName} failed due to an unexpected error.`
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-2xl flex-col gap-6 px-6 py-10">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
          <p className="mt-2 text-slate-700">{description}</p>
        </div>
        <Link className="text-sm font-medium text-blue-700 hover:underline" href="/">
          Back home
        </Link>
      </div>

      <form
        className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm"
        noValidate
        onSubmit={onSubmit}
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700" htmlFor="amount">
              Amount
            </label>
            <input
              autoComplete="off"
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm outline-none ring-blue-500 focus:ring"
              disabled={isSubmitting}
              id="amount"
              inputMode="decimal"
              name="amount"
              onBlur={handleAmountBlur}
              onChange={(event) => {
                setAmount(event.target.value);
                setFieldError(null);
              }}
              placeholder="0.00"
              value={amount}
            />
            <p className="mt-1 text-xs text-slate-500">
              Amounts are normalized to two decimal places before submission.
            </p>
          </div>

          {requiresRecipient ? (
            <div>
              <label
                className="block text-sm font-medium text-slate-700"
                htmlFor="recipientReference"
              >
                {recipientLabel ?? "Recipient reference"}
              </label>
              <input
                autoComplete="off"
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm outline-none ring-blue-500 focus:ring"
                disabled={isSubmitting}
                id="recipientReference"
                name="recipientReference"
                onChange={(event) => {
                  setRecipientReference(event.target.value);
                  setFieldError(null);
                }}
                placeholder="Recipient account reference"
                value={recipientReference}
              />
            </div>
          ) : null}

          {fieldError ? (
            <p className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-800">
              {fieldError}
            </p>
          ) : null}

          {requestError ? (
            <p className="rounded-md border border-rose-300 bg-rose-50 px-3 py-2 text-sm text-rose-800">
              {requestError}
            </p>
          ) : null}

          {successMessage ? (
            <p className="rounded-md border border-emerald-300 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
              {successMessage}
            </p>
          ) : null}

          <button
            className="inline-flex rounded-md bg-blue-700 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-400"
            disabled={isSubmitting}
            type="submit"
          >
            {isSubmitting ? getSubmittingLabel(action) : submitLabel}
          </button>
        </div>
      </form>
    </main>
  );
}
