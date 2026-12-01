# MatchFlow Monetization Foundation

The employer billing page includes three hypothesis-driven plans:

- Starter — 15,000 FCFA/month
- Growth — 35,000 FCFA/month
- Scale — 75,000 FCFA/month

These are placeholders for market testing, not validated market prices.

## PayUnit status

PayUnit is the preferred provider for both employer subscription charges and talent disbursements. Neither flow is live yet:

- Employer checkout creates a pending reference only; it does not initiate a charge.
- Apprenticeship allowance transfers remain manual and are not triggered by milestone completion.
- The official merchant API specification, callback verification requirements, and disbursement API details must be confirmed before integration.

Do not treat a browser redirect or client-supplied callback as proof of payment. Once PayUnit credentials and official API details are available, verify transactions server-to-server, add idempotent callback processing, reconciliation and refunds, and only then activate subscriptions or mark a transfer as paid.

The `payments` table and `PaymentService` provide a provider-neutral foundation. Store merchant secrets in deployment environment variables; never commit them or enter them into source control.
