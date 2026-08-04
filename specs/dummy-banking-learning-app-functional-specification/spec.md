# Dummy Banking Learning App Functional Specification

A learning-focused banking simulator where users sign in, manage a single account balance, move money through common actions, and review a complete activity log with clear validation and feedback at every step.

_39 requirements · 3 epics_

## S1 · Overview

The product simulates everyday banking actions so learners can practice account management in a safe, non-real-money environment. A signed-in user can check current funds, add money, remove money, send money to another account, and review past activity. Every successful money action updates the balance immediately and creates a history entry so users can trace what changed, when it changed, and why.

_Tickets: Initialize full-stack workspace and baseline app skeleton_

## S2 · User roles

- Learner account holder: registers, signs in, performs money actions, and reviews transaction history.
- Signed-out visitor: can access registration and sign-in only.

_Tickets: Enforce access control for protected API routes_

## S3 · Core user flows

1. Account access: Visitor opens app -> chooses register or sign in -> enters required credentials -> submits -> on success arrives at account home with current balance visible.
2. View balance: Signed-in user opens account home -> current available balance is shown immediately -> user can continue to any money action.
3. Deposit money: User selects deposit -> enters amount -> system validates amount -> on success balance increases -> success message appears -> new transaction is added to history.
4. Withdraw money: User selects withdraw -> enters amount -> system validates amount and available funds -> on success balance decreases -> success message appears -> new transaction is added to history.
5. Transfer funds: User selects transfer -> enters recipient reference and amount -> system validates fields and available funds -> on success balance decreases by transfer amount -> success message appears -> new transaction is added to history.
6. Review history: User opens transaction history -> sees list of past actions with key details -> if no activity exists, an empty state message is shown.

_Tickets: Implement transaction history API with empty-state support, Build balance retrieval endpoint, Implement dummy registration and login APIs_

## S4 · Screens & states

- Registration screen: default form, validation error state, successful registration state that routes to signed-in experience.
- Sign-in screen: default form, invalid credential state, successful sign-in state.
- Account home screen: loading state, balance visible state, quick actions available state.
- Deposit screen: empty form state, invalid amount state, success state with updated balance confirmation.
- Withdraw screen: empty form state, invalid amount state, insufficient funds state, success state with updated balance confirmation.
- Transfer screen: empty form state, missing recipient state, invalid amount state, insufficient funds state, success state with updated balance confirmation.
- Transaction history screen: populated list state, empty history state, readable item detail state.

_Tickets: Build transaction history frontend with list and empty states, Build account home UI with live balance and protected navigation, Create registration and sign-in frontend screens with auth state handling_

## S5 · Business rules

- Only signed-in users can access balance, deposit, withdraw, transfer, and history views.
- All money amounts must be numeric and greater than zero.
- Amounts with invalid format are rejected with a clear corrective message.
- Withdraw and transfer actions are blocked when amount exceeds available balance.
- Each successful deposit increases balance by exactly the entered amount.
- Each successful withdraw decreases balance by exactly the entered amount.
- Each successful transfer decreases sender balance by exactly the entered amount.
- Every successful money action creates one history entry.
- History entries include at minimum action type, amount, and timestamp.
- Failed validation attempts do not change balance and do not create success history entries.
- Balance shown after a successful action must reflect the latest account state immediately.
- The product must preserve a continuous history so users can review prior actions in sequence.

_Tickets: Add automated tests for money workflows and validation invariants, Implement withdraw transaction API with insufficient funds checks, Implement deposit transaction API with validation and ledger write, Design SQLite schema for users, account balance, and transaction ledger_

## S6 · Edge cases & empty states

- User submits a blank amount field.
- User submits zero or negative amount.
- User submits non-numeric amount text.
- User attempts withdraw with balance lower than requested amount.
- User attempts transfer with balance lower than requested amount.
- User submits transfer without recipient reference.
- User opens history before any transaction exists.
- User session is no longer valid while trying to perform a protected action.
- User repeats submit action quickly; duplicate processing should be prevented or clearly handled.
- User enters amount with excessive precision; value is normalized or rejected consistently.

_Tickets: Implement deposit/withdraw/transfer forms with client-side safeguards, Implement transfer API with recipient validation and atomic debit_

## Open questions

- Credential rules for registration and sign-in are not defined (minimum fields, format, and strength expectations).
- Recipient identification method for transfers is not defined.
- History display order and filtering options are not specified.
- Whether failed actions should appear in history as failed attempts is not explicitly stated.
- Session timeout and sign-out behavior are not defined.
- Currency, rounding policy, and maximum transaction limits are not defined.
