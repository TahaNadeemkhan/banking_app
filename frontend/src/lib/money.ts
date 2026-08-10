export const AMOUNT_REQUIRED_MESSAGE = "Amount is required.";
export const AMOUNT_NUMERIC_MESSAGE = "Amount must be a numeric value.";
export const AMOUNT_POSITIVE_MESSAGE = "Amount must be greater than zero.";

const AMOUNT_FORMAT = /^(?:\d+|\d*\.\d+)$/;

export type AmountValidationResult =
  | {
      isValid: true;
      normalizedAmount: string;
    }
  | {
      isValid: false;
      error: string;
    };

export function validateAndNormalizeAmount(rawAmount: string): AmountValidationResult {
  const trimmedAmount = rawAmount.trim();

  if (trimmedAmount.length === 0) {
    return {
      isValid: false,
      error: AMOUNT_REQUIRED_MESSAGE
    };
  }

  if (trimmedAmount.startsWith("-")) {
    return {
      isValid: false,
      error: AMOUNT_POSITIVE_MESSAGE
    };
  }

  if (!AMOUNT_FORMAT.test(trimmedAmount)) {
    return {
      isValid: false,
      error: AMOUNT_NUMERIC_MESSAGE
    };
  }

  const amountNumber = Number(trimmedAmount);
  if (!Number.isFinite(amountNumber)) {
    return {
      isValid: false,
      error: AMOUNT_NUMERIC_MESSAGE
    };
  }

  if (amountNumber <= 0) {
    return {
      isValid: false,
      error: AMOUNT_POSITIVE_MESSAGE
    };
  }

  return {
    isValid: true,
    normalizedAmount: amountNumber.toFixed(2)
  };
}
